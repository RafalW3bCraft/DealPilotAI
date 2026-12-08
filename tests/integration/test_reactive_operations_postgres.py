"""Local PostgreSQL operating-store acceptance; no chains, models or credits."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from commerce.reactive_advice import migrate_advice, runs, usage
from commerce.reactive_operations import ReactiveOperations, migrate_operations
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def operations(postgres_inventory):
    directory, _, _ = postgres_inventory
    migrate_advice(directory.engine)
    migrate_operations(directory.engine)
    now = [2_000_000_000]
    store = ReactiveOperations(directory, clock=lambda: now[0], require_restricted_role=False)
    org = directory.memberships('merchant')[0]['organization_id']
    deployment = store.register_deployment('merchant', org, {'policy': 'test', 'chain_ids': [84532, 5318007, 1301]})
    grant = store.issue_grant('merchant', org, deployment['id'], {'sku_versions': {'SKU-1': 1},
        'provider': 'featherless', 'model': 'reviewed-model', 'expires_at': now[0] + 3600, 'max_daily_calls': 2})
    return store, deployment, grant, now


def event(tx='ab'):
    return {'contract': '0x' + '11' * 20, 'tx_hash': '0x' + tx * 32,
        'log_index': 0, 'block_hash': '0x' + '22' * 32, 'block_number': 100}


def discover(store, grant, **kwargs):
    return store.discover(grant['id'], 84532, expected_cursor=100, next_block=110,
        events=[event()], **kwargs)


def test_explicit_migration_and_immutable_deployment(operations):
    store, deployment, _, _ = operations
    migrate_operations(store.engine)
    with pytest.raises(DBAPIError), store.engine.begin() as conn:
        conn.execute(text("UPDATE reactive_operating_deployments SET policy_json='{}'"))
    assert store.get_deployment(deployment['id'])['policy_json'] == deployment['policy_json']


def test_grant_epoch_revokes_old_authority_and_expiry(operations):
    store, deployment, grant, now = operations
    replacement = store.issue_grant('merchant', grant['organization_id'], deployment['id'],
        {'sku_versions': {'SKU-1': 1}, 'provider': 'featherless', 'model': 'reviewed-model',
         'expires_at': now[0] + 50, 'max_daily_calls': 2})
    assert replacement['epoch'] == grant['epoch'] + 1
    with store.engine.begin() as conn:
        with pytest.raises(PermissionError):
            store.assert_authority(conn, grant['id'])
        store.assert_authority(conn, replacement['id'], phase='publish')
    now[0] += 50
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_authority(conn, replacement['id'])


def test_atomic_cursor_duplicate_and_stable_reorg_identity(operations):
    store, _, grant, _ = operations
    first = discover(store, grant)
    changed = event()
    changed['block_hash'] = '0x' + '33' * 32
    assert store.logical_event_key(84532, event()) == store.logical_event_key(84532, changed)
    with pytest.raises(ValueError, match='cursor'):
        discover(store, grant)
    assert len(first) == 1 and store.cursor(grant['id'], 84532) == 110
    assert len(store.discover(grant['id'], 84532, expected_cursor=110, next_block=120,
        events=[dict(changed, block_number=115)])) == 1
    assert len(store.queue(grant['id'])) == 1


def test_invalid_event_rolls_back_cursor(operations):
    store, _, grant, _ = operations
    with pytest.raises(ValueError):
        store.discover(grant['id'], 84532, expected_cursor=100, next_block=110,
            events=[event(), dict(event('cd'), log_index=-1)])
    assert store.cursor(grant['id'], 84532) is None and store.queue(grant['id']) == []


def test_discovery_lease_reclaim_never_reclaims_claimed_model(operations):
    store, _, grant, now = operations
    discover(store, grant)
    first = store.lease(grant['id'])
    assert store.lease(grant['id']) is None
    now[0] += 61
    second = store.lease(grant['id'])
    assert second['lease_token'] != first['lease_token']
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.bind_dispatch(conn, grant['id'], first['id'], first['lease_token'], 'a' * 32)
    with store.engine.begin() as conn:
        conn.execute(usage.insert().values(organization_id=grant['organization_id'], utc_day=now[0] // 86400, attempts=1))
        conn.execute(runs.insert().values(id='a' * 32, origin_key=second['event_key'],
            organization_id=grant['organization_id'], actor_id='merchant', binding_sha256='b' * 64,
            evidence_json='{}', evidence_sha256='b' * 64, grant_json='{}', model_transport='injected',
            state='CLAIMED', created_at=now[0], updated_at=now[0]))
        store.bind_dispatch(conn, grant['id'], second['id'], second['lease_token'], 'a' * 32)
    now[0] += 61
    assert store.lease(grant['id']) is None  # No paid CLAIMED job ever becomes discoverable.


def test_concurrent_discovery_and_lease_have_one_winner(operations):
    store, _, grant, _ = operations
    def scan(_):
        try:
            return discover(store, grant)
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(result is not None for result in pool.map(scan, range(2))) == 1
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(result is not None for result in pool.map(lambda _: store.lease(grant['id']), range(2))) == 1


def test_observations_and_reconciliation_append_only(operations):
    store, _, grant, _ = operations
    row = discover(store, grant)[0]
    store.append_observation(grant['id'], row['id'], 'INVALIDATED', {'reason': 'reorg'})
    store.reconcile(grant['id'], row['id'], 'manual-review', {'checked': True})
    for table in ('reactive_operating_observations', 'reactive_operating_reconciliations'):
        with pytest.raises(DBAPIError), store.engine.begin() as conn:
            conn.execute(text('DELETE FROM ' + table))
    assert store.queue(grant['id'])[0]['state'] == 'DISCOVERED'


def test_live_membership_and_catalog_version_are_rechecked(operations):
    store, _, grant, _ = operations
    with store.engine.begin() as conn:
        conn.execute(text("UPDATE tenant_products SET version=version+1"))
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_authority(conn, grant['id'], phase='publish')


def test_migration_requires_verified_existing_advice_schema(postgres_inventory):
    directory, _, _ = postgres_inventory
    with pytest.raises(RuntimeError, match='explicit optional Reactive advice'):
        migrate_operations(directory.engine)
    migrate_advice(directory.engine)
    with pytest.raises(RuntimeError, match='explicit Reactive operations'):
        ReactiveOperations(directory, require_restricted_role=False)


@pytest.mark.parametrize('mutation', [
    'ALTER TABLE reactive_operating_queue DROP CONSTRAINT reactive_operating_queue_event_key_key',
    'ALTER TABLE reactive_operating_queue ADD COLUMN unexpected TEXT',
    'ALTER TABLE reactive_operating_grants DISABLE TRIGGER reactive_operating_grants_guard',
    "CREATE OR REPLACE FUNCTION reactive_operating_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END; $$",
])
def test_schema_drift_fails_closed(operations, mutation):
    store, _, _, _ = operations
    with store.engine.begin() as conn:
        conn.exec_driver_sql(mutation)
    with pytest.raises(RuntimeError):
        ReactiveOperations(store.directory, require_restricted_role=False)


def test_revoke_and_membership_suspension_blocks_all_authority(operations):
    store, _, grant, _ = operations
    store.revoke_grant('merchant', grant['id'])
    store.revoke_grant('merchant', grant['id'])  # Idempotent irreversible revoke.
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_authority(conn, grant['id'])
    with pytest.raises(DBAPIError), store.engine.begin() as conn:
        conn.execute(text('UPDATE reactive_operating_grants SET revoked_at=NULL'))


def test_authority_cannot_be_borrowed_by_other_organization(operations):
    store, dep, _, now = operations
    org = store.directory.apply('outsider', 'Other merchant', 'other-merchant')
    store.directory.decide('admin', org, 'approved', 'Fixture approval')
    with pytest.raises(PermissionError, match='organization'):
        store.issue_grant('outsider', org, dep['id'], {'sku_versions': {'SKU-1': 1},
            'provider': 'featherless', 'model': 'other-model', 'expires_at': now[0] + 50, 'max_daily_calls': 2})


def test_maximum_two_attempt_grant_and_exact_payload(operations):
    store, dep, grant, now = operations
    payload = {'sku_versions': {'SKU-1': 1}, 'provider': 'featherless', 'model': 'model',
        'expires_at': now[0] + 50, 'max_daily_calls': 3}
    with pytest.raises(ValueError):
        store.issue_grant('merchant', grant['organization_id'], dep['id'], payload)
    with pytest.raises(ValueError):
        store.issue_grant('merchant', grant['organization_id'], dep['id'], dict(payload, max_daily_calls=2, api_key='forbidden'))


def test_dispatch_transaction_failure_retains_lease_not_billed_claim(operations):
    store, _, grant, now = operations
    discover(store, grant)
    row = store.lease(grant['id'])
    with pytest.raises(RuntimeError), store.engine.begin() as conn:
        conn.execute(usage.insert().values(organization_id=grant['organization_id'], utc_day=now[0] // 86400, attempts=1))
        conn.execute(runs.insert().values(id='a' * 32, origin_key=row['event_key'],
            organization_id=grant['organization_id'], actor_id='merchant', binding_sha256='b' * 64,
            evidence_json='{}', evidence_sha256='b' * 64, grant_json='{}', model_transport='injected',
            state='CLAIMED', created_at=now[0], updated_at=now[0]))
        store.bind_dispatch(conn, grant['id'], row['id'], row['lease_token'], 'a' * 32)
        raise RuntimeError('Simulated pre-commit interruption')
    assert store.queue(grant['id'])[0]['state'] == 'LEASED'
    with store.engine.connect() as conn:
        assert conn.execute(text('SELECT count(*) FROM reactive_advice_runs')).scalar_one() == 0
        assert conn.execute(text('SELECT count(*) FROM reactive_advice_usage')).scalar_one() == 0


@pytest.fixture
def restricted_runtime(operations):
    """An actual direct LOGIN role, not SET ROLE under the schema owner."""
    from types import SimpleNamespace
    from uuid import uuid4
    from sqlalchemy import create_engine
    store, _, _, _ = operations
    role = 'reactive_test_' + uuid4().hex
    password = uuid4().hex + uuid4().hex
    with store.engine.connect() as conn:
        schema = conn.execute(text('SELECT current_schema()')).scalar_one()
    assert schema.startswith('holds_test_')
    update_columns = {
        'reactive_advice_runs': 'state,result_json,result_sha256,updated_at',
        'reactive_advice_usage': 'attempts',
        'reactive_operating_grants': 'revoked_at,revoked_by',
        'reactive_operating_cursors': 'next_block',
        'reactive_operating_queue': 'state,lease_token,lease_until,worker,advice_run_id',
        # PostgreSQL SELECT FOR UPDATE requires UPDATE on at least one column.
        'merchant_storefronts': 'reactive_lock_marker', 'platform_memberships': 'reactive_lock_marker',
        'tenant_products': 'reactive_lock_marker',
    }
    tables = ('reactive_advice_runs', 'reactive_advice_usage', 'reactive_operating_deployments',
        'reactive_operating_grants', 'reactive_operating_cursors', 'reactive_operating_queue',
        'reactive_operating_observations', 'reactive_operating_reconciliations')
    runtime_engine = None
    try:
        with store.engine.begin() as conn:
            conn.exec_driver_sql(f"CREATE ROLE {role} LOGIN PASSWORD '{password}' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS")
            conn.exec_driver_sql(f'GRANT USAGE ON SCHEMA {schema} TO {role}')
            conn.exec_driver_sql(f'GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO {role}')
            for table in tables:
                conn.exec_driver_sql(f'GRANT INSERT ON {table} TO {role}')
            for table, columns in update_columns.items():
                conn.exec_driver_sql(f'GRANT UPDATE({columns}) ON {table} TO {role}')
        runtime_engine = create_engine(store.engine.url.set(username=role, password=password), hide_parameters=True)
        runtime = ReactiveOperations(SimpleNamespace(engine=runtime_engine), clock=store.clock)
        yield runtime, role, schema
    finally:
        if runtime_engine is not None:
            runtime_engine.dispose()
        with store.engine.begin() as conn:
            conn.exec_driver_sql(f'DROP OWNED BY {role}')
            conn.exec_driver_sql(f'DROP ROLE {role}')


def test_restricted_runtime_rejects_owner_and_accepts_minimal_login(operations, restricted_runtime):
    store, deployment, grant, _ = operations
    runtime, _, _ = restricted_runtime
    with pytest.raises(PermissionError, match='Restricted'):
        ReactiveOperations(store.directory)
    assert runtime.get_deployment(deployment['id']) == deployment
    with runtime.engine.connect() as conn:
        identity = conn.execute(text('SELECT current_user,session_user')).one()
        assert identity[0] == identity[1]
    discover(runtime, grant)
    assert runtime.cursor(grant['id'], 84532) == 110
    assert runtime.lease(grant['id'])['state'] == 'LEASED'
    runtime.revoke_grant('merchant', grant['id'])
    with pytest.raises(PermissionError):
        runtime.queue(grant['id'])


@pytest.mark.parametrize('statement', [
    "UPDATE platform_memberships SET role='owner'",
    "UPDATE merchant_storefronts SET status='approved'",
    "UPDATE tenant_products SET version=version+1",
])
def test_runtime_can_lock_but_cannot_change_commercial_authority(restricted_runtime, statement):
    runtime, _, _ = restricted_runtime
    with runtime.engine.begin() as conn, pytest.raises(DBAPIError):
        conn.exec_driver_sql(statement)


@pytest.mark.parametrize('mutation', [
    'GRANT DELETE ON reactive_operating_queue TO {role}',
    'GRANT UPDATE(policy_json) ON reactive_operating_deployments TO {role}',
    'GRANT INSERT ON reactive_operating_schema TO {role}',
    'GRANT UPDATE(grant_json) ON reactive_operating_grants TO {role}',
    'GRANT UPDATE(event_json) ON reactive_operating_queue TO {role}',
    'GRANT pg_read_all_data TO {role}',
    'GRANT CREATE ON SCHEMA {schema} TO {role}',
    'GRANT UPDATE(role) ON platform_memberships TO {role}',
    'GRANT UPDATE(status) ON merchant_storefronts TO {role}',
    'GRANT UPDATE(content) ON tenant_products TO {role}',
])
def test_each_transaction_rechecks_runtime_privileges(operations, restricted_runtime, mutation):
    store, deployment, _, _ = operations
    runtime, role, schema = restricted_runtime
    assert runtime.get_deployment(deployment['id'])
    with store.engine.begin() as conn:
        conn.exec_driver_sql(mutation.format(role=role, schema=schema))
    with pytest.raises(PermissionError, match='Restricted'):
        runtime.get_deployment(deployment['id'])


def test_historical_observation_after_revocation_never_renews_authority(operations):
    store, _, grant, now = operations
    row = discover(store, grant)[0]
    store.revoke_grant('merchant', grant['id'])
    now[0] += 7200
    store.append_observation(grant['id'], row['id'], 'INVALIDATED', {'reason': 'grant-revoked'})
    store.reconcile(grant['id'], row['id'], 'inspection-only', {'retry': False})
    with store.engine.begin() as conn, pytest.raises(PermissionError):
        store.assert_authority(conn, grant['id'])
    with store.engine.connect() as conn:
        assert conn.execute(text('SELECT state FROM reactive_operating_queue')).scalar_one() == 'DISCOVERED'
        assert conn.execute(text('SELECT count(*) FROM reactive_advice_usage')).scalar_one() == 0


def test_overlap_discovers_once_without_rewinding_cursor(operations):
    store, _, grant, _ = operations
    discover(store, grant)
    assert len(store.discover(grant['id'], 84532, expected_cursor=110, next_block=120,
        events=[event()], overlap_blocks=12)) == 1
    assert store.cursor(grant['id'], 84532) == 120 and len(store.queue(grant['id'])) == 1
    with pytest.raises(ValueError):
        store.discover(grant['id'], 84532, expected_cursor=120, next_block=130,
            events=[event()], overlap_blocks=12)


def test_actual_schema_backup_restore_retains_epoch_and_lease(operations):
    import os
    import re
    import subprocess
    store, deployment, grant, _ = operations
    discover(store, grant)
    leased = store.lease(grant['id'])
    url = store.engine.url
    assert url.database == 'dealpilot_test' and url.host in {'localhost', '127.0.0.1', '::1'}
    with store.engine.connect() as conn:
        schema = conn.execute(text('SELECT current_schema()')).scalar_one()
    assert re.fullmatch('holds_test_[a-f0-9]{32}', schema)
    env = dict(os.environ, PGPASSWORD=url.password or '')
    container = os.environ.get('REACTIVE_TEST_PG_CONTAINER', '')
    args = ['-h', '127.0.0.1' if container else url.host,
            '-p', '5432' if container else str(url.port or 5432), '-U', url.username, '-d', url.database]
    prefix = ['docker', 'exec', '--env', 'PGPASSWORD', container] if container else []
    dump = subprocess.run([*prefix, 'pg_dump', *args, '--schema', schema,
        '--no-owner', '--no-privileges'], capture_output=True, env=env, timeout=30, check=True)
    assert dump.stdout and b'reactive_operating_grants' in dump.stdout
    with store.engine.begin() as conn:
        conn.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
    prefix = ['docker', 'exec', '--interactive', '--env', 'PGPASSWORD', container] if container else []
    restored = subprocess.run([*prefix, 'psql', *args, '-X', '-v', 'ON_ERROR_STOP=1'],
        input=dump.stdout, capture_output=True, env=env, timeout=30)
    assert restored.returncode == 0, 'Disposable schema restore failed; inspect captured stderr privately'
    restarted = ReactiveOperations(store.directory, clock=store.clock, require_restricted_role=False)
    migrate_operations(store.engine)
    assert restarted.get_deployment(deployment['id']) == deployment
    assert restarted.queue(grant['id'])[0]['lease_token'] == leased['lease_token']
    assert restarted.cursor(grant['id'], 84532) == 110


def test_revocation_preserves_exact_revoking_operator(operations):
    store, _, grant, now = operations
    with store.engine.begin() as conn:
        conn.execute(text("INSERT INTO platform_memberships(actor_id,organization_id,role) VALUES('other-operator',:org,'operator')"),
            {'org': grant['organization_id']})
    store.revoke_grant('other-operator', grant['id'])
    store.revoke_grant('merchant', grant['id'])
    with store.engine.connect() as conn:
        retained = conn.execute(text('SELECT * FROM reactive_operating_grants')).mappings().one()
        assert retained['revoked_at'] == now[0] and retained.get('revoked_by') == 'other-operator'


@pytest.mark.parametrize('chain,changes', [
    (True, {}), (0, {}), (2**63, {}), (84532, {'log_index': True}),
    (84532, {'contract': '0x00'}), (84532, {'tx_hash': 'not-a-transaction'}),
])
def test_logical_identity_rejects_noncanonical_security_inputs(chain, changes):
    with pytest.raises(ValueError):
        ReactiveOperations.logical_event_key(chain, dict(event(), **changes))


def test_superuser_session_cannot_hide_behind_restricted_set_role(operations):
    from uuid import uuid4
    store, _, _, _ = operations
    role = 'reactive_test_' + uuid4().hex
    with store.engine.connect() as conn:
        schema = conn.execute(text('SELECT current_schema()')).scalar_one()
    try:
        with store.engine.begin() as conn:
            conn.exec_driver_sql(f'CREATE ROLE {role} NOLOGIN')
            conn.exec_driver_sql(f'GRANT USAGE ON SCHEMA {schema} TO {role}')
            conn.exec_driver_sql(f'GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO {role}')
            conn.exec_driver_sql(f'SET LOCAL ROLE {role}')
            with pytest.raises(PermissionError, match='Restricted'):
                store._restricted(conn)
    finally:
        with store.engine.begin() as conn:
            conn.exec_driver_sql(f'REVOKE ALL ON ALL TABLES IN SCHEMA {schema} FROM {role}')
            conn.exec_driver_sql(f'REVOKE ALL ON SCHEMA {schema} FROM {role}')
            conn.exec_driver_sql(f'DROP ROLE {role}')


def test_grant_cannot_outlive_one_hour_approval(operations):
    store, deployment, grant, now = operations
    with pytest.raises(ValueError):
        store.issue_grant('merchant', grant['organization_id'], deployment['id'],
            {'sku_versions': {'SKU-1': 1}, 'provider': 'featherless', 'model': 'reviewed-model',
             'expires_at': now[0] + 3601, 'max_daily_calls': 2})


@pytest.mark.parametrize('value', [None, 0, 1, 'false', 'true'])
def test_restricted_role_switch_requires_explicit_boolean(operations, value):
    store, _, _, _ = operations
    with pytest.raises(ValueError, match='boolean'):
        ReactiveOperations(store.directory, require_restricted_role=value)


def test_runtime_database_error_is_sanitized(operations, monkeypatch):
    store, deployment, _, _ = operations
    from sqlalchemy.exc import OperationalError
    def broken():
        raise OperationalError('secret SQL text', {'secret': 'private-credential'}, Exception('private-url'))
    monkeypatch.setattr(store.engine, 'connect', broken)
    with pytest.raises(RuntimeError) as error:
        store.get_deployment(deployment['id'])
    assert str(error.value) == 'Reactive operations storage unavailable'
    assert error.value.__suppress_context__ is True
