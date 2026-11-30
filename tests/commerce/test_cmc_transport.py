"""Bound actual HTTP parsing using stream doubles, not provider evidence."""
from io import BytesIO
from urllib.error import HTTPError

import pytest

from integrations.coinmarketcap.client import UrllibTransport
from integrations.coinmarketcap.errors import QuoteUnavailable


LIMIT = 65536


def transport(monkeypatch, raw, status=200, http_error=False):
    class Response(BytesIO):
        def __init__(self):
            super().__init__(raw)
            self.status = status
            self.read_sizes = []

        def read(self, size=-1):
            self.read_sizes.append(size)
            return super().read(size)

    stream = Response()

    class Opener:
        def open(self, request, timeout):
            if http_error:
                raise HTTPError(request.full_url, status, 'provider error', {}, stream)
            return stream

    monkeypatch.setattr('integrations.coinmarketcap.client.build_opener', lambda *args: Opener())
    return UrllibTransport(), stream


@pytest.mark.parametrize('http_error,status', [(False, 200), (True, 503)])
def test_oversized_body_rejected_after_one_bounded_read(monkeypatch, http_error, status):
    client, stream = transport(monkeypatch, b' ' * (LIMIT * 3), status, http_error)
    with pytest.raises(QuoteUnavailable):
        client.send('https://pro-api.coinmarketcap.com/test', {})
    assert stream.read_sizes == [LIMIT + 1]
    assert stream.closed


def test_exact_body_limit_parses_and_preserves_decimal(monkeypatch):
    body = b'{"price":1.1234567890123456789}'
    client, stream = transport(monkeypatch, body + b' ' * (LIMIT - len(body)))
    from decimal import Decimal
    assert client.send('https://pro-api.coinmarketcap.com/test', {}) == (200, {'price': Decimal('1.1234567890123456789')})
    assert stream.read_sizes == [LIMIT + 1] and stream.closed


@pytest.mark.parametrize('body', [b'\xff', b'{broken', b'{"a":1,"a":2}', b'[' * 30000 + b']' * 30000])
def test_malformed_or_overdeep_body_is_a_safe_provider_failure(monkeypatch, body):
    client, stream = transport(monkeypatch, body)
    with pytest.raises(QuoteUnavailable) as error:
        client.send('https://pro-api.coinmarketcap.com/test', {})
    assert str(error.value) == 'CoinMarketCap did not return a quote'
    assert stream.closed


@pytest.mark.parametrize('depth,allowed', [(32, True), (33, False)])
def test_explicit_depth_boundary_independent_of_python_parser_recursion(monkeypatch, depth, allowed):
    client, stream = transport(monkeypatch, b'[' * depth + b']' * depth)
    if allowed:
        status, _ = client.send('https://pro-api.coinmarketcap.com/test', {})
        assert status == 200
    else:
        with pytest.raises(QuoteUnavailable):
            client.send('https://pro-api.coinmarketcap.com/test', {})
    assert stream.closed


def test_rate_limit_with_excessive_nesting_still_throttles(monkeypatch):
    client, stream = transport(monkeypatch, b'[' * 33 + b']' * 33, 429, True)
    assert client.send('https://pro-api.coinmarketcap.com/test', {}) == (429, {})
    assert stream.closed


@pytest.mark.parametrize('body', [b'not JSON', b' ' * (LIMIT * 2)])
def test_unusable_rate_limit_body_still_throttles(monkeypatch, body):
    client, stream = transport(monkeypatch, body, 429, True)
    assert client.send('https://pro-api.coinmarketcap.com/test', {}) == (429, {})
    assert stream.read_sizes == [LIMIT + 1] and stream.closed


def test_read_failure_is_safe_and_closes_response(monkeypatch):
    client, stream = transport(monkeypatch, b'{}')
    def broken_read(size=-1):
        raise OSError('untrusted transport detail')
    stream.read = broken_read
    with pytest.raises(QuoteUnavailable) as error:
        client.send('https://pro-api.coinmarketcap.com/test', {})
    assert str(error.value) == 'CoinMarketCap did not return a quote'
    assert stream.closed


def test_rate_limit_with_interrupted_body_still_throttles(monkeypatch):
    client, stream = transport(monkeypatch, b'{}', 429, True)
    def broken_read(size=-1):
        raise OSError('provider stream interrupted')
    stream.read = broken_read
    assert client.send('https://pro-api.coinmarketcap.com/test', {}) == (429, {})
    assert stream.closed


@pytest.mark.parametrize('status', [200, 429])
def test_unrepresentable_decimal_exponent_is_a_safe_provider_failure(monkeypatch, status):
    client, stream = transport(monkeypatch, b'{"price":1e999999999999999999999999999999}', status, status == 429)
    if status == 429:
        assert client.send('https://pro-api.coinmarketcap.com/test', {}) == (429, {})
    else:
        with pytest.raises(QuoteUnavailable):
            client.send('https://pro-api.coinmarketcap.com/test', {})
    assert stream.closed


@pytest.mark.parametrize('price', ['1e100000', '1e-100000', '1' * 65, '0.' + '1' * 65])
def test_short_provider_numbers_cannot_expand_into_unbounded_price_output(monkeypatch, price):
    from integrations.coinmarketcap.client import CmcClient
    raw = ('{"status":{"error_code":0},"data":[{"symbol":"BTC",'
           '"quote":[{"symbol":"USD","price":' + price + '}]}]}').encode()
    adapter, _ = transport(monkeypatch, raw)
    with pytest.raises(QuoteUnavailable):
        CmcClient('test-only', adapter).latest_usd_quote('BTC')


@pytest.mark.parametrize('code', ['1e100000', '1e-10000000', '0.5', 'NaN', 'true', '"invalid"'])
def test_invalid_status_never_truncates_to_success_or_expands_to_huge_integer(monkeypatch, code):
    from integrations.coinmarketcap.client import CmcClient
    raw = ('{"status":{"error_code":' + code + '},"data":[{"symbol":"BTC",'
           '"quote":[{"symbol":"USD","price":1}]}]}').encode()
    adapter, _ = transport(monkeypatch, raw)
    with pytest.raises(QuoteUnavailable):
        CmcClient('test-only', adapter).latest_usd_quote('BTC')
