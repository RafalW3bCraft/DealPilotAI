"""Actual disposable PostgreSQL retention locking/rollback; no hosted data."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import event, select, update
from sqlalchemy.exc import OperationalError

from commerce.access_cleanup import cleanup_expired_access
from commerce.browser_sessions import browser_sessions, legacy_guest_cutovers
from commerce.merchant_directory import platform_audit
from commerce.request_limits import request_windows
from commerce.tenant_orders import TenantOrders
from commerce.tenant_reservations import goods_quotes, inventory_holds, tenant_orders
from commerce.merchant_catalog import tenant_products
from tests.commerce.test_access_cleanup import seed, count
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


def test_concurrent_batches_partition_old_rows_without_erasing_guest_history(postgres_inventory):
    directory, _, _ = postgres_inventory
    seed(directory.engine, count=8)
    with ThreadPoolExecutor(max_workers=2) as pool:
        reports = list(pool.map(lambda _:cleanup_expired_access(directory.engine,
            apply=True, batch_size=3, clock=lambda:10000), range(2)))
    assert sum(r['browser_sessions'] for r in reports) == 6
    assert sum(r['request_windows'] for r in reports) == 6
    assert len({r['audit_event_id'] for r in reports}) == 2
    assert count(directory.engine, browser_sessions) == 4
    assert count(directory.engine, request_windows) == 3
    assert count(directory.engine, legacy_guest_cutovers) == 1
    final = cleanup_expired_access(directory.engine, apply=True, clock=lambda:10000)
    assert (final['browser_sessions'], final['request_windows']) == (2,2)


def test_locked_session_rows_are_skipped_not_waited_for(postgres_inventory):
    directory, _, _ = postgres_inventory
    seed(directory.engine)
    with directory.engine.begin() as conn:
        locked = conn.execute(select(browser_sessions.c.token_hash).where(
            browser_sessions.c.expires_at == 1000).order_by(browser_sessions.c.token_hash).limit(3)
            .with_for_update()).scalars().all()
        assert len(locked) == 3
        with ThreadPoolExecutor(max_workers=1) as pool:
            report = pool.submit(cleanup_expired_access, directory.engine,
                apply=True, batch_size=3, clock=lambda:10000).result(timeout=5)
        assert (report['browser_sessions'], report['request_windows']) == (2,3)
        assert set(conn.execute(select(browser_sessions.c.token_hash)).scalars()) >= set(locked)


def test_audit_failure_rolls_back_both_tables_on_postgres(postgres_inventory):
    directory, _, _ = postgres_inventory
    seed(directory.engine)
    def deny_audit(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO platform_audit_events'):
            raise RuntimeError('synthetic permission failure')
    event.listen(directory.engine, 'before_cursor_execute', deny_audit)
    try:
        with pytest.raises(RuntimeError, match='synthetic permission failure'):
            cleanup_expired_access(directory.engine, apply=True, clock=lambda:10000)
    finally:
        event.remove(directory.engine, 'before_cursor_execute', deny_audit)
    assert count(directory.engine, browser_sessions) == 7
    assert count(directory.engine, request_windows) == 6
    with directory.engine.connect() as conn:
        assert conn.execute(select(platform_audit.c.id).where(
            platform_audit.c.operation == 'access_records_cleanup')).first() is None


def test_cleanup_never_releases_or_removes_expired_order_stock(postgres_inventory):
    directory, _, reservations = postgres_inventory
    organization = directory.memberships('merchant')[0]['organization_id']
    quote = reservations.quote('buyer', 'pg-store', 'SKU-1', 1, 'maintenance-is-not-reconciliation')
    reservations.reserve('buyer', quote['id'])
    orders = TenantOrders(reservations, gateway=object(), recipients={organization:'A'*13})
    orders.prepare('buyer', quote['id'])
    with directory.engine.begin() as conn:
        conn.execute(update(tenant_orders).values(created_at=1, expires_at=1000))
        conn.execute(update(inventory_holds).values(expires_at=1000))
    tables = (goods_quotes, inventory_holds, tenant_orders, tenant_products)
    with directory.engine.connect() as conn:
        before = [conn.execute(select(table)).mappings().all() for table in tables]
    seed(directory.engine)
    cleanup_expired_access(directory.engine, apply=True, clock=lambda:10000)
    with directory.engine.connect() as conn:
        after = [conn.execute(select(table)).mappings().all() for table in tables]
    assert after == before
    # Public payment_status projects PREPARED past expiry as EXPIRED; compare
    # persisted financial authority instead of that presentation-only field.
    assert after[2][0]['state'] == 'PREPARED'


@pytest.mark.parametrize('locked_table', ['platform_migration_checksums', 'platform_audit_events'])
def test_preflight_and_audit_lock_waits_abort_the_whole_batch(postgres_inventory, locked_table):
    directory, _, _ = postgres_inventory
    seed(directory.engine)
    with directory.engine.begin() as conn:
        # Fixed test allowlist; this identifier is never operator/browser input.
        conn.exec_driver_sql(f'LOCK TABLE {locked_table} IN ACCESS EXCLUSIVE MODE')
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(cleanup_expired_access, directory.engine, apply=True,
                require_managed_schema=True, clock=lambda:10000)
            with pytest.raises(OperationalError) as error:
                future.result(timeout=8)
            assert error.value.orig.sqlstate in {'55P03', '57014'}
    assert count(directory.engine, browser_sessions) == 7
    assert count(directory.engine, request_windows) == 6
