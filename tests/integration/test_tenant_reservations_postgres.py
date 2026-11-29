"""Real PostgreSQL locks and migrations in a disposable, private test schema."""
from concurrent.futures import ThreadPoolExecutor
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from commerce.merchant_catalog import MerchantCatalog
from commerce.merchant_directory import MerchantDirectory
from commerce.platform_migrations import migrate_platform, verify_platform_schema
from commerce.storage import CommerceStorage
from commerce.tenant_reservations import TenantReservations
from tests.commerce.test_merchant_catalog import product


@pytest.fixture
def postgres_inventory():
    raw = os.environ.get('TEST_POSTGRES_URL', '')
    if not raw:
        pytest.skip('TEST_POSTGRES_URL required')
    url = make_url(raw)
    if url.get_backend_name() != 'postgresql' or url.database != 'dealpilot_test':
        pytest.fail('Only expendable dealpilot_test PostgreSQL is permitted')
    schema = 'holds_test_' + uuid4().hex
    admin = create_engine(url, hide_parameters=True)
    with admin.begin() as connection:
        # This identifier is generated above, never supplied by configuration.
        connection.exec_driver_sql(f'CREATE SCHEMA {schema}')
    isolated = url.update_query_dict({'options': '-csearch_path=' + schema}).render_as_string(hide_password=False)
    directory = None
    try:
        core = CommerceStorage(isolated)
        core.engine.dispose()
        migrate_platform(isolated)
        verify_platform_schema(isolated)
        directory = MerchantDirectory(isolated, create_schema=False)
        directory.bootstrap_platform_owner('admin')
        org = directory.apply('merchant', 'PG store', 'pg-store')
        directory.decide('admin', org, 'approved', 'Test approval')
        catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
        catalog.create('merchant', product(stock=1))
        yield directory, catalog, TenantReservations(directory)
    finally:
        if directory is not None:
            directory.close()
        with admin.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
        admin.dispose()


def test_postgres_two_buyers_compete_for_last_unit(postgres_inventory):
    directory, catalog, service = postgres_inventory
    quotes = [service.quote(actor, 'pg-store', 'SKU-1', 1, actor) for actor in ['buyer-one', 'buyer-two']]
    def reserve(number):
        try:
            service.reserve(['buyer-one', 'buyer-two'][number], quotes[number]['id'])
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(reserve, range(2))).count(True) == 1
    assert directory.published_products('pg-store')[0].stock == 0
    assert catalog.products('merchant')[0].stock == 1


def test_postgres_hold_and_merchant_adjustment_share_one_stock_lock(postgres_inventory):
    directory, catalog, service = postgres_inventory
    quote = service.quote('buyer', 'pg-store', 'SKU-1', 1, 'quote')
    def act(operation):
        try:
            if operation == 'hold':
                service.reserve('buyer', quote['id'])
            else:
                catalog.adjust_stock('merchant', 'SKU-1', -1, 'Manual stock correction')
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(act, ['hold', 'adjust'])).count(True) == 1
    assert directory.published_products('pg-store')[0].stock == 0


def test_postgres_duplicate_quote_requests_create_one_immutable_record(postgres_inventory):
    _, _, service = postgres_inventory
    with ThreadPoolExecutor(max_workers=3) as pool:
        quotes = list(pool.map(lambda _: service.quote('buyer', 'pg-store', 'SKU-1', 1, 'same-key'), range(3)))
    assert len({quote['id'] for quote in quotes}) == 1
    with ThreadPoolExecutor(max_workers=3) as pool:
        holds = list(pool.map(lambda _: service.reserve('buyer', quotes[0]['id']), range(3)))
    assert all(hold['status'] == 'HELD' for hold in holds)


def test_postgres_cancel_while_reserve_waits_cannot_reopen_quote(postgres_inventory, monkeypatch):
    from threading import Event
    directory, _, service = postgres_inventory
    quote = service.quote('buyer', 'pg-store', 'SKU-1', 1, 'cancel-race')
    entered, proceed = Event(), Event()
    product_lookup = service._product
    def delayed_lookup(*args):
        entered.set()
        assert proceed.wait(10), 'Cancellation synchronization timed out'
        return product_lookup(*args)
    monkeypatch.setattr(service, '_product', delayed_lookup)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(service.reserve, 'buyer', quote['id'])
        try:
            assert entered.wait(10)
            assert service.cancel('buyer', quote['id'])['status'] == 'CANCELED'
        finally:
            proceed.set()
        with pytest.raises(ValueError, match='expired or canceled'):
            pending.result(timeout=10)
    assert service.get('buyer', quote['id'])['status'] == 'CANCELED'
    assert directory.published_products('pg-store')[0].stock == 1


def test_postgres_expiry_has_a_durable_audit_and_cannot_double_release(postgres_inventory):
    from sqlalchemy import select
    from commerce.merchant_directory import platform_audit
    directory, _, service = postgres_inventory
    now = int(service.clock())
    service.clock = lambda: now
    quote = service.quote('buyer', 'pg-store', 'SKU-1', 1, 'expiry')
    service.reserve('buyer', quote['id'])
    service.clock = lambda: quote['expires_at']
    assert service.expire() == 1
    assert service.expire() == 0
    with directory.engine.connect() as connection:
        rows = connection.execute(select(platform_audit).where(
            platform_audit.c.operation == 'inventory_expired')).mappings().all()
    assert len(rows) == 1 and rows[0]['reason'] == quote['id']
    assert service.get('buyer', quote['id'])['status'] == 'EXPIRED'


def test_postgres_hold_foreign_keys_bind_quote_buyer_and_merchant(postgres_inventory):
    from sqlalchemy import insert
    from sqlalchemy.exc import IntegrityError
    from commerce.tenant_reservations import inventory_holds
    directory, _, service = postgres_inventory
    quote = service.quote('buyer', 'pg-store', 'SKU-1', 1, 'foreign-keys')
    values = {'quote_id': quote['id'], 'organization_id': quote['organization_id'],
              'shopper_actor': 'attacker', 'sku': 'SKU-1', 'quantity': 1,
              'expires_at': quote['expires_at'], 'state': 'HELD'}
    with pytest.raises(IntegrityError):
        with directory.engine.begin() as connection:
            connection.execute(insert(inventory_holds).values(**values))
    assert service.get('buyer', quote['id'])['status'] == 'QUOTED'
