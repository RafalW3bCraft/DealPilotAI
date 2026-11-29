"""Actual disposable PostgreSQL; provider/account/authority values are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import importlib
import json
import os
from threading import Barrier, Event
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
        ledger = module.PostgresEscrowLedger(self.url, schema=self.schema, clock=clock)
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
            if index == 0: reserve(first, one, actor='buyer-one')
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
