"""Shipping-intent safety contracts; all provider results are synthetic."""
import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

from integrations.telegraph import anjoman_chat
from integrations.telegraph.anjoman_transport import AnjomanTransport, TransportError
from integrations.telegraph.credentials import credential_id
from integrations.telegraph.errors import AuthorizationDenied, BudgetExceeded, PaymentRejected
from integrations.telegraph.escrow_ledger import EscrowLedger

INTENT = 'SHIP_RATE_ETA_GENERAL'
KEY = credential_id('synthetic-key')
JOB = '2f9a0000-0000-4000-8000-000000000001'
PARAMS = dict(origin='Berlin, DE', destination='Paris, FR', weight_kg='0.2')
BINDING = dict(actor='buyer', merchant='shop')


def prepare(**changes):
    return anjoman_chat.prepare_shipping_request(**(PARAMS | {'max_spend_usdc': '0.03'} | changes))


def grant(ledger, **changes):
    return ledger.authorize(**BINDING, workflow='shipping', account_ref='account',
                            expires=1100, budget=50000, credential_id=KEY, **changes)


def reserve(ledger, grant_id, **changes):
    args = BINDING | dict(workflow='shipping', account_ref='account', key='one', amount=30000) | PARAMS | changes
    return ledger.reserve_shipping(grant_id, **args)


def dispatch(ledger, attempt_id, **changes):
    return ledger.begin_shipping_dispatch(attempt_id, **(BINDING | PARAMS | dict(amount=30000, credential_id=KEY) | changes))


@pytest.fixture
def ledger(tmp_path):
    return EscrowLedger(tmp_path / 'escrow.sqlite', clock=lambda: 1000)


def test_exact_official_payload_and_explicit_escrow_rail():
    payload = prepare()
    assert payload['intent'] == INTENT
    assert payload['params'] == {'origin': 'Berlin, DE', 'destination': 'Paris, FR', 'weight_kg': 0.2}
    assert payload['maxSpendUsd'] == 0.03
    assert payload['paymentMethod'] == 'escrow'
    assert payload['stream'] is False
    assert set(payload) == {'message', 'stream', 'intent', 'params', 'maxSpendUsd', 'paymentMethod'}
    assert 1 <= len(payload['message']) <= 2000
    assert json.loads(json.dumps(payload)) == payload


@pytest.mark.parametrize('field,value', [
    ('origin', ''), ('origin', ' '), ('origin', 'x' * 121), ('origin', 'Berlin\nDE'),
    ('origin', 'Berlin\u200b'), ('origin', None), ('destination', False),
    ('destination', ' Paris'), ('destination', 'Paris\x00'),
    ('weight_kg', '0'), ('weight_kg', '-1'), ('weight_kg', 'NaN'),
    ('weight_kg', 'Infinity'), ('weight_kg', '100000.000001'), ('weight_kg', '0.0000001'),
    ('weight_kg', '1e-2'), ('weight_kg', True), ('weight_kg', 0.2),
    ('weight_kg', ' 0.2 '), ('weight_kg', '01'), ('weight_kg', '.'),
    ('max_spend_usdc', '0.050001'), ('max_spend_usdc', '0'), ('max_spend_usdc', True),
])
def test_invalid_input_rejected_before_reserving_or_network(field, value):
    with pytest.raises(anjoman_chat.InvalidChatRequest):
        prepare(**{field: value})


@pytest.mark.parametrize('weight', ['0.000001', '0.200000', '100000'])
def test_supported_weight_boundaries(weight):
    assert prepare(weight_kg=weight)['params']['weight_kg'] > 0


def test_old_price_grant_never_authorizes_shipping(ledger):
    ident = grant(ledger)
    with pytest.raises(AuthorizationDenied):
        reserve(ledger, ident)
    with ledger.connect() as db:
        assert db.execute('SELECT held FROM anjoman_grants').fetchone()[0] == 0


def test_shipping_grant_never_authorizes_price_request(ledger):
    ident = grant(ledger, intent=INTENT)
    with pytest.raises(AuthorizationDenied):
        ledger.reserve(ident, **BINDING, workflow='shipping', account_ref='account', key='one', symbol='BTC', amount=30000)


@pytest.mark.parametrize('intent', ['AGENT_TASK_GENERAL', 'ship_rate_eta_general', '', None, ['SHIP_RATE_ETA_GENERAL']])
def test_only_two_reviewed_grant_scopes(ledger, intent):
    with pytest.raises(ValueError):
        grant(ledger, intent=intent)


def test_payload_survives_restart_and_dispatch_is_exact(ledger):
    ident = grant(ledger, intent=INTENT)
    attempt, created = reserve(ledger, ident)
    assert created
    assert json.loads(attempt['request_json']) == prepare()
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    assert reserve(restarted, ident) == (attempt, False)
    for change in [{'destination': 'Madrid, ES'}, {'weight_kg': '0.3'}, {'origin': 'Rome, IT'}, {'amount': 20000}]:
        with pytest.raises(PaymentRejected):
            reserve(restarted, ident, **change)
        with pytest.raises(AuthorizationDenied):
            dispatch(restarted, attempt['id'], **change)
    assert dispatch(restarted, attempt['id']) == prepare()
    with pytest.raises(PaymentRejected):
        dispatch(restarted, attempt['id'])


def test_mixed_scopes_share_global_budget(ledger):
    price = grant(ledger)
    shipping = grant(ledger, intent=INTENT)
    ledger.reserve(price, **BINDING, workflow='shipping', account_ref='account', key='price', symbol='BTC', amount=30000)
    with pytest.raises(BudgetExceeded):
        reserve(ledger, shipping)


def test_concurrent_shipping_grants_share_hold_ceiling(ledger):
    grants = [grant(ledger, intent=INTENT), grant(ledger, intent=INTENT)]
    def attempt(pair):
        i, ident = pair
        try:
            return reserve(EscrowLedger(ledger.path, clock=lambda: 1000), ident, key=str(i))[1]
        except BudgetExceeded:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, enumerate(grants))) == [False, True]


def test_wrong_actor_key_or_revocation_cannot_cross_dispatch(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    for changes in [{'actor': 'other'}, {'merchant': 'other'}, {'credential_id': credential_id('wrong')}]:
        with pytest.raises(AuthorizationDenied):
            dispatch(ledger, row['id'], **changes)
    ledger.revoke(ident, **BINDING)
    with pytest.raises(AuthorizationDenied):
        dispatch(ledger, row['id'])
    assert ledger.status(row['id'], **BINDING)['state'] == 'reserved'


def test_cancel_or_expired_shipping_never_dispatches(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    ledger.cancel_reserved(row['id'], **BINDING)
    with pytest.raises(PaymentRejected):
        dispatch(ledger, row['id'])
    other, _ = reserve(ledger, ident, key='second')
    ledger.clock = lambda: 1100
    with pytest.raises(AuthorizationDenied):
        dispatch(ledger, other['id'])


def test_shipping_and_price_dispatch_cannot_cross_intents(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    with pytest.raises(AuthorizationDenied):
        ledger.begin_dispatch(row['id'], **BINDING, symbol='BTC', amount=30000, credential_id=KEY)
    price = grant(ledger)
    ledger.cancel_reserved(row['id'], **BINDING)
    other, _ = ledger.reserve(price, **BINDING, workflow='shipping', account_ref='account', key='price', symbol='BTC', amount=30000)
    with pytest.raises(AuthorizationDenied):
        dispatch(ledger, other['id'])


def test_new_shipping_requires_intact_persisted_payload(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    with ledger.connect(True) as db:
        db.execute('UPDATE anjoman_attempts SET request_json=NULL WHERE id=?', (row['id'],))
    with pytest.raises(AuthorizationDenied):
        dispatch(ledger, row['id'])


def test_one_synthetic_post_retains_hold_job_and_restart_replay_guard(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    response = Mock(status_code=202)
    response.iter_content.return_value = iter([json.dumps({'jobId': JOB}).encode()])
    post = Mock(return_value=response)
    transport = AnjomanTransport('synthetic-key', ledger, request=post)
    result = transport.dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
    assert result.job_id == JOB
    assert post.call_args.kwargs['json'] == prepare()
    assert post.call_args.kwargs['allow_redirects'] is False
    response.close.assert_called_once()
    restarted = EscrowLedger(ledger.path, clock=lambda: 1001)
    status = restarted.status(row['id'], **BINDING)
    assert status['state'] == 'review' and status['job_id'] == JOB
    with pytest.raises(PaymentRejected):
        AnjomanTransport('synthetic-key', restarted, request=post).dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
    assert post.call_count == 1
    with restarted.connect() as db:
        assert db.execute('SELECT held FROM anjoman_grants WHERE id=?', (ident,)).fetchone()[0] == 30000


def test_ambiguous_shipping_never_refunds_or_retries(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    post = Mock(side_effect=TimeoutError('sensitive'))
    transport = AnjomanTransport('synthetic-key', ledger, request=post)
    with pytest.raises(TransportError, match='do not retry'):
        transport.dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
    with pytest.raises(PaymentRejected):
        ledger.cancel_reserved(row['id'], **BINDING)
    with pytest.raises(PaymentRejected):
        transport.dispatch_shipping(row['id'], **BINDING, **PARAMS, amount=30000)
    post.assert_called_once()


@pytest.mark.parametrize('location', ['https://example.org', 'www.example.org', '//example.org'])
def test_locations_are_not_fetch_targets(location):
    with pytest.raises(anjoman_chat.InvalidChatRequest):
        prepare(destination=location)


def test_persisted_payload_mismatch_stops_dispatch(ledger):
    ident = grant(ledger, intent=INTENT)
    row, _ = reserve(ledger, ident)
    with ledger.connect(True) as db:
        db.execute('UPDATE anjoman_attempts SET request_json=? WHERE id=?', ('{}', row['id']))
    with pytest.raises(AuthorizationDenied):
        dispatch(ledger, row['id'])


def test_additive_upgrade_preserves_legacy_crypto_request(tmp_path):
    from contextlib import closing
    import sqlite3
    path = tmp_path / 'legacy.sqlite'
    old = EscrowLedger(path, clock=lambda: 1000)
    ident = grant(old)
    row, _ = old.reserve(ident, **BINDING, workflow='shipping', account_ref='account', key='price', symbol='BTC', amount=30000)
    # Reconstruct the last release's actual schema, without the two new columns.
    with closing(sqlite3.connect(path)) as db:
        db.execute('ALTER TABLE anjoman_attempts DROP COLUMN request_json')
        db.execute('DROP TRIGGER IF EXISTS anjoman_grant_intent_immutable')
        db.execute('ALTER TABLE anjoman_grants DROP COLUMN intent')
        db.commit()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: EscrowLedger(path, clock=lambda: 1001), range(2)))
    upgraded = EscrowLedger(path, clock=lambda: 1001)
    with upgraded.connect() as db:
        assert db.execute('SELECT intent FROM anjoman_grants').fetchone()[0] == 'CRYPTO_PRICE_USD'
    assert upgraded.status(row['id'], **BINDING)['request_json'] is None
    assert upgraded.begin_dispatch(row['id'], **BINDING, symbol='BTC', amount=30000, credential_id=KEY)['intent'] == 'CRYPTO_PRICE_USD'


@pytest.mark.parametrize('location', ['WWW.EXAMPLE.ORG', 'mailto:person@example.invalid',
                                     'javascript:run()', 'Paris\u2028FR', 'Paris\u2029FR',
                                     'example.org/path', 'Berlin\\DE', 'name@example.org'])
def test_place_names_exclude_url_and_separator_characters(location):
    with pytest.raises(anjoman_chat.InvalidChatRequest):
        prepare(destination=location)


@pytest.mark.parametrize('location', ['Île-de-France, FR', "St. John's, CA", 'Baden-Baden (DE)', '東京, JP'])
def test_international_place_names_are_supported(location):
    assert prepare(destination=location)['params']['destination'] == location
