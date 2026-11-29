"""No live requests; simulated provider replies and failures only."""
from unittest.mock import Mock
from pathlib import Path

import pytest
import requests

from integrations.telegraph.anjoman_transport import AnjomanTransport, TransportError
from integrations.telegraph.errors import AuthorizationDenied, PaymentRejected
from integrations.telegraph.escrow_ledger import EscrowLedger
from integrations.telegraph.credentials import credential_id

CREDENTIAL = credential_id('secret')

JOB = '2f9a0000-0000-4000-8000-000000000001'


@pytest.fixture
def attempt(tmp_path):
    ledger = EscrowLedger(tmp_path / 'ledger.sqlite', clock=lambda: 1000)
    grant = ledger.authorize(actor='buyer', merchant='shop', workflow='advisor',
                             account_ref='account-1', expires=1100, budget=50000, credential_id=CREDENTIAL)
    row, _ = ledger.reserve(grant, actor='buyer', merchant='shop', workflow='advisor',
                            account_ref='account-1', key='one', symbol='BTC', amount=30000)
    return ledger, row['id']


def response(status=202, body=None):
    result = Mock(status_code=status)
    result.iter_content.return_value = iter([body or ('{"jobId":"' + JOB + '"}').encode()])
    return result


def test_one_post_persists_job_without_claiming_settlement(attempt):
    ledger, ident = attempt
    request = Mock(return_value=response())
    transport = AnjomanTransport('secret', ledger, request=request)
    report = transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert report.job_id == JOB
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'review'
    assert ledger.status(ident, actor='buyer', merchant='shop')['job_id'] == JOB
    args, kwargs = request.call_args
    assert args == ('https://backend.telegraphprotocol.com/agent/chat',)
    assert kwargs['allow_redirects'] is False
    assert kwargs['json']['maxSpendUsd'] == 0.03
    assert 'secret' not in repr(report)
    with pytest.raises(PaymentRejected):
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert request.call_count == 1


@pytest.mark.parametrize('reply', [response(status=500), response(status=302),
                                   response(body=b'{}'), response(body=b'x' * 65537)])
def test_failure_holds_reservation_and_forbids_retry(attempt, reply):
    ledger, ident = attempt
    request = Mock(return_value=reply)
    transport = AnjomanTransport('secret', ledger, request=request)
    with pytest.raises(TransportError):
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'review'
    with pytest.raises(PaymentRejected):
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert request.call_count == 1
    reply.close.assert_called_once()


def test_timeout_may_have_been_charged_and_never_retries(attempt):
    ledger, ident = attempt
    request = Mock(side_effect=requests.Timeout('secret'))
    transport = AnjomanTransport('secret', ledger, request=request)
    with pytest.raises(TransportError) as error:
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert 'secret' not in str(error.value)
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'review'
    with pytest.raises(PaymentRejected):
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)


def test_no_default_network_transport(attempt):
    ledger, _ = attempt
    with pytest.raises(TransportError):
        AnjomanTransport('secret', ledger)


def test_wrong_actor_and_payload_never_call_provider(attempt):
    ledger, ident = attempt
    request = Mock(return_value=response())
    transport = AnjomanTransport('secret', ledger, request=request)
    for actor, symbol in [('other', 'BTC'), ('buyer', 'ETH')]:
        with pytest.raises(AuthorizationDenied):
            transport.dispatch(ident, actor=actor, merchant='shop', symbol=symbol, amount=30000)
    request.assert_not_called()
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'reserved'


def test_job_persistence_failure_cannot_retry(attempt, monkeypatch):
    ledger, ident = attempt
    request = Mock(return_value=response())
    monkeypatch.setattr(ledger, 'require_review', Mock(side_effect=RuntimeError('secret')))
    transport = AnjomanTransport('secret', ledger, request=request)
    with pytest.raises(TransportError) as error:
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert 'secret' not in str(error.value)
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'dispatching'
    with pytest.raises(PaymentRejected):
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert request.call_count == 1


def test_wrong_configured_key_never_dispatches(attempt):
    ledger, ident = attempt
    ledger = EscrowLedger(ledger.path, clock=lambda: 1001)
    request = Mock(return_value=response())
    transport = AnjomanTransport('different-secret', ledger, request=request)
    with pytest.raises(AuthorizationDenied):
        transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    request.assert_not_called()
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'reserved'


def test_normalized_credential_matches_exact_authorization_header(attempt):
    ledger, ident = attempt
    request = Mock(return_value=response())
    transport = AnjomanTransport('  secret  ', ledger, request=request)
    transport.dispatch(ident, actor='buyer', merchant='shop', symbol='BTC', amount=30000)
    assert request.call_args.kwargs['headers']['Authorization'] == 'Bearer secret'
    with ledger.connect() as db:
        assert db.execute('SELECT credential_id FROM anjoman_grants').fetchone()[0] == CREDENTIAL
    assert b'secret' not in Path(ledger.path).read_bytes()


@pytest.mark.parametrize('api_key', [None, '', ' ', 'bad\nkey', 'bad\rkey', 'bad\tkey', 'bad key', 'caf\u00e9'])
def test_invalid_configured_credentials_never_call_provider(attempt, api_key):
    ledger, ident = attempt
    request = Mock()
    with pytest.raises(TransportError):
        AnjomanTransport(api_key, ledger, request=request)
    request.assert_not_called()
    assert ledger.status(ident, actor='buyer', merchant='shop')['state'] == 'reserved'
