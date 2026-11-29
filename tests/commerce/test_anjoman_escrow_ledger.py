"""Escrow reservation checks use no provider and never send payments."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from integrations.telegraph.errors import AuthorizationDenied, BudgetExceeded, PaymentRejected
from integrations.telegraph.escrow_ledger import EscrowLedger


@pytest.fixture
def ledger(tmp_path):
    return EscrowLedger(tmp_path / 'escrow.sqlite', clock=lambda: 1000)


def grant(ledger, budget=50000):
    return ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                            account_ref='account-1', expires=1100, budget=budget)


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
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    with pytest.raises(PaymentRejected):
        restarted.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    with pytest.raises(BudgetExceeded):
        reserve(restarted, grant_id, key='request-2')
    restarted.require_review(attempt['id'], actor='buyer', merchant='shop')
    assert restarted.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'review'
    with pytest.raises(PaymentRejected):
        restarted.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)


def test_revocation_and_expiry_checked_at_dispatch(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    ledger.revoke(grant_id, actor='buyer', merchant='shop')
    with pytest.raises(AuthorizationDenied):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    other = grant(ledger)
    other_attempt, _ = reserve(ledger, other, key='other', amount=20000)
    ledger.clock = lambda: 1100
    with pytest.raises(AuthorizationDenied):
        ledger.begin_dispatch(other_attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=20000)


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
    with pytest.raises(BudgetExceeded, match='account'):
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
    with pytest.raises(BudgetExceeded, match='account'):
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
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
        ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert reserve(ledger, grant_id, key='new')[1] is True


def test_dispatching_attempt_cannot_be_cancelled_or_release_hold(ledger):
    grant_id = grant(ledger)
    attempt, _ = reserve(ledger, grant_id)
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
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
            ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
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
    ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop', symbol='BTC', amount=30000)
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
            ledger.begin_dispatch(attempt['id'], **args)
    assert ledger.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'
    payload = ledger.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                                    symbol='BTC', amount=30000)
    assert payload['params'] == {'symbol': 'BTC'}
    assert payload['maxSpendUsd'] == 0.03


def test_account_aliases_share_global_cap(ledger):
    first = grant(ledger)
    reserve(ledger, first)
    second = ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                              account_ref='alias', expires=1100, budget=50000)
    with pytest.raises(BudgetExceeded):
        reserve(ledger, second, account_ref='alias', key='second')


def test_legacy_unbound_grant_cannot_dispatch_after_restart(ledger):
    first = grant(ledger)
    attempt, _ = reserve(ledger, first)
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    with pytest.raises(AuthorizationDenied):
        restarted.begin_dispatch(attempt['id'], actor='buyer', merchant='shop',
                                 symbol='BTC', amount=30000)
    assert restarted.status(attempt['id'], actor='buyer', merchant='shop')['state'] == 'reserved'
