"""Disposable PostgreSQL worker fencing/progress; no RPC, model or wallet calls."""
import hashlib
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from commerce.reactive_foreground_store import ForegroundStore, assert_worker_fence, migrate_foreground
from tests.integration.test_reactive_operations_postgres import operations, discover  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def foreground(operations):
    ops, deployment, grant, now = operations
    before = hashlib.sha256(Path('migrations/016_reactive_operations.sql').read_bytes()).hexdigest()
    migrate_foreground(ops.engine)
    assert hashlib.sha256(Path('migrations/016_reactive_operations.sql').read_bytes()).hexdigest() == before
    return ForegroundStore(ops), ops, deployment, grant, now


def lease(foreground):
    _, ops, _, grant, _ = foreground
    discover(ops, grant)
    return ops.lease(grant['id'])


def test_requires_explicit_migration(operations):
    ops = operations[0]
    with pytest.raises(RuntimeError):
        ForegroundStore(ops)


def test_requires_verified016(postgres_inventory):
    with pytest.raises(RuntimeError):
        migrate_foreground(postgres_inventory[0].engine)


def test017_repairs_half_null_revocation_without_rewriting016(foreground):
    _, ops, _, grant, _ = foreground
    migrate_foreground(ops.engine)
    with pytest.raises(DBAPIError), ops.engine.begin() as conn:
        conn.execute(text('UPDATE reactive_operating_grants SET revoked_by=:actor WHERE id=:id'),
                     {'actor': 'merchant', 'id': grant['id']})
    with ops.engine.begin() as conn:
        ops.assert_authority(conn, grant['id'])


def test_org_lock_fence_release_and_permanent_legacy_denial(foreground):
    store, ops, _, grant, _ = foreground
    with store.session(grant['id']) as fence:
        fence.check()
        with ops.engine.begin() as conn:
            store.assert_fence(conn, grant['organization_id'], fence)
            with pytest.raises(PermissionError):
                assert_worker_fence(conn, grant['organization_id'], None, clock=ops.clock)
        with pytest.raises(PermissionError):
            with store.session(grant['id']):
                pytest.fail('Competing worker entered')
    with pytest.raises(PermissionError):
        fence.check()
    with ops.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_fence(conn, grant['organization_id'], None)
    with store.session(grant['id']) as replacement:
        assert replacement.epoch == fence.epoch + 1
        with ops.engine.begin() as conn, pytest.raises(PermissionError):
            store.assert_fence(conn, grant['organization_id'], fence)


def test_legacy_none_is_allowed_only_before_org_first_fence(foreground):
    store, ops, _, grant, _ = foreground
    with ops.engine.begin() as conn:
        store.assert_fence(conn, grant['organization_id'], None)


def test_expired_fence_and_revoked_grant_cannot_schedule(foreground):
    store, ops, _, grant, now = foreground
    with store.session(grant['id'], seconds=20) as fence:
        now[0] += 20
        with ops.engine.begin() as conn, pytest.raises(PermissionError):
            store.assert_fence(conn, grant['organization_id'], fence)
    ops.revoke_grant('merchant', grant['id'])
    with pytest.raises(PermissionError):
        with store.session(grant['id']):
            pytest.fail('Revoked grant entered')


def test_lost_dedicated_backend_is_detected_and_new_epoch_fences_old(foreground):
    store, ops, _, grant, _ = foreground
    with store.session(grant['id']) as fence:
        with ops.engine.begin() as conn:
            assert conn.execute(text('SELECT pg_terminate_backend(:pid)'), {'pid': fence.backend_pid}).scalar_one()
        with pytest.raises(PermissionError):
            fence.check()
        with store.session(grant['id']) as replacement:
            assert replacement.epoch == fence.epoch + 1
            with ops.engine.begin() as conn, pytest.raises(PermissionError):
                store.assert_fence(conn, grant['organization_id'], fence)


def test_progress_cas_is_append_only_and_survives_restart(foreground):
    store, ops, _, grant, _ = foreground
    item = lease(foreground)
    args = grant['id'], item['id'], item['lease_token']
    with store.session(grant['id']) as fence:
        assert store.load_progress(*args, fence) == (0, None)
        assert store.save_progress(*args, fence, expected_revision=0,
                                   progress={'reactive': {'next_block': 100}, 'destination': {'next_block': 200}}) == 1
        with pytest.raises(ValueError, match='revision'):
            store.save_progress(*args, fence, expected_revision=0, progress={})
        assert store.load_progress(*args, fence)[0] == 1
    restarted = ForegroundStore(ops)
    with restarted.session(grant['id']) as fence:
        revision, saved = restarted.load_progress(*args, fence)
        assert revision == 1 and saved['reactive']['next_block'] == 100
        assert restarted.save_progress(*args, fence, expected_revision=revision,
                                      progress={'reactive': {'next_block': 188}}) == 2
    for statement in ('DELETE FROM reactive_foreground_progress',
                      "UPDATE reactive_foreground_progress SET progress_json='{}'",
                      'TRUNCATE reactive_foreground_progress'):
        with pytest.raises(DBAPIError), ops.engine.begin() as conn:
            conn.exec_driver_sql(statement)


def test_progress_requires_current_lease_and_bounds(foreground):
    store, ops, _, grant, now = foreground
    item = lease(foreground)
    args = grant['id'], item['id'], item['lease_token']
    with store.session(grant['id']) as fence:
        for payload in ({'large': 'x' * 32769}, {'bad': float('nan')}, []):
            with pytest.raises(ValueError):
                store.save_progress(*args, fence, expected_revision=0, progress=payload)
        now[0] += 30
        renewed = store.renew_discovery(*args, fence)
        assert renewed['lease_until'] == now[0] + 60
        now[0] += 60
        with pytest.raises(PermissionError):
            store.load_progress(*args, fence)
        with pytest.raises(PermissionError):
            store.renew_discovery(*args, fence)
        replacement = ops.lease(grant['id'])
        assert replacement['lease_token'] != item['lease_token']
        with pytest.raises(PermissionError):
            store.save_progress(*args, fence, expected_revision=0, progress={})


def test_wrong_org_and_grant_rotation_reject_old_fence(foreground):
    store, ops, dep, grant, now = foreground
    item = lease(foreground)
    with store.session(grant['id']) as fence:
        with ops.engine.begin() as conn, pytest.raises(PermissionError):
            store.assert_fence(conn, 'other-org', fence)
        ops.issue_grant('merchant', grant['organization_id'], dep['id'],
            {'sku_versions': {'SKU-1': 1}, 'provider': 'featherless', 'model': 'reviewed-model',
             'expires_at': now[0] + 3600, 'max_daily_calls': 2})
        with pytest.raises(PermissionError):
            store.save_progress(grant['id'], item['id'], item['lease_token'], fence,
                                expected_revision=0, progress={})


@pytest.mark.parametrize('seconds', [0, 901, True, 1.5, '900'])
def test_session_duration_cannot_expand_scope(foreground, seconds):
    store, _, _, grant, _ = foreground
    with pytest.raises(ValueError):
        with store.session(grant['id'], seconds=seconds):
            pytest.fail('Invalid duration entered')
