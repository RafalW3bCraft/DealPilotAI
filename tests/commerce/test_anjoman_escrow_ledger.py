"""Escrow reservation checks use no provider and never send payments."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3
from threading import Barrier

import pytest

from integrations.telegraph.errors import AuthorizationDenied, BudgetExceeded, PaymentRejected
from integrations.telegraph.escrow_ledger import EscrowLedger
from integrations.telegraph.credentials import credential_id

CREDENTIAL = credential_id('secret')


@pytest.fixture
def ledger(tmp_path):
    return EscrowLedger(tmp_path / 'escrow.sqlite', clock=lambda: 1000)


def grant(ledger, budget=50000):
    return ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                            account_ref='account-1', expires=1100, budget=budget, credential_id=CREDENTIAL)


def reserve(ledger, grant_id, **changes):
    args = dict(actor='buyer', merchant='shop', workflow='advisor', account_ref='account-1',
                key='request-1', symbol='BTC', amount=30000)
    args.update(changes)
    return ledger.reserve(grant_id, **args)


def test_replay_is_bound_and_survives_restart(ledger):
    grant_id = grant(ledger)
    attempt, created = reserve(ledger, grant_id)
    assert created
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    assert reserve(restarted, grant_id) == (attempt, False)
    with pytest.raises(PaymentRejected):
        reserve(restarted, grant_id, symbol='ETH')
    with pytest.raises(PaymentRejected):
        reserve(restarted, grant_id, amount=10000)
    with pytest.raises(AuthorizationDenied):
        restarted.status(attempt['id'], actor='other', merchant='shop')


def test_ambiguous_dispatch_stays_held_and_cannot_be_retried(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    with pytest.raises(PaymentRejected):
        restarted.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    with pytest.raises(BudgetExceeded):
        reserve(restarted, grant_id, key='request-2')
    restarted.require_review(attempt['id'], actor='buyer', merchant='shop')
    assert restarted.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'review'
    with pytest.raises(PaymentRejected):
        restarted.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)


def test_revocation_and_expiry_checked_at_dispatch(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    ledger.revoke(grant_id, actor='buyer', merchant='shop')
    with pytest.raises(AuthorizationDenied):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    other = grant(ledger)
    other_attempt, _ = reserve(ledger, other, key='other', amount=20000)
    ledger.clock = lambda: 1100
    with pytest.raises(AuthorizationDenied):
        ledger.begin_dispatch(other_attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=20000, credential_id=CREDENTIAL)


def test_account_and_workflow_are_bound(ledger):
    grant_id = grant(ledger)
    for changes in ({'account_ref': 'other'}, {'workflow': 'other'}, {'actor': 'other'}):
        with pytest.raises(AuthorizationDenied):
            reserve(ledger, grant_id, **changes)


def test_parallel_reservations_cannot_exceed_grant(ledger):
    grant_id = grant(ledger)
    def attempt(key):
        try:
            return reserve(ledger, grant_id, key=key)[1]
        except BudgetExceeded:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, ('one', 'two'))) == [False, True]


def test_multiple_grants_cannot_bypass_shared_account_cap(ledger):
    first, second = grant(ledger), grant(ledger)
    reserve(ledger, first, key='one')
    with pytest.raises(BudgetExceeded, match='Global'):
        reserve(ledger, second, key='two')
    # A replay does not reserve a second time.
    assert reserve(ledger, first, key='one')[1] is False


def test_parallel_grants_share_one_account_cap(ledger):
    grants = [grant(ledger), grant(ledger)]
    workers = [EscrowLedger(ledger.path, clock=lambda: 1000) for _ in grants]

    def attempt(pair):
        index, grant_id = pair
        try:
            return reserve(workers[index], grant_id, key=f'request-{index}')[1]
        except BudgetExceeded:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, enumerate(grants))) == [False, True]


def test_existing_over_cap_holds_prevent_dispatch(ledger):
    first, second = grant(ledger), grant(ledger)
    attempt, _ = reserve(ledger, first, key='one')
    reserve(ledger, second, key='two', amount=20000)
    # Represent legacy holds created before the shared cap was introduced.
    with ledger.connect(True) as db:
        db.execute('UPDATE anjoman_grants SET held=30000 WHERE id=?', (second,))
    with pytest.raises(BudgetExceeded, match='Global'):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'


def test_cancel_undispatched_releases_hold_and_preserves_idempotency(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    assert ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop') is True
    assert ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop') is False
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'cancelled'
    with pytest.raises(PaymentRejected):
        reserve(ledger, grant_id)
    with pytest.raises(PaymentRejected):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    assert reserve(ledger, grant_id, key='new')[1] is True


def test_dispatching_attempt_cannot_be_cancelled_or_release_hold(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    with pytest.raises(PaymentRejected):
        ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop')
    with pytest.raises(BudgetExceeded):
        reserve(ledger, grant_id, key='new')


def test_cancel_and_dispatch_race_has_one_winner(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    def cancel():
        try:
            ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop')
            return 'cancelled'
        except PaymentRejected:
            return 'lost'
    def dispatch():
        try:
            ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
            return 'dispatching'
        except PaymentRejected:
            return 'lost'
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.submit(cancel), pool.submit(dispatch)
        outcomes = {a.result(), b.result()}
    assert outcomes in ({'cancelled', 'lost'}, {'dispatching', 'lost'})
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] in outcomes
    with ledger.connect() as db:
        held = db.execute('SELECT held FROM anjoman_grants WHERE id=?', (grant_id,)).fetchone()['held']
    assert held == (0 if 'cancelled' in outcomes else 30000)


def test_cancel_requires_owner_and_survives_restart(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    for actor, merchant in [('other', 'shop'), ('buyer', 'other')]:
        with pytest.raises(AuthorizationDenied):
            ledger.cancel_reserved(attempt['id'], actor=actor, merchant=merchant)
    ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop')
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    assert restarted.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'cancelled'
    with pytest.raises(PaymentRejected):
        reserve(restarted, grant_id)


def test_cancel_after_review_does_not_release_hold(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    ledger.require_review(attempt['id'], actor='buyer', merchant='shop')
    with pytest.raises(PaymentRejected):
        ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop')
    with pytest.raises(BudgetExceeded):
        reserve(ledger, grant_id, key='new')


def test_failed_cancellation_insert_rolls_back_hold_release(ledger):
    import sqlite3
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    with ledger.connect(True) as db:
        db.execute("CREATE TRIGGER reject_cancel BEFORE INSERT ON anjoman_cancellations "
                   "BEGIN SELECT RAISE(ABORT, 'injected failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        ledger.cancel_reserved(attempt['id'], actor='buyer', merchant='shop')
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'
    with pytest.raises(BudgetExceeded):
        reserve(ledger, grant_id, key='new')


@pytest.mark.parametrize('budget', [0, -1, True, 50001, 0.05])
def test_rejects_invalid_grant_budget(ledger, budget):
    with pytest.raises(BudgetExceeded):
        grant(ledger, budget)


def test_rejects_memory_and_uri_databases():
    for path in (':memory:', 'file::memory:?cache=shared'):
        with pytest.raises(ValueError):
            EscrowLedger(path)


def test_dispatch_is_bound_to_reserved_payload(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    for changes in ({'symbol': 'ETH'}, {'amount': 50000}):
        args = dict(actor='buyer', merchant='shop', symbol='BTC', amount=30000)
        args.update(changes)
        with pytest.raises(AuthorizationDenied):
            ledger.begin_dispatch(attempt['id'], **args, credential_id=CREDENTIAL)
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'
    payload = ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                                    symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    assert payload['params'] == {'symbol': 'BTC'}
    assert payload['maxSpendUsd'] == 0.03


@pytest.mark.parametrize('second_credential', [CREDENTIAL, credential_id('rotated-secret')])
def test_account_aliases_share_global_cap(ledger, second_credential):
    first = grant(ledger)
    reserve(ledger, first)
    second = ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                              account_ref='alias', expires=1100, budget=50000,
                              credential_id=second_credential)
    with pytest.raises(BudgetExceeded):
        reserve(ledger, second, account_ref='alias', key='second')


def test_legacy_unbound_grant_cannot_dispatch_after_restart(ledger):
    first = grant(ledger)
    attempt, _ = reserve(ledger, first)
    with ledger.connect(True) as db:
        db.execute('ALTER TABLE anjoman_grants DROP COLUMN credential_id')
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    with pytest.raises(AuthorizationDenied):
        restarted.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                                 symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    assert restarted.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'
    # The unbound legacy grant remains readable, revocable and cancellable.
    restarted.revoke(first, actor='buyer', merchant='shop')
    assert restarted.cancel_reserved(attempt['id'], actor='buyer', merchant='shop')


@pytest.mark.parametrize('invalid', [None, '', 'secret', 'a' * 63, 'g' * 64, 'A' * 64, True])
def test_new_grants_require_canonical_credential_digest(ledger, invalid):
    with pytest.raises(ValueError):
        ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                         account_ref='account-1', expires=1100, budget=50000,
                         credential_id=invalid)
    with ledger.connect() as db:
        assert db.execute('SELECT COUNT(*) FROM anjoman_grants').fetchone()[0] == 0


def test_new_grant_cannot_omit_credential_digest(ledger):
    with pytest.raises(TypeError):
        ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                         account_ref='account-1', expires=1100, budget=50000)


@pytest.mark.parametrize('invalid', [None, '', 'secret', 'g' * 64, credential_id('other')])
def test_dispatch_requires_bound_digest_without_changing_reservation(ledger, invalid):
    attempt, _ = reserve(ledger, grant(ledger))
    with pytest.raises(AuthorizationDenied):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                              symbol='BTC', amount=30000, credential_id=invalid)
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'


def test_aliases_and_rotated_keys_race_for_same_global_cap(ledger):
    grants = [ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                               account_ref=f'alias-{i}', expires=1100, budget=50000,
                               credential_id=credential_id(f'key-{i}')) for i in range(2)]
    barrier = Barrier(2)

    def attempt(i):
        restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
        barrier.wait(timeout=10)
        try:
            reserve(restarted, grants[i], key=f'key-{i}', account_ref=f'alias-{i}')
            return True
        except BudgetExceeded:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, range(2))) == [False, True]


def test_revoked_expired_unresolved_grants_still_count_globally(ledger):
    first = grant(ledger)
    attempt, _ = reserve(ledger, first)
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                          symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    ledger.require_review(attempt['id'], actor='buyer', merchant='shop')
    ledger.revoke(first, actor='buyer', merchant='shop')
    ledger.clock = lambda: 1101
    second = ledger.authorize(actor='other', merchant='other', workflow='advisor',
                              account_ref='alias', expires=1200, budget=50000,
                              credential_id=credential_id('new-key'))
    with pytest.raises(BudgetExceeded):
        reserve(ledger, second, actor='other', merchant='other', account_ref='alias', key='new')


def test_legacy_over_cap_alias_blocks_dispatch(ledger):
    first = grant(ledger)
    attempt, _ = reserve(ledger, first)
    second = ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                              account_ref='alias', expires=1100, budget=50000,
                              credential_id=credential_id('rotated'))
    reserve(ledger, second, key='other', account_ref='alias', amount=20000)
    with ledger.connect(True) as db:
        db.execute('UPDATE anjoman_grants SET held=30000 WHERE id=?', (second,))
    with pytest.raises(BudgetExceeded):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                              symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'


def old_schema(ledger):
    """Restore the pre-job/pre-credential schema around real persisted data."""
    with ledger.connect(True) as db:
        db.execute('DROP INDEX anjoman_job_id')
        db.execute('ALTER TABLE anjoman_attempts DROP COLUMN job_id')
        db.execute('ALTER TABLE anjoman_grants DROP COLUMN credential_id')
        db.execute('DROP TABLE anjoman_cancellations')


def test_concurrent_old_schema_upgrade_preserves_unbound_grants(ledger):
    first = grant(ledger)
    attempt, _ = reserve(ledger, first)
    old_schema(ledger)
    barrier = Barrier(4)

    def upgrade(_):
        barrier.wait(timeout=10)
        return EscrowLedger(ledger.path, clock=lambda: 1001)

    with ThreadPoolExecutor(max_workers=4) as pool:
        upgraded = list(pool.map(upgrade, range(4)))
    with upgraded[0].connect() as db:
        row = db.execute('SELECT * FROM anjoman_grants WHERE id=?', (first,)).fetchone()
        assert row['credential_id'] is None
        assert row['held'] == 30000
        assert 'job_id' in {col[1] for col in db.execute('PRAGMA table_info(anjoman_attempts)')}
    with pytest.raises(AuthorizationDenied):
        upgraded[1].begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                                  symbol='BTC', amount=30000, credential_id=CREDENTIAL)
    assert upgraded[2].cancel_reserved(attempt['id'], actor='buyer', merchant='shop')


def test_migration_failure_rolls_back_all_schema_changes(ledger, monkeypatch):
    old_schema(ledger)
    real_connect = sqlite3.connect

    class FailingMigration(sqlite3.Connection):
        def execute(self, sql, *args, **kwargs):
            if sql.startswith('CREATE UNIQUE INDEX'):
                raise sqlite3.OperationalError('injected migration failure')
            return super().execute(sql, *args, **kwargs)

    def connect(*args, **kwargs):
        return real_connect(*args, factory=FailingMigration, **kwargs)

    monkeypatch.setattr('integrations.telegraph.escrow_ledger.sqlite3.connect', connect)
    with pytest.raises(sqlite3.OperationalError, match='injected'):
        EscrowLedger(ledger.path)
    with closing(real_connect(ledger.path)) as db:
        assert 'credential_id' not in {col[1] for col in db.execute('PRAGMA table_info(anjoman_grants)')}
        assert 'job_id' not in {col[1] for col in db.execute('PRAGMA table_info(anjoman_attempts)')}
        assert db.execute("SELECT name FROM sqlite_master WHERE name='anjoman_cancellations'").fetchone() is None
