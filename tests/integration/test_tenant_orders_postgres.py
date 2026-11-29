"""PostgreSQL payment races in generated disposable schemas; providers are doubled."""
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select

from commerce.merchant_catalog import tenant_stock_events
from commerce.tenant_orders import TenantOrders
from tests.commerce.test_tenant_orders import SandboxGateway
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


def order_fixture(postgres_inventory):
    directory, catalog, reservations = postgres_inventory
    org = directory.memberships('merchant')[0]['organization_id']
    gateway = SandboxGateway()
    orders = TenantOrders(reservations, gateway=gateway, recipients={org: 'MERCHANT12345'})
    quote = reservations.quote('buyer', 'pg-store', 'SKU-1', 1, 'payment')
    reservations.reserve('buyer', quote['id'])
    order = orders.prepare('buyer', quote['id'])
    return directory, catalog, reservations, orders, gateway, quote, order


def test_postgres_concurrent_dispatch_makes_one_provider_request(postgres_inventory):
    _, _, _, orders, gateway, _, order = order_fixture(postgres_inventory)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: orders.dispatch('buyer', order['id']), range(3)))
    assert len(gateway.created) == 1
    assert all(result['payment_status'] in {'CREATE_PENDING', 'AWAITING_APPROVAL'} for result in results)
    assert orders.get('buyer', order['id'])['payment_status'] == 'AWAITING_APPROVAL'


def test_postgres_capture_and_reconcile_consume_stock_and_audit_once(postgres_inventory):
    directory, catalog, _, orders, gateway, _, order = order_fixture(postgres_inventory)
    orders.dispatch('buyer', order['id'])
    gateway.order['status'] = 'APPROVED'
    # Independently completed provider state, e.g. a response lost during capture.
    gateway.capture_order(gateway.order['id'], 'lost-response-test')
    def observe(operation):
        return (orders.capture if operation == 'capture' else orders.reconcile)('buyer', order['id'])
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(observe, ['capture', 'reconcile', 'reconcile']))
    assert orders.get('buyer', order['id'])['payment_status'] == 'PAID'
    assert catalog.products('merchant')[0].stock == 0
    assert len(gateway.captured) == 1
    with directory.engine.connect() as connection:
        sales = connection.execute(select(tenant_stock_events).where(tenant_stock_events.c.kind == 'sale')).all()
    assert len(sales) == 1


def test_postgres_pre_dispatch_cancel_and_dispatch_are_mutually_exclusive(postgres_inventory):
    directory, _, _, orders, gateway, _, order = order_fixture(postgres_inventory)
    def act(operation):
        try:
            return (orders.cancel_prepared if operation == 'cancel' else orders.dispatch)('buyer', order['id'])
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(act, ['cancel', 'dispatch']))
    state = orders.get('buyer', order['id'])['payment_status']
    assert (state == 'CANCELED' and gateway.created == []
            and directory.published_products('pg-store')[0].stock == 1) or (
        state == 'AWAITING_APPROVAL' and len(gateway.created) == 1
        and directory.published_products('pg-store')[0].stock == 0)


def test_postgres_expiry_racing_dispatch_never_sends_expired_order(postgres_inventory):
    directory, _, reservations, orders, gateway, quote, order = order_fixture(postgres_inventory)
    reservations.clock = lambda: quote['expires_at']
    with ThreadPoolExecutor(max_workers=2) as pool:
        expired = pool.submit(orders.expire_prepared)
        dispatched = pool.submit(orders.dispatch, 'buyer', order['id'])
        expired.result(timeout=15)
        dispatched.result(timeout=15)
    assert orders.get('buyer', order['id'])['payment_status'] == 'CANCELED'
    assert directory.published_products('pg-store')[0].stock == 1
    assert gateway.created == []
