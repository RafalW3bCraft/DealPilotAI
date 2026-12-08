"""Disposable PostgreSQL worker fencing/progress; no RPC, model or wallet calls."""
import hashlib
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from commerce.reactive_foreground_store import ForegroundStore, assert_worker_fence, migrate_foreground
from tests.integration.test_reactive_operations_postgres import operations, discover, restricted_runtime  # noqa: F401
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


def test_before017_legacy_none_does_not_grant_a_fence(operations):
    ops, _, grant, _ = operations
    with ops.engine.begin() as conn:
        assert_worker_fence(conn, grant['organization_id'], None, clock=ops.clock)
        with pytest.raises(PermissionError):
            assert_worker_fence(conn, grant['organization_id'], object(), clock=ops.clock)


def test_upgrade_refuses_existing_half_revocation_instead_of_repairing_it(operations):
    ops, _, grant, _ = operations
    with ops.engine.begin() as conn:
        conn.execute(text('UPDATE reactive_operating_grants SET revoked_by=:actor WHERE id=:id'),
                     {'actor': 'merchant', 'id': grant['id']})
    with ops.engine.begin() as conn, pytest.raises(PermissionError):
        ops.assert_authority(conn, grant['id'])
    with pytest.raises(DBAPIError):
        migrate_foreground(ops.engine)
    with ops.engine.connect() as conn:
        assert conn.execute(text("SELECT to_regclass('reactive_foreground_schema')")).scalar_one() is None
        assert conn.execute(text('SELECT revoked_by FROM reactive_operating_grants WHERE id=:id'),
                            {'id': grant['id']}).scalar_one() == 'merchant'


@pytest.mark.parametrize('mutation', [
    'ALTER TABLE reactive_foreground_progress ADD COLUMN unexpected TEXT',
    'ALTER TABLE reactive_foreground_progress DROP CONSTRAINT reactive_foreground_progress_pkey',
    'ALTER TABLE reactive_foreground_progress DISABLE TRIGGER reactive_foreground_progress_guard',
    "CREATE OR REPLACE FUNCTION reactive_foreground_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END; $$",
])
def test_forward_schema_drift_is_rejected(foreground, mutation):
    _, ops, _, _, _ = foreground
    with ops.engine.begin() as conn:
        conn.exec_driver_sql(mutation)
    with pytest.raises(RuntimeError):
        ForegroundStore(ops)


def test_restricted_runtime_supports_fencing_without_progress_mutation(foreground, restricted_runtime):
    _, ops, _, grant, _ = foreground
    runtime, role, _ = restricted_runtime
    with ops.engine.begin() as conn:
        conn.exec_driver_sql(f'GRANT INSERT ON reactive_foreground_fences,reactive_foreground_progress TO {role}')
        conn.exec_driver_sql(f'''GRANT UPDATE(token,epoch,grant_id,backend_pid,created_at,expires_at,active)
            ON reactive_foreground_fences TO {role}''')
    store = ForegroundStore(runtime)
    discover(runtime, grant)
    row = runtime.lease(grant['id'])
    with store.session(grant['id']) as fence:
        args = grant['id'], row['id'], row['lease_token'], fence
        assert store.save_progress(*args, expected_revision=0, progress={'status': 'pending'}) == 1
        assert store.load_progress(*args) == (1, {'status': 'pending'})
        for statement in ('DELETE FROM reactive_foreground_fences',
                          'UPDATE reactive_foreground_progress SET revision=2',
                          'TRUNCATE reactive_foreground_progress'):
            with runtime.engine.begin() as conn, pytest.raises(DBAPIError):
                conn.exec_driver_sql(statement)


def test_progress_restart_after_lease_reclaim_retains_history(foreground):
    store, ops, _, grant, now = foreground
    first = lease(foreground)
    with store.session(grant['id']) as fence:
        store.save_progress(grant['id'], first['id'], first['lease_token'], fence,
                            expected_revision=0, progress={'reactive': {'next_block': 88}})
    now[0] += 61
    replacement = ops.lease(grant['id'])
    assert replacement['lease_token'] != first['lease_token']
    restarted = ForegroundStore(ops)
    with restarted.session(grant['id']) as fence:
        assert restarted.load_progress(grant['id'], replacement['id'], replacement['lease_token'], fence) == (
            1, {'reactive': {'next_block': 88}})


def test_progress_cannot_renew_dispatched_or_billed_claim(foreground):
    store, ops, _, grant, now = foreground
    row = lease(foreground)
    with store.session(grant['id']) as fence:
        with ops.engine.begin() as conn:
            conn.execute(text('''INSERT INTO reactive_advice_runs
                (id,origin_key,organization_id,actor_id,binding_sha256,evidence_json,evidence_sha256,
                 grant_json,model_transport,state,created_at,updated_at)
                VALUES(:id,:key,:org,'merchant',:digest,'{}',:digest,'{}','injected','CLAIMED',:now,:now)'''),
                {'id': 'a' * 32, 'key': row['event_key'], 'org': grant['organization_id'],
                 'digest': 'b' * 64, 'now': now[0]})
            ops.bind_dispatch(conn, grant['id'], row['id'], row['lease_token'], 'a' * 32)
        for operation in (store.load_progress, store.renew_discovery):
            with pytest.raises(PermissionError):
                operation(grant['id'], row['id'], row['lease_token'], fence)
        assert ops.lease(grant['id']) is None


def test_partial_forward_schema_does_not_bypass_legacy_denial(operations):
    ops, _, grant, _ = operations
    with ops.engine.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE reactive_foreground_fences(unmanaged INTEGER)')
    with ops.engine.begin() as conn, pytest.raises(RuntimeError, match='Partial'):
        assert_worker_fence(conn, grant['organization_id'], None, clock=ops.clock)
    with pytest.raises(RuntimeError):
        migrate_foreground(ops.engine)


def test_actual017_backup_restore_preserves_progress_and_fence_epoch(foreground):
    import os
    import re
    import subprocess
    store, ops, _, grant, _ = foreground
    item = lease(foreground)
    with store.session(grant['id']) as fence:
        old_epoch = fence.epoch
        store.save_progress(grant['id'], item['id'], item['lease_token'], fence,
                            expected_revision=0, progress={'reactive': {'next_block': 88}})
    url = ops.engine.url
    assert url.database == 'dealpilot_test' and url.host in {'localhost', '127.0.0.1', '::1'}
    with ops.engine.connect() as conn:
        schema = conn.execute(text('SELECT current_schema()')).scalar_one()
    assert re.fullmatch('holds_test_[a-f0-9]{32}', schema)
    env = dict(os.environ, PGPASSWORD=url.password or '')
    container = os.environ.get('REACTIVE_TEST_PG_CONTAINER', '')
    args = ['-h', '127.0.0.1' if container else url.host,
            '-p', '5432' if container else str(url.port or 5432), '-U', url.username, '-d', url.database]
    prefix = ['docker', 'exec', '--env', 'PGPASSWORD', container] if container else []
    dumped = subprocess.run([*prefix, 'pg_dump', *args, '--schema', schema, '--no-owner', '--no-privileges'],
                            capture_output=True, env=env, timeout=30, check=True)
    assert b'reactive_foreground_progress' in dumped.stdout
    with ops.engine.begin() as conn:
        conn.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
    prefix = ['docker', 'exec', '--interactive', '--env', 'PGPASSWORD', container] if container else []
    restored = subprocess.run([*prefix, 'psql', *args, '-X', '-v', 'ON_ERROR_STOP=1'],
                              input=dumped.stdout, capture_output=True, env=env, timeout=30)
    assert restored.returncode == 0, 'Disposable017 restore failed; inspect captured stderr privately'
    migrate_foreground(ops.engine)
    restarted = ForegroundStore(ops)
    with restarted.session(grant['id']) as new:
        assert new.epoch == old_epoch + 1
        assert restarted.load_progress(grant['id'], item['id'], item['lease_token'], new) == (
            1, {'reactive': {'next_block': 88}})
