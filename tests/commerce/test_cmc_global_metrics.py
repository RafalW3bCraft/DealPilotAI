from datetime import datetime, timezone

import pytest

from integrations.coinmarketcap.market import MarketService, QuoteUnavailable, RateLimited


def test_market_share_uses_global_endpoint_and_cache():
    now = 1_800_000_000
    updated = datetime.fromtimestamp(now, timezone.utc).isoformat()
    calls = []

    class Transport:
        def send(self, url, headers):
            calls.append(url)
            return 200, {"status": {"error_code": "0"}, "data": {
                "btc_dominance": "61.25", "last_updated": updated}}

    service = MarketService("fixture", Transport(), clock=lambda: now)
    result = service.bitcoin_market_share()
    assert result == {"btc_dominance": "61.25", "last_updated": updated}
    assert service.bitcoin_market_share() == result
    assert calls == ["https://pro-api.coinmarketcap.com/v1/global-metrics/quotes/latest"]


@pytest.mark.parametrize("value,stamp", [
    ("101", 0), ("-1", 0), ("NaN", 0), (True, 0), ("61", -301), ("61", 10),
])
def test_invalid_market_share_is_rejected(value, stamp):
    now = 1_800_000_000
    updated = datetime.fromtimestamp(now + stamp, timezone.utc).isoformat()

    class Transport:
        def send(self, url, headers):
            return 200, {"status": {"error_code": 0},
                         "data": {"btc_dominance": value, "last_updated": updated}}

    with pytest.raises(QuoteUnavailable):
        MarketService("fixture", Transport(), clock=lambda: now).bitcoin_market_share()


def test_global_metrics_throttling_applies_to_asset_quotes():
    calls = []

    class Transport:
        def send(self, url, headers):
            calls.append(url)
            return 429, {}

    service = MarketService("fixture", Transport())
    with pytest.raises(RateLimited):
        service.bitcoin_market_share()
    with pytest.raises(RateLimited):
        service.latest_usd_quote("BTC")
    assert len(calls) == 1


def test_merchant_can_open_share_without_requesting_an_asset_quote(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from tests.commerce.test_web_routes import _make_app

    app = _make_app(monkeypatch, tmp_path, ENABLE_CMC="true")
    app.extensions["cmc_market"] = SimpleNamespace(bitcoin_market_share=lambda: {
        "btc_dominance": "55.625", "last_updated": "2026-12-08T00:00:00Z",
    })
    response = app.test_client().get("/merchant/market-references?view=market-share")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert b"55.625%" in response.data
    assert b'<meter min="0" max="100" value="55.625"' in response.data


def test_disabled_market_share_never_builds_service(monkeypatch, tmp_path):
    from tests.commerce.test_web_routes import _make_app

    app = _make_app(monkeypatch, tmp_path, ENABLE_CMC="false")
    response = app.test_client().get("/merchant/market-references?view=market-share")
    assert response.status_code == 200
    assert b"disabled" in response.data
    assert "cmc_market" not in app.extensions
