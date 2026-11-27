"""Additive schema upgrades preserve data and reject migration drift."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url

from commerce.platform_migrations import migrate_platform, verify_platform_schema
from commerce.storage import CommerceStorage
from commerce.merchant_directory import MerchantDirectory


@pytest.mark.parametrize('backend', ['sqlite', 'postgresql'])
def test_additive_platform_migrations_repeat_without_losing_catalog(tmp_path, backend):
    url = f'sqlite:///{tmp_path}/migration.db'
    if backend == 'postgresql':
        url = os.environ.get('TEST_POSTGRES_URL', '')
        if not url:
            pytest.skip('TEST_POSTGRES_URL required')
        if make_url(url).database != 'dealpilot_test' or make_url(url).get_backend_name() != 'postgresql':
            pytest.fail('Only isolated dealpilot_test PostgreSQL is permitted')
    core = CommerceStorage(url)
    core.engine.dispose()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: migrate_platform(url), range(2)))
    directory = MerchantDirectory(url, create_schema=False)
    try:
        verify_platform_schema(url)
        from uuid import uuid4
        actor = uuid4().hex
        org = directory.apply(actor, 'Preserved Merchant', 'preserved-' + actor[:12])
        migrate_platform(url)
        assert directory.memberships(actor)[0]['organization_id'] == org
        tables = inspect(directory.engine).get_table_names()
        for expected in ['browser_sessions', 'request_windows', 'tenant_products', 'service_requests',
                         'community_threads', 'support_messages', 'guest_order_claims', 'legacy_guest_cutovers',
                         'tenant_goods_quotes', 'tenant_inventory_holds', 'tenant_goods_orders']:
            assert expected in tables
    finally:
        directory.close()


def test_migration_checksum_drift_fails_closed(tmp_path, monkeypatch):
    from commerce import platform_migrations
    url = f'sqlite:///{tmp_path}/migration.db'
    core = CommerceStorage(url)
    core.engine.dispose()
    migrate_platform(url)
    root = tmp_path / 'sql'
    root.mkdir()
    for name in ['003_browser_sessions.sql', '004_shared_request_limits.sql', '005_platform.sqlite.sql',
                 '006_legacy_identity_links.sql', '007_legacy_guest_cutovers.sql', '008_tenant_inventory_holds.sql',
                 '009_tenant_goods_orders.sql']:
        (root / name).write_text((platform_migrations.ROOT / name).read_text())
    (root / '003_browser_sessions.sql').write_text('-- changed\n' + (root / '003_browser_sessions.sql').read_text())
    monkeypatch.setattr(platform_migrations, 'ROOT', root)
    with pytest.raises(RuntimeError, match='checksum'):
        migrate_platform(url)


def test_upgrade_adds_cutover_journal_without_invalidating_database_sessions(tmp_path, monkeypatch):
    from commerce import platform_migrations
    from commerce.browser_sessions import BrowserSessionStore
    url = f'sqlite:///{tmp_path}/upgrade.db'
    core = CommerceStorage(url)
    core.engine.dispose()
    current_files = platform_migrations._files
    with monkeypatch.context() as patch:
        patch.setattr(platform_migrations, '_files', lambda dialect: current_files(dialect)[:-1])
        migrate_platform(url)
    store = BrowserSessionStore(url, 'isolated-upgrade-test-secret', create_schema=False)
    try:
        token, version = store.create({'actor_id': 'a' * 32, 'firebase_session': 'existing-test-session'})
        with pytest.raises(RuntimeError, match='schema is incomplete'):
            verify_platform_schema(url)
        migrate_platform(url)
        verify_platform_schema(url)
        assert store.load(token) == ({'actor_id': 'a' * 32, 'firebase_session': 'existing-test-session'}, version)
    finally:
        store.close()


def test_migrated_sql_schema_accepts_tenant_quote_foreign_keys(tmp_path):
    from commerce.merchant_catalog import MerchantCatalog
    from commerce.tenant_reservations import TenantReservations
    from tests.commerce.test_merchant_catalog import product
    url = f'sqlite:///{tmp_path}/quote-migration.db'
    core = CommerceStorage(url)
    core.engine.dispose()
    migrate_platform(url)
    directory = MerchantDirectory(url, create_schema=False)
    try:
        directory.bootstrap_platform_owner('admin')
        org = directory.apply('merchant', 'Migrated store', 'migrated-store')
        directory.decide('admin', org, 'approved', 'Verified migration test')
        MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant', product())
        service = TenantReservations(directory)
        quote = service.quote('buyer', 'migrated-store', 'SKU-1', 1, 'migration-quote')
        assert service.reserve('buyer', quote['id'])['status'] == 'HELD'
    finally:
        directory.close()
