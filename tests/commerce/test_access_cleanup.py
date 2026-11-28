"""Bounded access-record retention; never financial or ownership cleanup."""
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import event, func, insert, select

from commerce.access_cleanup import cleanup_expired_access
from commerce.browser_sessions import browser_sessions, legacy_guest_cutovers, metadata as session_metadata
from commerce.merchant_directory import MerchantDirectory, platform_audit
from commerce.request_limits import request_windows, metadata as quota_metadata


@pytest.fixture
def cleanup_engine(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/cleanup.sqlite')
    session_metadata.create_all(directory.engine)
    quota_metadata.create_all(directory.engine)
    try:
        yield directory.engine
    finally:
        directory.close()


def seed(engine, count=5):
    with engine.begin() as conn:
        conn.execute(insert(browser_sessions), [dict(token_hash=f'{i:064x}', payload='encrypted-test',
            version=1, expires_at=1000) for i in range(count)] + [
            dict(token_hash='a'*64, payload='grace', version=1, expires_at=6500),
            dict(token_hash='b'*64, payload='active', version=1, expires_at=11000)])
        conn.execute(insert(request_windows), [dict(key_hash='c'*64, window_start=i,
            count=1, expires_at=1000) for i in range(count)] + [
            dict(key_hash='c'*64, window_start=11000, count=4, expires_at=12000)])
        conn.execute(insert(legacy_guest_cutovers).values(actor_hash='d'*64, consumed_at=1000))


def count(engine, table):
    with engine.connect() as conn:
        return conn.execute(select(func.count()).select_from(table)).scalar_one()


def test_dry_run_is_read_only_and_counts_only_one_bounded_batch(cleanup_engine):
    seed(cleanup_engine)
    before = count(cleanup_engine, platform_audit)
    report = cleanup_expired_access(cleanup_engine, batch_size=2, clock=lambda:10000)
    assert report == {'observed_at':10000, 'cutoff':6400, 'grace_seconds':3600,
        'batch_size_per_table':2, 'applied':False, 'browser_sessions':2,
        'request_windows':2, 'audit_event_id':None, 'backlog_total_not_counted':True}
    assert count(cleanup_engine, browser_sessions) == 7
    assert count(cleanup_engine, request_windows) == 6
    assert count(cleanup_engine, platform_audit) == before


def test_apply_is_bounded_repeatable_and_preserves_active_grace_and_guest_history(cleanup_engine):
    seed(cleanup_engine)
    results = [cleanup_expired_access(cleanup_engine, apply=True, batch_size=2, clock=lambda:10000)
               for _ in range(4)]
    assert [r['browser_sessions'] for r in results] == [2,2,1,0]
    assert [r['request_windows'] for r in results] == [2,2,1,0]
    assert count(cleanup_engine, browser_sessions) == 2
    assert count(cleanup_engine, request_windows) == 1
    assert count(cleanup_engine, legacy_guest_cutovers) == 1
    with cleanup_engine.connect() as conn:
        records = conn.execute(select(platform_audit).where(
            platform_audit.c.operation == 'access_records_cleanup')).mappings().all()
    assert len(records) == 4
    assert all(r['actor_id'] == 'internal-maintenance' and r['organization_id'] is None for r in records)
    assert sum(json.loads(r['reason'])['browser_sessions'] for r in records) == 5
    assert all('encrypted-test' not in r['reason'] and 'token_hash' not in r['reason'] for r in records)


@pytest.mark.parametrize('patch', [dict(batch_size=True), dict(batch_size=0), dict(batch_size=1001),
    dict(batch_size=2.5), dict(grace_seconds=0), dict(grace_seconds=True),
    dict(grace_seconds=604801), dict(apply='yes'), dict(require_managed_schema='yes'), dict(clock=lambda:float('nan')),
    dict(clock=lambda:True), dict(clock=lambda:-1)])
def test_invalid_policy_never_mutates_storage(cleanup_engine, patch):
    seed(cleanup_engine)
    with pytest.raises(ValueError):
        cleanup_expired_access(cleanup_engine, **patch)
    assert count(cleanup_engine, browser_sessions) == 7
    assert count(cleanup_engine, request_windows) == 6


def test_audit_failure_rolls_back_both_deletions(cleanup_engine):
    seed(cleanup_engine)
    def fail_audit(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO platform_audit_events'):
            raise RuntimeError('synthetic audit failure')
    event.listen(cleanup_engine, 'before_cursor_execute', fail_audit)
    try:
        with pytest.raises(RuntimeError, match='synthetic audit failure'):
            cleanup_expired_access(cleanup_engine, apply=True, batch_size=2, clock=lambda:10000)
    finally:
        event.remove(cleanup_engine, 'before_cursor_execute', fail_audit)
    assert count(cleanup_engine, browser_sessions) == 7
    assert count(cleanup_engine, request_windows) == 6


def test_unsupported_backend_fails_before_opening_a_connection():
    with pytest.raises(ValueError, match='SQLite or PostgreSQL required'):
        cleanup_expired_access(SimpleNamespace(dialect=SimpleNamespace(name='unsupported')))


def test_explicit_managed_gate_rejects_unmanaged_shape_before_any_deletion(cleanup_engine):
    seed(cleanup_engine)
    with pytest.raises(RuntimeError, match='Platform schema is incomplete'):
        cleanup_expired_access(cleanup_engine, apply=True, require_managed_schema=True, clock=lambda:10000)
    assert count(cleanup_engine, browser_sessions) == 7
