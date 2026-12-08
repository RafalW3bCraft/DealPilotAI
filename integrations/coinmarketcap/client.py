"""Server-side quotes for CoinMarketCap API Hackathon, November 2026 Round 2.

The campaign key is sent only in the ``X-CMC_PRO_API_KEY`` header. A missing
key, a throttle, or a body without one exact USD price raises. Nothing in this
module is a checkout rate.
"""

from __future__ import annotations

import json
import os
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .errors import MissingApiKey, QuoteUnavailable, RateLimited

ROUND_ID = "2026-11-round-2"
BASE_URL = "https://pro-api.coinmarketcap.com"
ENDPOINT_PATH = "/v3/cryptocurrency/quotes/latest"
ATTRIBUTION = "Data provided by CoinMarketCap"
ATTRIBUTION_URL = "https://coinmarketcap.com/"
RATE_LIMIT_CODES = {1008, 1009, 1010, 1011}
MAX_RESPONSE_BYTES = 65536
MAX_PRICE_DIGITS = 64
MAX_RESPONSE_DEPTH = 32


class CmcClient:
    def __init__(self, api_key: str, transport):
        key = (api_key or "").strip()
        if not key:
            raise MissingApiKey("CMC_API_KEY is required")
        self._api_key = key
        self.transport = transport

    def latest_usd_quote(self, symbol: str) -> dict:
        ticker = _symbol(symbol)
        query = urlencode({"symbol": ticker, "convert": "USD"})
        url = f"{BASE_URL}{ENDPOINT_PATH}?{query}"
        status, body = self.transport.send(
            url,
            {"X-CMC_PRO_API_KEY": self._api_key, "Accept": "application/json"},
        )
        if status == 429 or _error_code(body) in RATE_LIMIT_CODES:
            code = _error_code(body)
            raise RateLimited(code, "CoinMarketCap rate limit reached")
        if status != 200 or _error_code(body) not in (0, None):
            raise QuoteUnavailable("CoinMarketCap did not return a quote")
        price, last_updated = _usd_price(body, ticker)
        return {
            "round_id": ROUND_ID,
            "endpoint": ENDPOINT_PATH,
            "symbol": ticker,
            "convert": "USD",
            "price": price,
            "last_updated": last_updated,
            "attribution": ATTRIBUTION,
            "attribution_url": ATTRIBUTION_URL,
            "checkout_rate": False,
            "reference_only": True,
        }


def from_env(transport=None):
    key = os.environ.get("CMC_API_KEY", "").strip()
    if not key:
        raise MissingApiKey("CMC_API_KEY is required")
    return CmcClient(key, transport or UrllibTransport())


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward the API key to an untrusted redirect destination.
        return None


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


def _validate_depth(body):
    # CPython versions differ in which nesting depths json.loads accepts. Apply
    # our own fixed container-depth bound without recursively walking the tree.
    pending = [(body, 1)]
    while pending:
        value, depth = pending.pop()
        if depth > MAX_RESPONSE_DEPTH:
            raise ValueError('JSON container depth exceeds supported limit')
        children = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
        pending.extend((child, depth + 1) for child in children
                       if isinstance(child, (dict, list)))


class UrllibTransport:
    """Used only when a real campaign key is present. Tests inject their own transport."""

    def __init__(self, timeout: float = 20):
        self.timeout = timeout

    def send(self, url: str, headers: dict) -> tuple[int, object]:
        request = Request(
            url,
            headers={**headers, "User-Agent": "DealPilotAI/coinmarketcap"},
        )
        status = None
        try:
            try:
                response = build_opener(_NoRedirects()).open(request, timeout=self.timeout)
            except HTTPError as exc:
                response = exc
            # Bound both success and error streams before JSON parsing. Always
            # close the response, including interrupted reads and HTTP errors.
            with response:
                status = response.code if isinstance(response, HTTPError) else response.status
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except (OSError, HTTPException):
            if status == 429:
                return status, {}
            raise QuoteUnavailable("CoinMarketCap did not return a quote") from None
        if len(raw) > MAX_RESPONSE_BYTES:
            if status == 429:
                return status, {}
            raise QuoteUnavailable("CoinMarketCap did not return a quote")
        try:
            body = json.loads(raw.decode(), parse_float=Decimal, parse_int=int, object_pairs_hook=_unique_pairs)
            _validate_depth(body)
        except (UnicodeDecodeError, ValueError, RecursionError, InvalidOperation):
            if status == 429:
                return status, {}
            raise QuoteUnavailable("CoinMarketCap did not return a quote") from None
        return status, body


def _symbol(symbol: str) -> str:
    ticker = (symbol or "").strip().upper()
    if not ticker or len(ticker) > 10 or not ticker.isalnum():
        raise QuoteUnavailable("symbol must be one ticker")
    return ticker


def _error_code(body: object) -> int | None:
    if not isinstance(body, dict):
        return None
    status = body.get("status")
    if not isinstance(status, dict):
        return None
    code = status.get("error_code")
    if code is None:
        return None
    if isinstance(code, str):
        return int(code) if code.isascii() and code.isdigit() and len(code) <= 4 else -1
    if isinstance(code, bool) or not isinstance(code, (int, Decimal)):
        return -1
    if isinstance(code, Decimal) and not code.is_finite():
        return -1
    # Check bounds/integrality before int(): a short scientific-notation input
    # must not expand to a huge integer or truncate a nonzero code to success.
    if not 0 <= code <= 2147483647:
        return -1
    bounded = int(code)
    return bounded if code == bounded else -1


def _usd_price(body: object, symbol: str) -> tuple[str, str | None]:
    if not isinstance(body, dict) or not isinstance(body.get("data"), list):
        raise QuoteUnavailable("CoinMarketCap quote shape was not the v3 array")
    matches = [
        row for row in body["data"]
        if isinstance(row, dict) and str(row.get("symbol", "")).upper() == symbol
    ]
    if len(matches) != 1:
        raise QuoteUnavailable("CoinMarketCap did not return one matching symbol")
    quotes = matches[0].get("quote")
    if not isinstance(quotes, list):
        raise QuoteUnavailable("CoinMarketCap quote shape was not the v3 array")
    usd = [
        item for item in quotes
        if isinstance(item, dict) and str(item.get("symbol", "")).upper() == "USD"
    ]
    if len(usd) != 1:
        raise QuoteUnavailable("CoinMarketCap did not return one USD quote")
    updated = usd[0].get("last_updated")
    if updated is not None and not isinstance(updated, str):
        raise QuoteUnavailable("CoinMarketCap last_updated was not a string")
    return _exact_price(usd[0].get("price")), updated


def _exact_price(value: object) -> str:
    if isinstance(value, bool) or isinstance(value, float):
        raise QuoteUnavailable("price must be an exact decimal from the API")
    try:
        if isinstance(value, Decimal):
            amount = value
        elif isinstance(value, int):
            if value.bit_length() > 256:
                raise QuoteUnavailable("price exceeds supported precision")
            amount = Decimal(value)
        elif isinstance(value, str):
            if len(value) > 256:
                raise QuoteUnavailable("price exceeds supported precision")
            amount = Decimal(value)
        else:
            raise QuoteUnavailable("price must be an exact decimal from the API")
    except (InvalidOperation, ValueError) as exc:
        raise QuoteUnavailable("price must be an exact decimal from the API") from exc
    if not amount.is_finite() or amount <= 0:
        raise QuoteUnavailable("price must be a positive decimal from the API")
    digits = amount.as_tuple()
    if (len(digits.digits) > MAX_PRICE_DIGITS or digits.exponent < -MAX_PRICE_DIGITS
            or amount.adjusted() >= MAX_PRICE_DIGITS):
        raise QuoteUnavailable("price exceeds supported precision")
    return format(amount, "f")
