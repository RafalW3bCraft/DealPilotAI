"""Provider JSON and transport contract checks; no external calls or payments."""
import base64
import json
from decimal import Decimal
from unittest.mock import Mock

import pytest
import requests

from integrations.telegraph.client import HttpResponse, RequestsTransport, TelegraphClient, parse_offerings
from integrations.telegraph.errors import InvalidQuote, InvalidResponse, ProviderTimeout, TelegraphError, UnsupportedIntent
from integrations.telegraph.purchasing import _challenge_document


def test_response_body_is_streamed_bounded_and_closed(monkeypatch):
    response = Mock(status_code=200, headers={})
    response.iter_content.return_value = iter([b'x' * 1048576, b'x'])
    network = Mock(return_value=response)
    monkeypatch.setattr(requests, 'request', network)
    with pytest.raises(InvalidResponse):
        RequestsTransport().request('GET', 'https://devnode.telegraphprotocol.com/engine/v1/intents', {}, None, 10)
    assert network.call_args.kwargs['stream'] is True
    response.close.assert_called_once()


def test_stream_failure_is_redacted_and_closed(monkeypatch):
    response = Mock(status_code=200, headers={})
    def chunks(**_):
        yield b'{'
        raise requests.ConnectionError('sensitive transport detail')
    response.iter_content.side_effect = chunks
    monkeypatch.setattr(requests, 'request', Mock(return_value=response))
    with pytest.raises(ProviderTimeout, match='Telegraph') as caught:
        RequestsTransport().request('GET', 'https://devnode.telegraphprotocol.com/api/miners', {}, None, 10)
    assert 'sensitive' not in str(caught.value)
    response.close.assert_called_once()


@pytest.mark.parametrize('raw', [b'{"amount":1,"amount":2}', b'{"amount":NaN}', b'{"amount":Infinity}',
    b'{"amount":1e999999999999999999999999}', b'\xff', b'x' * 1048577])
def test_ambiguous_nonfinite_or_unbounded_json_rejected(raw):
    with pytest.raises(InvalidResponse):
        HttpResponse(200, {}, raw).json()


def test_decimal_precision_preserved():
    body = HttpResponse(200, {}, b'{"price":0.12345678901234567890123456789}').json()
    assert body['price'] == Decimal('0.12345678901234567890123456789')


def test_valid_response_is_closed_and_allows_empty_keepalive_chunks(monkeypatch):
    response = Mock(status_code=200, headers={'Content-Type': 'application/json'})
    response.iter_content.return_value = iter([b'', b'{"ok":', b'true}'])
    monkeypatch.setattr(requests, 'request', Mock(return_value=response))
    result = RequestsTransport().request('GET', 'https://devnode.telegraphprotocol.com/api/miners', {}, None, 10)
    assert result.json() == {'ok': True}
    response.close.assert_called_once()


def test_trickled_stream_exceeding_elapsed_budget_is_closed(monkeypatch):
    from integrations.telegraph import client
    response = Mock(status_code=200, headers={})
    response.iter_content.return_value = iter([b'{', b'}'])
    monkeypatch.setattr(requests, 'request', Mock(return_value=response))
    monkeypatch.setattr(client.time, 'monotonic', Mock(side_effect=[100, 101, 111]))
    with pytest.raises(ProviderTimeout, match='streaming deadline'):
        RequestsTransport().request('GET', 'https://devnode.telegraphprotocol.com/api/miners', {}, None, 10)
    response.close.assert_called_once()


@pytest.mark.parametrize('timeout', [True, 0, -1, float('inf'), float('nan'), '10'])
def test_invalid_deadline_rejected_before_network(monkeypatch, timeout):
    network = Mock()
    monkeypatch.setattr(requests, 'request', network)
    with pytest.raises(TelegraphError):
        RequestsTransport().request('GET', 'https://devnode.telegraphprotocol.com/api/miners', {}, None, timeout)
    network.assert_not_called()


def test_invalid_url_port_fails_with_domain_error(monkeypatch):
    network = Mock()
    monkeypatch.setattr(requests, 'request', network)
    with pytest.raises(TelegraphError):
        RequestsTransport().request('GET', 'https://devnode.telegraphprotocol.com:invalid/api/miners', {}, None, 10)
    network.assert_not_called()


def test_fractional_expiry_remains_compatible_with_payment_snapshot(tmp_path):
    import time
    from tests.commerce.test_telegraph import (
        CHALLENGE, ScriptedTransport, _buy, _json_response, _miner, _paid_body, _purchaser,
    )
    from integrations.telegraph.receipts import ReceiptStore
    transport = ScriptedTransport([
        _json_response(200, [_miner()]),
        _json_response(402, dict(CHALLENGE, expiresAt=time.time() + 20.25)),
        _json_response(200, _paid_body()),
    ])
    assert _buy(_purchaser(transport, ReceiptStore(tmp_path / 'receipt.sqlite'), signer=lambda _: 'sig')).paid


def test_unknown_decimal_payment_extension_rejected_before_signing(tmp_path):
    from tests.commerce.test_telegraph import (
        CHALLENGE, ScriptedTransport, _buy, _json_response, _miner, _purchaser,
    )
    from integrations.telegraph.receipts import ReceiptStore
    requirement = dict(CHALLENGE['accepts'][0], extra={'fraction': 0.1})
    transport = ScriptedTransport([
        _json_response(200, [_miner()]),
        _json_response(402, dict(CHALLENGE, accepts=[requirement])),
    ])
    signed = []
    purchaser = _purchaser(transport, ReceiptStore(tmp_path / 'r.sqlite'),
                           signer=lambda _: signed.append(True) or 'sig')
    with pytest.raises(InvalidQuote, match='unsupported numeric extensions'):
        _buy(purchaser)
    assert signed == []
    assert len(transport.calls) == 2


def test_deep_json_rejected_as_invalid_response():
    with pytest.raises(InvalidResponse):
        HttpResponse(200, {}, b'[' * 2000 + b'0' + b']' * 2000).json()


@pytest.mark.parametrize('raw', [b'{"accepts":[],"accepts":[1]}', b'{"expiresAt":NaN}', b'{"expiresAt":Infinity}'])
def test_payment_challenge_header_uses_same_strict_json(raw):
    header = base64.b64encode(raw).decode()
    with pytest.raises(InvalidQuote):
        _challenge_document(HttpResponse(402, {'PAYMENT-REQUIRED': header}, b'{}'))


@pytest.mark.parametrize('price', [True, -1, 1.9, '1.9', 'not-an-amount', None])
def test_bad_discovery_price_never_coerced_to_free_or_truncated(price):
    assert parse_offerings([{'id': '1', 'supported_intents': ['CRYPTO_PRICE_USD'], 'min_price_usdc': price}]) == []


def schema_transport(canonical=True, count=1, state='active', schema_name='URL_SCAN_VERDICT'):
    bodies = [
        {'intents': [{'intent_name': 'URL_SCAN_VERDICT', 'canonical': canonical, 'miner_count': count}]},
        {'intent_name': schema_name, 'miner_count': count, 'lifecycle': {'state': state},
         'request': {'params': [{'name': 'url', 'type': 'string', 'required': True}]},
         'response': {'fields': [{'name': 'safe', 'type': 'bool'}]}},
    ]
    calls = Mock(side_effect=[HttpResponse(200, {}, json.dumps(x).encode()) for x in bodies])
    return Mock(request=calls)


def test_live_catalog_and_schema_must_agree():
    transport = schema_transport()
    client = TelegraphClient('https://devnode.telegraphprotocol.com', transport)
    schema = client.require_published_intent('URL_SCAN_VERDICT')
    assert schema['response']['fields'][0]['name'] == 'safe'
    assert [call.args[0] for call in transport.request.call_args_list] == ['GET', 'GET']
    assert transport.request.call_args.args[1].endswith('/engine/v1/intents/URL_SCAN_VERDICT')


@pytest.mark.parametrize('changes', [{'canonical': False}, {'count': 0}, {'count': True}, {'state': 'retired'}, {'schema_name': 'OTHER'}])
def test_http_200_does_not_establish_supported_intent(changes):
    transport = schema_transport(**changes)
    with pytest.raises((UnsupportedIntent, InvalidResponse)):
        TelegraphClient('https://devnode.telegraphprotocol.com', transport).require_published_intent('URL_SCAN_VERDICT')


@pytest.mark.parametrize('name', ['URL_SCAN_VERDICT/../../balance', 'URL_SCAN_VERDICT?extra=1', '', None])
def test_intent_path_injection_never_calls_network(name):
    transport = Mock()
    with pytest.raises(UnsupportedIntent):
        TelegraphClient('https://devnode.telegraphprotocol.com', transport).require_published_intent(name)
    transport.request.assert_not_called()


def test_ambiguous_catalog_and_unpublished_fields_rejected():
    for body in [
        {'intents': [{'intent_name': 'URL_SCAN_VERDICT', 'canonical': True, 'miner_count': 1}] * 2},
        {'intents': 'not an array'},
    ]:
        transport = Mock(request=Mock(return_value=HttpResponse(200, {}, json.dumps(body).encode())))
        with pytest.raises((UnsupportedIntent, InvalidResponse)):
            TelegraphClient('https://devnode.telegraphprotocol.com', transport).require_published_intent('URL_SCAN_VERDICT')
        assert transport.request.call_count == 1


@pytest.mark.parametrize('field', [[], [None], [{'name': '../url', 'type': 'string'}],
    [{'name': 'url', 'type': 'string', 'required': 1}], [{'name': 'url', 'type': None}],
    [{'name': 'url', 'type': 'string'}] * 2])
def test_malformed_schema_never_establishes_contract(field):
    transport = schema_transport()
    catalog, schema = transport.request.side_effect
    body = schema.json()
    body['request']['params'] = field
    transport.request.side_effect = [catalog, HttpResponse(200, {}, json.dumps(body).encode())]
    with pytest.raises(InvalidResponse):
        TelegraphClient('https://devnode.telegraphprotocol.com', transport).require_published_intent('URL_SCAN_VERDICT')
