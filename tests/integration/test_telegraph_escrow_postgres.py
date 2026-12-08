"""Actual disposable PostgreSQL; provider/account/authority values are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import importlib
import json
import os
from threading import Barrier, Event
import time
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

from integrations.telegraph.anjoman_transport import AnjomanTransport, TransportError
from integrations.telegraph.credentials import credential_id
from integrations.telegraph.errors import AuthorizationDenied, BudgetExceeded, PaymentRejected

BINDING = dict(actor='buyer', merchant='shop')
PARAMS = dict(origin='Berlin, DE', destination='Paris, FR', weight_kg='0.2')
KEY = credential_id('synthetic-key')
JOB = '2f9a0000-0000-4000-8000-000000000001'


def backend():
    return importlib.import_module('integrations.telegraph.postgres_escrow')


@dataclass
class Context:
    url: object = field(repr=False)
    schema: str
    admin: object = field(repr=False)
    ledgers: list = field(default_factory=list, repr=False)

    def store(self, migrate=True, clock=lambda: 1000):
        module = backend()
        if migrate:
            module.migrate_escrow(self.url, schema=self.schema)
        ledger = module.PostgresEscrowLedger(self.url, schema=self.schema, clock=clock,
                                            allow_privileged_role=True)
        self.ledgers.append(ledger)
        return ledger

    def sql(self, sql, params=None):
        # Only trusted static test SQL; schema is generated locally, never user data.
        with self.admin.begin() as db:
            result = db.execute(text(sql.replace('@schema', self.schema)), params or {})
            return result.all() if result.returns_rows else []


@pytest.fixture
def context():
    raw = os.environ.get('TEST_POSTGRES_URL', '')
    if not raw:
        pytest.skip('TEST_POSTGRES_URL required for actual disposable PostgreSQL')
    url = make_url(raw)
    if url.get_backend_name() != 'postgresql' or url.database != 'dealpilot_test' or url.host != '127.0.0.1':
        pytest.fail('Only loopback expendable dealpilot_test PostgreSQL is permitted')
    schema = 'telegraph_escrow_test_' + uuid4().hex
    admin = create_engine(url, hide_parameters=True, connect_args={'connect_timeout': 5})
    with admin.begin() as db:
        db.exec_driver_sql(f'CREATE SCHEMA {schema}')
    case = Context(url, schema, admin)
    try:
        yield case
    finally:
        for ledger in case.ledgers:
            ledger.close()
        with admin.begin() as db:
            db.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
        admin.dispose()


def grant(ledger, **changes):
    return ledger.authorize(**(BINDING | dict(workflow='shipping', account_ref='account',
        expires=1100, budget=50000, credential_id=KEY, intent='SHIP_RATE_ETA_GENERAL') | changes))


def reserve(ledger, ident, **changes):
    return ledger.reserve_shipping(ident, **(BINDING | PARAMS | dict(workflow='shipping',
        account_ref='account', key='one', amount=30000) | changes))


def dispatch(ledger, ident, **changes):
    return ledger.begin_shipping_dispatch(ident, **(BINDING | PARAMS | dict(amount=30000, credential_id=KEY) | changes))


def test_constructor_does_not_create_missing_schema(context):
    with pytest.raises(backend().EscrowStoreUnavailable):
        context.store(migrate=False)
    assert context.sql("SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname=:s", {'s': context.schema}) == []


def test_atomic_migration_is_repeatable_and_preserves_data(context):
    ledger = context.store()
    ident = grant(ledger)
    row, _ = reserve(ledger, ident)
    backend().migrate_escrow(context.url, schema=context.schema)
    reopened = context.store(migrate=False)
    assert reopened.status(row['id'], **BINDING) == row
    assert json.loads(row['request_json'])['params']['weight_kg'] == 0.2


def test_unknown_partial_schema_is_never_adopted(context):
    context.sql('CREATE TABLE @schema.telegraph_escrow_grants (unmanaged TEXT)')
    with pytest.raises(backend().EscrowStoreUnavailable):
        backend().migrate_escrow(context.url, schema=context.schema)
    assert context.sql('SELECT column_name FROM information_schema.columns WHERE table_schema=:s AND table_name=:t',
                       {'s': context.schema, 't': 'telegraph_escrow_grants'}) == [('unmanaged',)]


def test_concurrent_migrations_do_not_duplicate_or_reset(context):
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: backend().migrate_escrow(context.url, schema=context.schema), range(2)))
    assert len(context.sql('SELECT version FROM @schema.telegraph_escrow_migration')) == 1
    ledger = context.store(migrate=False)
    row, _ = reserve(ledger, grant(ledger))
    assert row['state'] == 'reserved'


def test_restart_retains_unknown_dispatch_and_never_releases(context):
    ledger = context.store()
    ident = grant(ledger)
    row, _ = reserve(ledger, ident)
    dispatch(ledger, row['id'])
    reopened = context.store(migrate=False)
    assert reopened.status(row['id'], **BINDING)['state'] == 'dispatching'
    for operation in (lambda: dispatch(reopened, row['id']), lambda: reopened.cancel_reserved(row['id'], **BINDING)):
        with pytest.raises(PaymentRejected): operation()
    with pytest.raises(BudgetExceeded): reserve(reopened, ident, key='two')


def test_job_and_exact_payload_survive_new_client(context):
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    dispatch(ledger, row['id'])
    ledger.require_review(row['id'], **BINDING, job_id=JOB)
    reopened = context.store(migrate=False)
    status = reopened.status(row['id'], **BINDING)
    assert status['state'] == 'review' and status['job_id'] == JOB
    assert status['request_json'] == row['request_json']
    with pytest.raises(PaymentRejected): dispatch(reopened, row['id'])


@pytest.mark.parametrize('change', [{'actor': 'other'}, {'merchant': 'other'}, {'account_ref': 'other'},
                                     {'workflow': 'other'}])
def test_reservation_is_bound_to_principal_and_workflow(context, change):
    ledger = context.store()
    with pytest.raises(AuthorizationDenied): reserve(ledger, grant(ledger), **change)


@pytest.mark.parametrize('change', [{'destination': 'Rome, IT'}, {'weight_kg': '0.3'},
                                     {'amount': 20000}, {'credential_id': credential_id('other')}])
def test_dispatch_tampering_fails_without_state_change(context, change):
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    with pytest.raises(AuthorizationDenied): dispatch(ledger, row['id'], **change)
    assert ledger.status(row['id'], **BINDING)['state'] == 'reserved'


def test_price_scope_does_not_authorize_shipping_or_reverse(context):
    ledger = context.store()
    with pytest.raises(AuthorizationDenied): reserve(ledger, grant(ledger, intent='CRYPTO_PRICE_USD'))
    shipping = grant(ledger)
    with pytest.raises(AuthorizationDenied):
        ledger.reserve(shipping, **BINDING, workflow='shipping', account_ref='account', key='one', symbol='BTC', amount=30000)


def test_legacy_price_payload_uses_same_policy_and_canonical_digest(context):
    ledger = context.store()
    ident = grant(ledger, intent='CRYPTO_PRICE_USD')
    row, _ = ledger.reserve(ident, **BINDING, workflow='shipping', account_ref='account', key='price', symbol='BTC', amount=30000)
    assert ledger.begin_dispatch(row['id'], **BINDING, symbol='BTC', amount=30000, credential_id=KEY)['intent'] == 'CRYPTO_PRICE_USD'


def test_parallel_accounts_and_intents_share_one_cap(context):
    first = context.store()
    second = context.store(migrate=False)
    one = grant(first, actor='buyer-one', account_ref='alias-one')
    two = grant(second, actor='buyer-two', account_ref='alias-two', intent='CRYPTO_PRICE_USD')
    barrier = Barrier(2)
    def work(index):
        barrier.wait()
        try:
            if index == 0: reserve(first, one, actor='buyer-one', account_ref='alias-one')
            else: second.reserve(two, actor='buyer-two', merchant='shop', workflow='shipping', account_ref='alias-two', key='two', symbol='BTC', amount=30000)
            return True
        except BudgetExceeded: return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(work, range(2))) == [False, True]
    assert context.sql('SELECT SUM(held) FROM @schema.telegraph_escrow_grants') == [(30000,)]


def test_parallel_identical_idempotency_returns_single_winner(context):
    ledgers = [context.store(), context.store(migrate=False)]
    ident = grant(ledgers[0])
    barrier = Barrier(2)
    def work(ledger):
        barrier.wait()
        return reserve(ledger, ident)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(work, ledgers))
    assert sorted(created for _, created in results) == [False, True]
    assert results[0][0] == results[1][0]
    assert context.sql('SELECT SUM(held) FROM @schema.telegraph_escrow_grants') == [(30000,)]


def test_cancel_and_dispatch_serialize_without_unheld_execution(context):
    ledgers = [context.store(), context.store(migrate=False)]
    row, _ = reserve(ledgers[0], grant(ledgers[0]))
    barrier = Barrier(2)
    def work(index):
        barrier.wait()
        try:
            if index == 0: dispatch(ledgers[0], row['id'])
            else: ledgers[1].cancel_reserved(row['id'], **BINDING)
            return True
        except PaymentRejected: return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(work, range(2))) == [False, True]
    status = ledgers[0].status(row['id'], **BINDING)['state']
    held = context.sql('SELECT SUM(held) FROM @schema.telegraph_escrow_grants')[0][0]
    assert (status, held) in [('dispatching', 30000), ('cancelled', 0)]


def test_expiry_is_rechecked_after_lock_wait(context):
    clock = [1000]
    ledger = context.store(clock=lambda: clock[0])
    row, _ = reserve(ledger, grant(ledger))
    started = Event()
    def work():
        started.set()
        with pytest.raises(AuthorizationDenied): dispatch(ledger, row['id'])
    # The canonical DB-wide lock is intentionally held by a separate connection.
    with context.admin.begin() as db:
        db.execute(text('SELECT pg_catalog.pg_advisory_xact_lock(:key)'), {'key': backend().LOCK_ID})
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(work)
            assert started.wait(2)
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                if context.sql("SELECT 1 FROM pg_catalog.pg_stat_activity WHERE datname=current_database() AND wait_event='advisory'"):
                    break
                time.sleep(0.02)
            else:
                pytest.fail('Dispatch did not reach the shared advisory lock')
            clock[0] = 1100
            db.commit()
            future.result(timeout=10)
    assert ledger.status(row['id'], **BINDING)['state'] == 'reserved'


def test_commit_happens_before_provider_io_and_timeout_keeps_hold(context):
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    observed = []
    def post(*args, **kwargs):
        other = context.store(migrate=False)
        observed.append(other.status(row['id'], **BINDING)['state'])
        raise TimeoutError('sensitive')
    with pytest.raises(TransportError):
        AnjomanTransport('synthetic-key', ledger, request=post).dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
    assert observed == ['dispatching']
    assert ledger.status(row['id'], **BINDING)['state'] == 'review'
    with pytest.raises(PaymentRejected): ledger.cancel_reserved(row['id'], **BINDING)


@pytest.mark.parametrize('mutation', [
    'ALTER TABLE @schema.telegraph_escrow_attempts DROP CONSTRAINT telegraph_escrow_attempt_amount',
    'ALTER TABLE @schema.telegraph_escrow_grants ADD COLUMN unexpected TEXT',
    'ALTER TABLE @schema.telegraph_escrow_cancellations DISABLE TRIGGER telegraph_escrow_cancellations_immutable',
    'ALTER TABLE @schema.telegraph_escrow_grants ENABLE ROW LEVEL SECURITY',
    "CREATE FUNCTION @schema.telegraph_escrow_unmanaged() RETURNS int LANGUAGE sql AS 'SELECT 1'",
])
def test_schema_drift_fails_before_mutation(context, mutation):
    ledger = context.store()
    context.sql(mutation)
    with pytest.raises(backend().EscrowStoreUnavailable): grant(ledger)
    with pytest.raises(backend().EscrowStoreUnavailable): backend().migrate_escrow(context.url, schema=context.schema)
    assert context.sql('SELECT COUNT(*) FROM @schema.telegraph_escrow_grants') == [(0,)]


@pytest.mark.parametrize('sql', [
    "UPDATE @schema.telegraph_escrow_grants SET intent='CRYPTO_PRICE_USD'",
    "UPDATE @schema.telegraph_escrow_attempts SET amount=1",
    'DELETE FROM @schema.telegraph_escrow_grants',
    'TRUNCATE @schema.telegraph_escrow_attempts CASCADE',
    'UPDATE @schema.telegraph_escrow_migration SET checksum=checksum',
])
def test_database_backstops_reject_mutable_authority_or_history(context, sql):
    ledger = context.store()
    reserve(ledger, grant(ledger))
    with pytest.raises(DBAPIError): context.sql(sql)


def test_idempotency_conflict_and_job_reuse_do_not_reset_holds(context):
    ledger = context.store()
    ident = grant(ledger)
    row, _ = reserve(ledger, ident, amount=20000)
    with pytest.raises(PaymentRejected): reserve(ledger, ident, amount=10000)
    other, _ = reserve(ledger, ident, key='two', amount=20000)
    for item in (row, other): dispatch(ledger, item['id'], amount=20000)
    ledger.require_review(row['id'], **BINDING, job_id=JOB)
    with pytest.raises(backend().EscrowStoreUnavailable): ledger.require_review(other['id'], **BINDING, job_id=JOB)
    assert ledger.status(other['id'], **BINDING)['state'] == 'dispatching'
    assert context.sql('SELECT SUM(held) FROM @schema.telegraph_escrow_grants') == [(40000,)]


def test_revocation_remains_effective_after_restart(context):
    ledger = context.store()
    ident = grant(ledger)
    row, _ = reserve(ledger, ident)
    ledger.revoke(ident, **BINDING)
    reopened = context.store(migrate=False)
    with pytest.raises(AuthorizationDenied): dispatch(reopened, row['id'])
    assert reopened.cancel_reserved(row['id'], **BINDING)
    assert reopened.cancel_reserved(row['id'], **BINDING) is False


def test_read_context_cannot_mutate_even_a_reviewed_statement(context):
    ledger = context.store()
    ident = grant(ledger)
    with ledger.connect() as db:
        with pytest.raises(ValueError):
            db.execute('UPDATE anjoman_grants SET held=held+? WHERE id=?', (10000, ident))
    assert context.sql('SELECT held FROM @schema.telegraph_escrow_grants') == [(0,)]


def test_default_pool_isolation_cannot_weaken_lock_snapshot(context):
    ledger = context.store()
    with ledger.engine.connect().execution_options(isolation_level='REPEATABLE READ') as db:
        assert db.get_isolation_level() == 'REPEATABLE READ'
    with ledger.connect(True) as policy:
        assert policy.connection.get_isolation_level() == 'READ COMMITTED'
        assert policy.connection.exec_driver_sql('SHOW search_path').scalar_one() == 'pg_catalog'


def test_explicit_migration_failure_rolls_back_all_new_objects(context, monkeypatch, tmp_path):
    module = backend()
    broken = tmp_path / 'broken.sql'
    broken.write_text(module._MIGRATION.read_text() + '\nSELECT no_such_migration_function();')
    monkeypatch.setattr(module, '_MIGRATION', broken)
    with pytest.raises(module.EscrowStoreUnavailable): module.migrate_escrow(context.url, schema=context.schema)
    assert context.sql("SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname=:s", {'s': context.schema}) == []


def test_lock_timeout_never_reaches_provider(context):
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    request = Mock()
    with context.admin.begin() as db:
        db.execute(text('SELECT pg_catalog.pg_advisory_xact_lock(:key)'), {'key': backend().LOCK_ID})
        with pytest.raises(backend().EscrowStoreUnavailable):
            AnjomanTransport('synthetic-key', ledger, request=request).dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
    request.assert_not_called()
    assert ledger.status(row['id'], **BINDING)['state'] == 'reserved'


def test_lost_commit_acknowledgement_never_posts_or_releases_hold(context):
    from sqlalchemy import event
    from sqlalchemy.exc import OperationalError
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    def lost_ack(db):
        db.connection.commit()  # Actual server commit, then lose its acknowledgement.
        raise OperationalError('sensitive connection details', {}, Exception('sensitive'))
    event.listen(ledger.engine, 'commit', lost_ack)
    request = Mock()
    try:
        with pytest.raises(backend().EscrowStoreUnavailable) as exc:
            AnjomanTransport('synthetic-key', ledger, request=request).dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
        assert 'sensitive' not in str(exc.value)
    finally:
        event.remove(ledger.engine, 'commit', lost_ack)
    request.assert_not_called()
    reopened = context.store(migrate=False)
    assert reopened.status(row['id'], **BINDING)['state'] == 'dispatching'
    with pytest.raises(PaymentRejected): reopened.cancel_reserved(row['id'], **BINDING)
    assert context.sql('SELECT held FROM @schema.telegraph_escrow_grants') == [(30000,)]


def test_runtime_refuses_migration_owner_by_default(context):
    context.store()
    with pytest.raises(backend().EscrowStoreUnavailable):
        backend().PostgresEscrowLedger(context.url, schema=context.schema)


def test_restricted_runtime_can_execute_policy_but_cannot_change_guards(context):
    from sqlalchemy import event
    from psycopg import sql
    import secrets
    context.store()
    role = 'escrow_runtime_' + uuid4().hex
    password = secrets.token_urlsafe(32)
    with context.admin.begin() as db:
        with db.connection.cursor() as cursor:
            cursor.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS')
                           .format(sql.Identifier(role), sql.Literal(password)))
    runtime = None
    try:
        context.sql(f'GRANT USAGE ON SCHEMA @schema TO {role}')
        for table in ('grants', 'attempts', 'cancellations'):
            context.sql(f'GRANT SELECT,INSERT ON @schema.telegraph_escrow_{table} TO {role}')
        context.sql(f'GRANT SELECT ON @schema.telegraph_escrow_migration TO {role}')
        context.sql(f'GRANT UPDATE (held,revoked) ON @schema.telegraph_escrow_grants TO {role}')
        context.sql(f'GRANT UPDATE (state,updated_at,job_id) ON @schema.telegraph_escrow_attempts TO {role}')
        # A privileged session must not disguise its authentication with SET ROLE.
        disguised = context.store(migrate=False)
        disguised.engine.dispose()
        def switch_role(connection, _):
            with connection.cursor() as cursor: cursor.execute(f'SET ROLE {role}')
            connection.commit()
        event.listen(disguised.engine, 'connect', switch_role)
        disguised._restricted = True
        with pytest.raises(backend().EscrowStoreUnavailable): grant(disguised)
        disguised.close()
        runtime = backend().PostgresEscrowLedger(context.url.set(username=role, password=password),
                                                 schema=context.schema, clock=lambda: 1000)
        context.ledgers.append(runtime)
        row, _ = reserve(runtime, grant(runtime))
        dispatch(runtime, row['id'])
        runtime.require_review(row['id'], **BINDING, job_id=JOB)
        assert runtime.status(row['id'], **BINDING)['state'] == 'review'
        for sql in ('ALTER TABLE @schema.telegraph_escrow_grants DISABLE TRIGGER ALL',
                    'UPDATE @schema.telegraph_escrow_migration SET checksum=checksum',
                    'TRUNCATE @schema.telegraph_escrow_attempts CASCADE'):
            with pytest.raises(DBAPIError):
                with runtime.engine.begin() as db: db.exec_driver_sql(sql.replace('@schema', context.schema))
        escalation = 'escrow_escalation_' + uuid4().hex
        context.sql(f'CREATE ROLE {escalation} NOLOGIN CREATEROLE')
        try:
            context.sql(f'GRANT {escalation} TO {role} WITH INHERIT FALSE')
            with pytest.raises(backend().EscrowStoreUnavailable): grant(runtime)
        finally:
            context.sql(f'REVOKE {escalation} FROM {role}')
            context.sql(f'DROP ROLE {escalation}')
        # Permission drift is a separate runtime acceptance guard, beyond the
        # restore-friendly structure hash: granting full UPDATE must fail closed.
        context.sql(f'GRANT UPDATE ON @schema.telegraph_escrow_grants TO {role}')
        with pytest.raises(backend().EscrowStoreUnavailable): grant(runtime)
    finally:
        if runtime: runtime.close()
        context.sql(f'DROP OWNED BY {role}')
        context.sql(f'DROP ROLE {role}')


def test_snapshot_restore_retains_unresolved_hold_and_rejects_retry(context, tmp_path):
    import re
    import shutil
    import subprocess
    container = os.environ.get('TELEGRAPH_TEST_PG_CONTAINER', '')
    if container and (not re.fullmatch('[a-f0-9]{12,64}', container) or not shutil.which('docker')):
        pytest.fail('A valid disposable PostgreSQL container/client is required')
    if not container and (not shutil.which('pg_dump') or not shutil.which('psql')):
        pytest.skip('PostgreSQL client tools required for isolated snapshot restore')
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    dispatch(ledger, row['id'])
    ledger.require_review(row['id'], **BINDING, job_id=JOB)
    ledger.close()
    url = context.url
    child_env = dict(os.environ, PGHOST=url.host, PGPORT=str(url.port or 5432), PGDATABASE=url.database,
                     PGUSER=url.username, PGPASSWORD=url.password or '', PGCONNECT_TIMEOUT='5')
    snapshot = tmp_path / 'escrow.sql'
    prefix = []
    if container:
        # CI uses the service's matching-version tools, never the host's older
        # pg_dump. Credentials are forwarded by name, not embedded in argv.
        child_env.update(PGHOST='127.0.0.1', PGPORT='5432')
        prefix = ['docker', 'exec', '-i']
        for name in ('PGHOST', 'PGPORT', 'PGDATABASE', 'PGUSER', 'PGPASSWORD', 'PGCONNECT_TIMEOUT'):
            prefix += ['--env', name]
        prefix += [container]
    result = subprocess.run(prefix + ['pg_dump', '--schema=' + context.schema, '--no-owner', '--no-acl'],
                            env=child_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    assert result.returncode == 0, 'Fixture-only pg_dump failed; credentials omitted'
    snapshot.write_bytes(result.stdout)
    snapshot.chmod(0o600)
    # Only this locally generated fixture schema is dropped, never public/data.
    context.sql('DROP SCHEMA @schema CASCADE')
    result = subprocess.run(prefix + ['psql', '-X', '--set=ON_ERROR_STOP=1'], env=child_env,
                            input=snapshot.read_bytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    assert result.returncode == 0, 'Fixture-only restore failed; credentials omitted'
    reopened = context.store(migrate=False)
    status = reopened.status(row['id'], **BINDING)
    assert status['state'] == 'review' and status['job_id'] == JOB
    assert status['request_json'] == row['request_json']
    with pytest.raises(PaymentRejected): dispatch(reopened, row['id'])
    with pytest.raises(PaymentRejected): reopened.cancel_reserved(row['id'], **BINDING)
    assert context.sql('SELECT held FROM @schema.telegraph_escrow_grants') == [(30000,)]


def test_read_only_owned_job_recovery_survives_restart_revocation_expiry(context):
    from integrations.telegraph.anjoman_jobs import AnjomanJobClient
    ledger = context.store()
    ident = grant(ledger)
    row, _ = reserve(ledger, ident)
    dispatch(ledger, row['id'])
    ledger.require_review(row['id'], **BINDING, job_id=JOB)
    ledger.revoke(ident, **BINDING)
    reopened = context.store(migrate=False, clock=lambda: 1200)
    before = reopened.status(row['id'], **BINDING)
    reply = Mock(status_code=200)
    reply.iter_content.return_value = iter([json.dumps(dict(
        jobId=JOB, status='complete', costUsd='0.06',
        answer='Provider advice; not a settlement receipt.', sources=[])).encode()])
    request = Mock(return_value=reply)
    report = AnjomanJobClient('synthetic-key', request=request).get_job_for_attempt(
        reopened, row['id'], **BINDING)
    assert report.job_id == JOB and report.answer.startswith('Provider advice')
    assert reopened.status(row['id'], **BINDING) == before
    assert context.sql('SELECT held FROM @schema.telegraph_escrow_grants') == [(30000,)]
    with pytest.raises(PaymentRejected): reopened.cancel_reserved(row['id'], **BINDING)


@pytest.mark.parametrize('binding,key', [({'actor':'other','merchant':'shop'},KEY),
    ({'actor':'buyer','merchant':'other'},KEY), (BINDING,credential_id('rotated')),
    (BINDING,None)])
def test_recovery_job_lookup_checks_principal_and_original_credential(context, binding, key):
    ledger = context.store()
    row, _ = reserve(ledger, grant(ledger))
    dispatch(ledger, row['id'])
    ledger.require_review(row['id'], **BINDING, job_id=JOB)
    with pytest.raises(AuthorizationDenied):
        ledger.lookup_job(row['id'], **binding, credential_id=key)
