"""Stable-ID reference quotes; transport and clock are injectable."""
import math
import threading
import time
from concurrent.futures import Future
from datetime import datetime
from decimal import Decimal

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
        with self._lock:
            now = self._clock()
            cached = self._cache.get(symbol)
            if cached and now < cached[1]:
                return dict(cached[0])
            self._cache.pop(symbol, None)
            flight = self._inflight.get(symbol)
            leader = flight is None
            if leader:
                if now < self._blocked_until:
                    raise RateLimited("rate_limited", "Reference service is throttled")
                flight = Future()
                self._inflight[symbol] = flight
        if leader:
            try:
                quote, source_time = self._fetch(symbol)
                now = self._clock()
                expires = min(now + self._ttl, source_time + self._max_age)
                if expires <= now:
                    raise QuoteUnavailable("Reference quote has expired")
                with self._lock:
                    self._cache[symbol] = (quote, expires)
                    self._rate_failures = 0
                flight.set_result((quote, expires))
            except Exception as exc:
                # _fetch redacts external errors; never retain response bodies.
                flight.set_exception(exc)
            finally:
                with self._lock:
                    self._inflight.pop(symbol, None)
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
            raw_price = usd[0]["price"]
            if isinstance(raw_price, (bool, float)):
                raise ValueError
            price = Decimal(str(raw_price))
            if not price.is_finite() or price <= 0:
                raise ValueError
            updated = usd[0]["last_updated"]
            if not isinstance(updated, str):
                raise ValueError
            parsed = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError
            source_time = parsed.timestamp()
            age = self._clock() - source_time
            if age < -5 or age >= self._max_age:
                raise ValueError
        except Exception:
            raise QuoteUnavailable("Invalid or expired reference quote") from None
        return {
            "id": asset_id, "symbol": symbol, "price": format(price, "f"),
            "last_updated": updated, "attribution": "CoinMarketCap",
            "reference_only": True,
        }, source_time
