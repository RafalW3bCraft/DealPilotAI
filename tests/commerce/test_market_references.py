from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Event
from urllib.parse import parse_qs, urlsplit

import pytest

from integrations.coinmarketcap.market import (
    MarketService, MissingApiKey, QuoteUnavailable, RateLimited,
)


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0

    def __call__(self):
        return self.now


def response(clock, *, asset_id=1, symbol="BTC", age=0, price="63319.87"):
    updated = datetime.fromtimestamp(clock() - age, timezone.utc).isoformat()
    return {
        "status": {"error_code": 0},
        "data": [{
            "id": asset_id, "symbol": symbol,
            "quote": [{"symbol": "USD", "price": price, "last_updated": updated}],
        }],
    }


class Transport:
    def __init__(self, clock):
        self.clock = clock
        self.calls = []
        self.status = 200
        self.body = response(clock)
        self.error = None

    def send(self, url, headers):
        self.calls.append((url, headers))
        if self.error:
            raise self.error
        return self.status, self.body


def setup_service(**kwargs):
    clock = Clock()
    transport = Transport(clock)
    service = MarketService("private-key", transport, clock=clock, **kwargs)
    return clock, transport, service


@pytest.mark.parametrize("symbol,asset_id", [
    ("BTC", 1), ("ETH", 1027), ("SOL", 5426), ("BCH", 1831),
])
def test_requests_exact_stable_id(symbol, asset_id):
    clock, transport, service = setup_service()
    transport.body = response(clock, asset_id=asset_id, symbol=symbol)
    quote = service.latest_usd_quote(symbol)
    query = parse_qs(urlsplit(transport.calls[0][0]).query)
    assert query == {"id": [str(asset_id)], "convert": ["USD"]}
    assert quote["id"] == asset_id
    assert quote["reference_only"] is True
    assert quote["price"] == "63319.87"
    assert "private-key" not in repr(quote)


def test_cache_expires_and_does_not_return_stale_on_failure():
    clock, transport, service = setup_service(ttl=10)
    quote = service.latest_usd_quote("BTC")
    quote["price"] = "0"
    assert service.latest_usd_quote("BTC")["price"] == "63319.87"
    assert len(transport.calls) == 1
    clock.now += 10
    transport.status = 503
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote("BTC")
    assert len(transport.calls) == 2


def test_source_freshness_limits_cache_lifetime():
    clock, transport, service = setup_service(ttl=60, max_age=100)
    transport.body = response(clock, age=99)
    service.latest_usd_quote("BTC")
    clock.now += 1
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote("BTC")
    assert len(transport.calls) == 2


@pytest.mark.parametrize("mutation", [
    lambda body: body["data"][0].update(id=1027),
    lambda body: body["data"][0].update(id=True),
    lambda body: body["data"][0].update(symbol="ETH"),
    lambda body: body["data"][0]["quote"][0].update(price="NaN"),
    lambda body: body["data"][0]["quote"][0].update(price="-1"),
    lambda body: body["data"][0]["quote"][0].update(last_updated=None),
    lambda body: body["data"][0]["quote"][0].update(last_updated="2027-01-15T08:00:00"),
    lambda body: body["status"].update(error_code=True),
])
def test_rejects_mismatched_or_invalid_response(mutation):
    _, transport, service = setup_service()
    mutation(transport.body)
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote("BTC")


@pytest.mark.parametrize("age", [300, 301, -6])
def test_rejects_expired_and_future_quotes(age):
    clock, transport, service = setup_service(max_age=300)
    transport.body = response(clock, age=age)
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote("BTC")


def test_rate_limits_block_transport_and_backoff_grows():
    clock, transport, service = setup_service(backoff=10)
    transport.status = 429
    for _ in range(2):
        with pytest.raises(RateLimited):
            service.latest_usd_quote("BTC")
    assert len(transport.calls) == 1
    clock.now += 10
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    assert len(transport.calls) == 2
    clock.now += 19
    with pytest.raises(RateLimited):
        service.latest_usd_quote("ETH")
    assert len(transport.calls) == 2
    clock.now += 1
    transport.status = 200
    transport.body = response(clock)
    assert service.latest_usd_quote("BTC")["symbol"] == "BTC"


def test_cmc_rate_error_also_throttles():
    _, transport, service = setup_service()
    transport.body["status"]["error_code"] = 1008
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    assert len(transport.calls) == 1


@pytest.mark.parametrize("code", [1009, "1009", 1010, "1010"])
def test_exhausted_plan_does_not_retry_on_short_backoff(code):
    clock, transport, service = setup_service(backoff=10)
    transport.status = 429
    transport.body = {"status": {"error_code": code}}
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    clock.now += 86400
    with pytest.raises(RateLimited):
        service.latest_usd_quote("ETH")
    assert len(transport.calls) == 1


def test_minute_rate_limit_waits_at_least_one_minute():
    clock, transport, service = setup_service(backoff=10)
    transport.status = 429
    transport.body = {"status": {"error_code": 1008}}
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    clock.now += 59
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    assert len(transport.calls) == 1


def test_transport_error_redacts_secret():
    _, transport, service = setup_service()
    transport.error = RuntimeError("private-key leaked by provider")
    with pytest.raises(QuoteUnavailable) as captured:
        service.latest_usd_quote("BTC")
    assert "private-key" not in str(captured.value)
    assert captured.value.__suppress_context__


@pytest.mark.parametrize('price', ['1e100000', '1e-100000', '1' * 65, '0.' + '1' * 65])
def test_rejects_unbounded_price_representation_before_caching(price):
    _, transport, service = setup_service()
    transport.body['data'][0]['quote'][0]['price'] = price
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote('BTC')
    assert service._cache == {}


def test_concurrent_requests_share_one_request():
    clock = Clock()
    entered, release = Event(), Event()

    class BlockingTransport(Transport):
        def send(self, url, headers):
            entered.set()
            assert release.wait(5)
            return super().send(url, headers)

    transport = BlockingTransport(clock)
    service = MarketService("private-key", transport, clock=clock)
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(service.latest_usd_quote, "BTC") for _ in range(8)]
        assert entered.wait(5)
        release.set()
        results = [future.result(timeout=5) for future in futures]
    assert len(transport.calls) == 1
    assert all(result == results[0] for result in results)


def test_missing_key_and_unsupported_symbols_never_call_transport():
    clock, transport, service = setup_service()
    with pytest.raises(MissingApiKey):
        MarketService("", transport, clock=clock)
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote("DOGE")
    assert transport.calls == []


@pytest.mark.parametrize("duration", [0, -1, float("nan"), float("inf"), True])
def test_invalid_cache_configuration(duration):
    clock = Clock()
    with pytest.raises(ValueError):
        MarketService("key", Transport(clock), ttl=duration, clock=clock)


def test_live_v3_decimal_string_status_code():
    _, transport, service = setup_service()
    transport.body["status"]["error_code"] = "0"
    assert service.latest_usd_quote("BTC")["id"] == 1


def test_non_numeric_string_status_fails_closed():
    _, transport, service = setup_service()
    transport.body["status"]["error_code"] = "0.0"
    with pytest.raises(QuoteUnavailable):
        service.latest_usd_quote("BTC")
