"""Real isolated Postgres, synthetic identity and receipt verifier, zero provider traffic."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib

import pytest
from sqlalchemy import text

from commerce.terminal3_consent import QuoteConsents, migrate_consents
from commerce.terminal3_dispatch import BudgetChecks, VerifiedAccess, VerifiedReceipt, migrate_dispatch
from tests.commerce.test_merchant_catalog import product
from tests.integration.test_terminal3_procurement_postgres import AGENT
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


class SyntheticVerifier:
    active = True
    binding = 'a' * 64
    cost = 2

    def __init__(self):
        self.calls = []
        self.lookups = []

    def authorize(self, *, actor, organization_id, agent_did, commitment):
        if not self.active:
            return None
        return VerifiedAccess(actor, organization_id, agent_did, commitment, self.binding, self.expiry)

    def receipt(self, request):
        evidence = hashlib.sha256(request.request_id.encode()).hexdigest()
        return VerifiedReceipt(request, evidence, self.cost, True)

    async def check(self, request):
        self.calls.append(request)
        return self.receipt(request)

    async def lookup(self, request):
        self.lookups.append(request)
        return self.receipt(request)


def consent(gate, key):
    service = gate.reservations
    quote = service.quote('buyer', 'pg-store', key.upper(), 1, key)
    identifier = service.reserve('buyer', quote['id'])['id']
    terms = gate.preview('buyer', identifier)
    gate.confirm('buyer', identifier, commitment=terms['quote']['commitment'], consent=True, expected_agent=AGENT)
    return identifier


@pytest.fixture
def ready(postgres_inventory):
    directory, catalog, service = postgres_inventory
    migrate_consents(directory.engine)
    migrate_dispatch(directory.engine)
    for sku in ('SECOND', 'THIRD'):
        catalog.create('merchant', product(sku=sku))
    gate = QuoteConsents(service, agent_did=AGENT)
    quote = consent(gate, 'sku-1')
    adapter = SyntheticVerifier()
    adapter.expiry = int(service.clock()) + 120
    return BudgetChecks(gate, adapter, credit_limit=5, per_check=3), adapter, quote


def test_duplicate_dispatch_and_restart_return_one_decision(ready):
    checks, adapter, quote = ready
    with ThreadPoolExecutor(max_workers=3) as workers:
        results = list(workers.map(lambda _: asyncio.run(checks.dispatch('buyer', quote)), range(3)))
    assert len(adapter.calls) == 1 and not adapter.lookups
    assert {result['state'] for result in results} <= {'completed', 'uncertain'}
    assert len({result['request_id'] for result in results}) == 1
    gate = checks.consents
    gate.reservations.engine.dispose()
    migrate_dispatch(gate.reservations.engine)
    restored = BudgetChecks(gate, adapter, credit_limit=5, per_check=3)
    decision = asyncio.run(restored.dispatch('buyer', quote))
    assert set(decision) == {'state', 'request_id', 'allowed'}
    assert decision['state'] == 'completed' and decision['allowed'] is True
    assert asyncio.run(restored.reconcile('buyer', quote)) == decision
    assert len(adapter.calls) == 1 and not adapter.lookups
    assert gate.reservations.get('buyer', quote)['payment_status'] == 'UNPAID'
    with gate.reservations.engine.connect() as conn:
        assert conn.scalar(text('SELECT count(*) FROM terminal3_dispatch')) == 1
        assert conn.scalar(text("SELECT count(*) FROM platform_audit_events WHERE operation LIKE 't3_check_%'")) == 2


def test_reservations_and_credit_cap_across_quotes(ready):
    checks, adapter, quote = ready
    second = consent(checks.consents, 'second')
    third = consent(checks.consents, 'third')
    adapter.cost = 3
    with ThreadPoolExecutor(max_workers=2) as workers:
        outcomes = [workers.submit(asyncio.run, checks.dispatch('buyer', key)) for key in (quote, second)]
    assert sum(isinstance(job.exception(), PermissionError) for job in outcomes) == 1
    with pytest.raises(PermissionError):
        asyncio.run(checks.dispatch('buyer', third))
    assert len(adapter.calls) == 1


def test_timeout_holds_credits_until_correlated_lookup_and_no_blind_retry(ready):
    checks, adapter, quote = ready
    second = consent(checks.consents, 'second')

    async def stalled(request):
        adapter.calls.append(request)
        await asyncio.sleep(1)

    checks.timeout_seconds = 0.01
    original = adapter.check
    adapter.check = stalled
    pending = asyncio.run(checks.dispatch('buyer', quote))
    assert pending['state'] == 'uncertain' and pending['allowed'] is None
    checks.consents.reservations.engine.dispose()
    assert asyncio.run(checks.dispatch('buyer', quote)) == pending
    with pytest.raises(PermissionError):
        asyncio.run(checks.dispatch('buyer', second))
    assert len(adapter.calls) == 1
    assert asyncio.run(checks.reconcile('buyer', quote))['allowed'] is True
    assert adapter.lookups == adapter.calls
    adapter.check = original
    assert asyncio.run(checks.dispatch('buyer', second))['state'] == 'completed'


@pytest.mark.parametrize('invalid', ['cost', 'boolean', 'request', 'proof', 'unverified', 'error'])
def test_malformed_or_unverified_results_hold_the_entire_reservation(ready, invalid):
    checks, adapter, quote = ready
    original = adapter.receipt

    def malformed(request):
        receipt = original(request)
        if invalid == 'error':
            raise RuntimeError('sensitive provider detail')
        return {'cost': replace(receipt, credits=4), 'boolean': replace(receipt, allowed=1),
                'request': replace(receipt, request=replace(request, request_id='a' * 32)),
                'proof': replace(receipt, evidence_digest='invalid'), 'unverified': {'allowed': True}}[invalid]

    adapter.receipt = malformed
    pending = asyncio.run(checks.dispatch('buyer', quote))
    assert pending['state'] == 'uncertain' and pending['allowed'] is None
    assert asyncio.run(checks.reconcile('buyer', quote)) == pending
    adapter.receipt = lambda request: replace(original(request), allowed=False)
    assert asyncio.run(checks.reconcile('buyer', quote))['allowed'] is False
    assert len(adapter.calls) == 1


@pytest.mark.parametrize('change', ['withdraw', 'expired', 'cancel', 'binding', 'permission'])
def test_delayed_decision_withheld_after_access_or_quote_changes(ready, change):
    checks, adapter, quote = ready
    gate = checks.consents

    async def late(request):
        if change == 'withdraw':
            gate.revoke('buyer', quote)
        elif change == 'expired':
            gate.reservations.clock = lambda: adapter.expiry
        elif change == 'cancel':
            gate.reservations.cancel('buyer', quote)
        elif change == 'binding':
            adapter.binding = 'b' * 64
        else:
            adapter.active = False
        return adapter.receipt(request)

    adapter.check = late
    result = asyncio.run(checks.dispatch('buyer', quote))
    assert result['state'] == 'withheld' and result['allowed'] is None
    with gate.reservations.engine.connect() as conn:
        assert conn.scalar(text('SELECT charged FROM terminal3_dispatch')) == 2
        assert conn.scalar(text('SELECT allowed FROM terminal3_dispatch')) is None


def test_cross_buyer_and_invalid_access_denied(ready):
    checks, adapter, quote = ready
    for call in (checks.dispatch, checks.reconcile):
        with pytest.raises(PermissionError):
            asyncio.run(call('merchant', quote))
    with pytest.raises(PermissionError):
        asyncio.run(checks.reconcile('buyer', quote))
    adapter.active = False
    with pytest.raises(PermissionError):
        asyncio.run(checks.dispatch('buyer', quote))
    adapter.active = True
    adapter.expiry = int(checks.consents.reservations.clock())
    with pytest.raises(PermissionError):
        asyncio.run(checks.dispatch('buyer', quote))
    assert not adapter.calls and not adapter.lookups


def test_reused_evidence_and_subsequent_revocation(ready):
    checks, adapter, quote = ready
    first = asyncio.run(checks.dispatch('buyer', quote))
    assert first['allowed'] is True
    second = consent(checks.consents, 'second')
    proof = adapter.receipt(adapter.calls[0]).evidence_digest
    original = adapter.receipt
    adapter.receipt = lambda request: replace(original(request), evidence_digest=proof)
    assert asyncio.run(checks.dispatch('buyer', second))['state'] == 'uncertain'
    checks.consents.revoke('buyer', quote)
    with pytest.raises(ValueError):
        asyncio.run(checks.dispatch('buyer', quote))
    assert asyncio.run(checks.reconcile('buyer', quote))['allowed'] is None


def test_migration_rejects_drift_and_policy_must_be_bounded(ready):
    checks, adapter, _ = ready
    for total, amount in [(True, 1), (2, 0), (2, 3), (2, 1.2)]:
        with pytest.raises(ValueError):
            BudgetChecks(checks.consents, adapter, credit_limit=total, per_check=amount)
    engine = checks.consents.reservations.engine
    with engine.begin() as conn:
        conn.execute(text("UPDATE platform_migration_checksums SET checksum='invalid' WHERE version=19"))
    with pytest.raises(RuntimeError, match='mismatch'):
        migrate_dispatch(engine)


def test_lost_worker_and_recovery_race_never_redispatch(ready):
    checks, adapter, quote = ready

    async def interrupted(request):
        adapter.calls.append(request)
        raise asyncio.CancelledError

    adapter.check = interrupted
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(checks.dispatch('buyer', quote))
    checks.consents.reservations.engine.dispose()
    assert asyncio.run(checks.dispatch('buyer', quote))['state'] == 'uncertain'
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: asyncio.run(checks.reconcile('buyer', quote)), range(3)))
    assert len(adapter.calls) == 1 and all(item == results[0] for item in results)
    assert results[0]['allowed'] is True
    with checks.consents.reservations.engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM platform_audit_events WHERE operation='t3_check_recorded'")) == 1


def test_authority_must_match_current_session_and_merchant(ready):
    checks, adapter, quote = ready
    valid = adapter.authorize
    for override in (dict(actor='other'), dict(organization_id='other'), dict(agent_did='other'),
                     dict(commitment='b' * 64), dict(binding_digest='unknown')):
        adapter.authorize = lambda **context: replace(valid(**context), **override)
        with pytest.raises(PermissionError):
            asyncio.run(checks.dispatch('buyer', quote))

    def unavailable(**context):
        raise RuntimeError('private detail')

    adapter.authorize = unavailable
    with pytest.raises(PermissionError, match='Access verification unavailable'):
        asyncio.run(checks.dispatch('buyer', quote))
    assert not adapter.calls


def test_expiry_after_claim_before_send_releases_only_the_unsent_reservation(ready, monkeypatch):
    checks, adapter, quote = ready
    service = checks.reservations
    claim = checks._claim
    expiry = adapter.expiry

    def expire_after_commit(*args):
        result = claim(*args)
        service.clock = lambda: expiry
        return result

    monkeypatch.setattr(checks, '_claim', expire_after_commit)
    result = asyncio.run(checks.dispatch('buyer', quote))
    assert result['state'] == 'unsubmitted' and result['allowed'] is None
    service.engine.dispose()
    migrate_dispatch(service.engine)
    assert asyncio.run(checks.reconcile('buyer', quote)) == result
    assert not adapter.calls and not adapter.lookups
    with service.engine.connect() as conn:
        assert conn.execute(text('SELECT charged, evidence_digest, allowed, expired_unsent FROM terminal3_dispatch')).one() == (
            0, None, None, True)
        assert conn.scalar(text("SELECT count(*) FROM platform_audit_events WHERE operation='t3_check_unsent'")) == 1
    monkeypatch.setattr(checks, '_claim', claim)
    adapter.expiry += 120
    assert asyncio.run(checks.dispatch('buyer', quote)) == result
    second = consent(checks.consents, 'second')
    assert asyncio.run(checks.dispatch('buyer', second))['state'] == 'completed'
    assert len(adapter.calls) == 1


def test_expiry_after_attempt_never_releases_uncertain_credits(ready):
    checks, adapter, quote = ready

    async def lost_response(request):
        adapter.calls.append(request)
        checks.reservations.clock = lambda: request.expires_at
        raise TimeoutError

    adapter.check = lost_response
    assert asyncio.run(checks.dispatch('buyer', quote))['state'] == 'uncertain'
    adapter.expiry += 120
    second = consent(checks.consents, 'second')
    with pytest.raises(PermissionError):
        asyncio.run(checks.dispatch('buyer', second))
    with checks.reservations.engine.connect() as conn:
        assert conn.execute(text('SELECT charged, expired_unsent FROM terminal3_dispatch')).one() == (None, False)
    assert len(adapter.calls) == 1


def test_legacy_unresolved_claim_and_receipt_survive_the_unsent_migration(postgres_inventory):
    from pathlib import Path
    from sqlalchemy.exc import IntegrityError
    from commerce.terminal3_consent import _migrate

    directory, catalog, service = postgres_inventory
    engine = directory.engine
    migrate_consents(engine)
    migration = Path(__file__).resolve().parents[2] / 'migrations/019_terminal3_dispatch.sql'
    _migrate(engine, migration, 19, 'terminal3_dispatch')
    catalog.create('merchant', product(sku='SECOND'))
    gate = QuoteConsents(service, agent_did=AGENT)
    quote = consent(gate, 'sku-1')
    completed = consent(gate, 'second')
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO terminal3_dispatch
                (quote_id, request_id, agent_did, commitment, binding_digest, claimed_at, expires_at, reserved,
                 charged, recorded_at, evidence_digest, allowed)
            SELECT quote_id, :request, agent_did, commitment, :binding, consented_at, expires_at, 3,
                   2, consented_at, :digest, FALSE
            FROM terminal3_quote_consents WHERE quote_id=:quote
        """), dict(request='c' * 32, binding='b' * 64, digest='e' * 64, quote=completed))
        conn.execute(text("""
            INSERT INTO terminal3_dispatch
                (quote_id, request_id, agent_did, commitment, binding_digest, claimed_at, expires_at, reserved)
            SELECT quote_id, :request, agent_did, commitment, :binding, consented_at, expires_at, 3
            FROM terminal3_quote_consents WHERE quote_id=:quote
        """), dict(request='a' * 32, binding='b' * 64, quote=quote))
    migrate_dispatch(engine)
    migrate_dispatch(engine)
    with engine.connect() as conn:
        assert conn.execute(text("""
            SELECT charged, expired_unsent, reserved, evidence_digest, allowed
            FROM terminal3_dispatch ORDER BY request_id
        """)).all() == [(None, False, 3, None, None), (2, False, 3, 'e' * 64, False)]
    for invalid in ('expired_unsent=TRUE', 'charged=0, recorded_at=expires_at',
                    'expired_unsent=TRUE, charged=0, recorded_at=claimed_at'):
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.execute(text('UPDATE terminal3_dispatch SET ' + invalid + ' WHERE charged IS NULL'))
