"""Stable-ID reference quotes; transport and clock are injectable."""
import math
import threading
import time
from concurrent.futures import Future
from datetime import datetime
from decimal import Decimal
from functools import partial
from .client import _exact_price

from .errors import MissingApiKey, QuoteUnavailable, RateLimited

SUPPORTED_IDS = {"BTC": 1, "ETH": 1027, "SOL": 5426, "BCH": 1831}
RATE_CODES = {1008, 1009, 1010, 1011}
ENDPOINT = "https://pro-api.coinmarketcap.com/v3/cryptocurrency/quotes/latest"


class MarketService:
    def __init__(self, key, transport, *, ttl=60, max_age=300,
                 backoff=30, clock=time.time):
        if not isinstance(key, str) or not key.strip():
            raise MissingApiKey("CoinMarketCap API key is required")
        for value in (ttl, max_age, backoff):
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or value <= 0):
                raise ValueError("Cache and backoff durations must be positive")
        self._key, self._transport, self._clock = key.strip(), transport, clock
        self._ttl, self._max_age, self._backoff = ttl, max_age, backoff
        self._lock = threading.Lock()
        self._cache, self._inflight = {}, {}
        self._blocked_until, self._rate_failures = 0, 0

    def latest_usd_quote(self, symbol):
        if not isinstance(symbol, str) or symbol not in SUPPORTED_IDS:
            raise QuoteUnavailable("Unsupported reference asset")
        return self._cached(symbol, partial(self._fetch, symbol))

    def bitcoin_market_share(self):
        return self._cached("btc_dominance", self._fetch_market_share)

    def _cached(self, key, fetch):
        with self._lock:
            now = self._clock()
            cached = self._cache.get(key)
            if cached and now < cached[1]:
                return dict(cached[0])
            self._cache.pop(key, None)
            flight = self._inflight.get(key)
            leader = flight is None
            if leader:
                if now < self._blocked_until:
                    raise RateLimited("rate_limited", "Reference service is throttled")
                flight = Future()
                self._inflight[key] = flight
        if leader:
            try:
                quote, source_time = fetch()
                now = self._clock()
                expires = min(now + self._ttl, source_time + self._max_age)
                if expires <= now:
                    raise QuoteUnavailable("Reference quote has expired")
                with self._lock:
                    self._cache[key] = (quote, expires)
                    self._rate_failures = 0
                flight.set_result((quote, expires))
            except Exception as exc:
                # _fetch redacts external errors; never retain response bodies.
                flight.set_exception(exc)
            finally:
                with self._lock:
                    self._inflight.pop(key, None)
        quote, expires = flight.result()
        if self._clock() >= expires:
            raise QuoteUnavailable("Reference quote has expired")
        return dict(quote)

    def _throttled(self, code=None):
        with self._lock:
            self._rate_failures = min(self._rate_failures + 1, 7)
            delay = min(self._backoff * 2 ** (self._rate_failures - 1), 3600)
            if code in (1009, 1010):
                # Reset timing is account-specific. Require operator intervention
                # rather than repeatedly probing an exhausted daily/monthly plan.
                delay = float("inf")
            elif code == 1008:
                delay = max(delay, 60)
            self._blocked_until = max(
                self._blocked_until, self._clock() + delay)
        raise RateLimited("rate_limited", "Reference service is throttled")

    def _fetch(self, symbol):
        asset_id = SUPPORTED_IDS[symbol]
        url = f"{ENDPOINT}?id={asset_id}&convert=USD"
        body = self._request(url)
        return self._parse_quote(symbol, asset_id, body)

    def _request(self, url):
        try:
            status, body = self._transport.send(
                url, {"X-CMC_PRO_API_KEY": self._key, "Accept": "application/json"})
        except Exception:
            raise QuoteUnavailable("Reference transport failed") from None
        metadata = body.get("status") if isinstance(body, dict) else None
        code = metadata.get("error_code") if isinstance(metadata, dict) else None
        # The live v3 API may serialize its status code as a decimal string.
        if isinstance(code,str) and code.isascii() and code.isdigit() and len(code) <= 4:
            code = int(code)
        if status == 429:
            self._throttled(code if type(code) is int else None)
        if status != 200 or not isinstance(body, dict):
            raise QuoteUnavailable("Reference service unavailable")
        if not isinstance(metadata, dict):
            raise QuoteUnavailable("Invalid reference response")
        if type(code) is int and code in RATE_CODES:
            self._throttled(code)
        if type(code) is not int or code != 0:
            raise QuoteUnavailable("Reference service rejected the request")
        return body

    def _source_time(self, updated):
        if not isinstance(updated, str):
            raise ValueError
        parsed = datetime.fromisoformat(updated.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError
        source_time = parsed.timestamp()
        if not -5 <= self._clock() - source_time < self._max_age:
            raise ValueError
        return source_time

    def _fetch_market_share(self):
        body = self._request("https://pro-api.coinmarketcap.com/v1/global-metrics/quotes/latest")
        try:
            data = body["data"]
            updated = data["last_updated"]
            source_time = self._source_time(updated)
            value = data["btc_dominance"]
            # CMC encodes this percentage as a JSON number. Zero is valid.
            if type(value) not in (int, Decimal, str):
                raise ValueError
            raw = str(value)
            if len(raw) > 80:
                raise ValueError
            share = Decimal(raw)
            if not share.is_finite() or not 0 <= share <= 100:
                raise ValueError
            percent = "0" if share.is_zero() else _exact_price(share)
        except (KeyError, TypeError, ValueError, ArithmeticError, QuoteUnavailable):
            raise QuoteUnavailable("Invalid or expired global market metrics") from None
        return {"btc_dominance": percent, "last_updated": updated}, source_time

    def _parse_quote(self, symbol, asset_id, body):
        try:
            data = body["data"]
            if not isinstance(data, list) or len(data) != 1:
                raise ValueError
            asset = data[0]
            if (type(asset["id"]) is not int or asset["id"] != asset_id
                    or asset["symbol"] != symbol):
                raise ValueError
            quotes = asset["quote"]
            if not isinstance(quotes, list):
                raise ValueError
            usd = [item for item in quotes
                   if isinstance(item, dict) and item.get("symbol") == "USD"]
            if len(usd) != 1:
                raise ValueError
            price = _exact_price(usd[0]["price"])
            updated = usd[0]["last_updated"]
            source_time = self._source_time(updated)
        except Exception:
            raise QuoteUnavailable("Invalid or expired reference quote") from None
        return {
            "id": asset_id, "symbol": symbol, "price": price,
            "last_updated": updated, "attribution": "CoinMarketCap",
            "reference_only": True,
        }, source_time
