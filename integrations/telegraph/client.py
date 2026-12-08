"""HTTP client for Telegraph discovery and the Engine ask API.

Discovery is unpaid. An ask without a payment header is expected to return
HTTP 402 on the public dev node. This client never invents a paid result.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from decimal import Decimal, DecimalException
from typing import Protocol
from urllib.parse import urlsplit

import requests

from .errors import InvalidResponse, ProviderTimeout, TelegraphError, UnsupportedIntent
from .schemas import Offering, PaymentOption

ALLOWED_HOSTS = {"devnode.telegraphprotocol.com"}
MAX_RESPONSE_BYTES = 1048576
MAX_JSON_DEPTH = 64


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON field')
        result[key] = value
    return result


def _nonfinite(_):
    raise ValueError('Non-finite JSON number')


def decode_provider_json(body):
    """One bounded, exact decoder for bodies and payment challenge headers."""
    if not isinstance(body, bytes) or len(body) > MAX_RESPONSE_BYTES:
        raise InvalidResponse('provider response exceeds the JSON limit')
    try:
        result = json.loads(body.decode('utf-8'), parse_float=Decimal,
                            parse_constant=_nonfinite, object_pairs_hook=_unique_fields)
        pending = [(result, 0)]
        while pending:
            value, depth = pending.pop()
            if isinstance(value, (dict, list)):
                if depth >= MAX_JSON_DEPTH:
                    raise ValueError('JSON nesting limit exceeded')
                children = value.values() if isinstance(value, dict) else value
                pending.extend((child, depth + 1) for child in children)
        return result
    except (ValueError, UnicodeError, RecursionError, DecimalException):
        raise InvalidResponse('provider response is not unambiguous finite JSON') from None


class HttpResponse:
    def __init__(self, status: int, headers: dict, body: bytes):
        self.status = status
        self.headers = {str(key).lower(): value for key, value in headers.items()}
        self.body = body

    def json(self):
        return decode_provider_json(self.body)


class Transport(Protocol):
    def request(self, method: str, url: str, headers: dict, body: bytes | None, timeout: float) -> HttpResponse:
        """Perform one HTTP call."""


@dataclass
class RequestsTransport:
    def request(self, method: str, url: str, headers: dict, body: bytes | None, timeout: float) -> HttpResponse:
        try:
            parsed = urlsplit(url)
            allowed = (parsed.scheme == 'https' and parsed.hostname in ALLOWED_HOSTS
                       and not parsed.username and not parsed.password and parsed.port in (None, 443))
        except ValueError:
            allowed = False
        if not allowed:
            raise TelegraphError("Telegraph URL is not the official dev node")
        if type(timeout) not in (int, float) or not Decimal(str(timeout)).is_finite() or timeout <= 0:
            raise TelegraphError('A finite positive request timeout is required')
        deadline = time.monotonic() + timeout
        try:
            response = requests.request(
                method,
                url,
                headers=headers,
                data=body,
                timeout=timeout,
                allow_redirects=False,
                stream=True,
            )
            try:
                if 300 <= response.status_code < 400:
                    raise TelegraphError("Telegraph redirects are forbidden")
                chunks, size = [], 0
                for chunk in response.iter_content(chunk_size=8192):
                    if time.monotonic() >= deadline:
                        raise ProviderTimeout('Telegraph response exceeded its streaming deadline')
                    size += len(chunk)
                    if size > MAX_RESPONSE_BYTES:
                        raise InvalidResponse('provider response exceeds the JSON limit')
                    chunks.append(chunk)
                if time.monotonic() >= deadline:
                    raise ProviderTimeout('Telegraph response exceeded its streaming deadline')
                return HttpResponse(response.status_code, dict(response.headers), b''.join(chunks))
            finally:
                response.close()
        except requests.Timeout as exc:
            raise ProviderTimeout("Telegraph request timed out") from exc
        except requests.RequestException as exc:
            raise ProviderTimeout("Telegraph request failed before a response") from exc


def parse_offerings(payload: object) -> list[Offering]:
    rows = payload
    if isinstance(payload, dict):
        rows = payload.get("miners", payload.get("data", []))
    if not isinstance(rows, list):
        raise InvalidResponse("miner catalog is not a list")
    offerings: list[Offering] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        intents = tuple(str(item) for item in (row.get("supported_intents") or []) if isinstance(item, str))
        raw_price = row.get('min_price_usdc')
        if type(raw_price) is int:
            price = raw_price
        elif isinstance(raw_price, str) and re.fullmatch(r'[0-9]{1,20}', raw_price):
            price = int(raw_price)
        else:
            continue
        if not 0 <= price < 10**20:
            continue
        offerings.append(
            Offering(
                miner_id=str(row.get("id") or ""),
                name=str(row.get("name") or ""),
                slug=str(row.get("slug") or ""),
                intents=intents,
                min_price_atomic=price,
            )
        )
    return offerings


def parse_payment_options(payload: object) -> list[PaymentOption]:
    if not isinstance(payload, dict):
        raise InvalidResponse("payment challenge is not a JSON object")
    accepts = payload.get("accepts")
    if not isinstance(accepts, list) or not accepts:
        raise InvalidResponse("payment challenge has no accepts")
    options: list[PaymentOption] = []
    for item in accepts:
        if not isinstance(item, dict):
            continue
        amount = item.get("amount")
        timeout = item.get("maxTimeoutSeconds",60)
        if type(timeout) is not int or not 0 < timeout <= 300:
            continue
        if not isinstance(amount,(str,int)) or isinstance(amount,bool):
            continue
        if isinstance(amount,str) and (not amount.isascii() or not amount.isdigit()):
            continue
        try:
            atomic = int(str(amount))
        except (TypeError, ValueError):
            continue
        options.append(
            PaymentOption(
                scheme=str(item.get("scheme") or ""),
                network=str(item.get("network") or ""),
                amount_atomic=atomic,
                asset=str(item.get("asset") or ""),
                pay_to=str(item.get("payTo") or item.get("pay_to") or ""),
                max_timeout_seconds=timeout,
            )
        )
    return options


class TelegraphClient:
    def __init__(self, base_url: str, transport: Transport, timeout: float = 20):
        self.base_url = base_url.rstrip("/")
        self.transport = transport
        self.timeout = timeout

    def _request(self, method: str, url: str, headers: dict, body: bytes | None) -> HttpResponse:
        try:
            return self.transport.request(method, url, headers, body, self.timeout)
        except ProviderTimeout:
            raise
        except TimeoutError as exc:
            raise ProviderTimeout("Telegraph request timed out") from exc

    def require_published_intent(self, name: str) -> dict:
        """Unpaid preflight; HTTP 200 alone does not establish an active intent.

        This does not authorize a purchase or authenticate an eventual receipt.
        Existing purchase paths retain their independent financial gates.
        """
        if not isinstance(name, str) or not re.fullmatch(r'[A-Z][A-Z0-9_]{1,79}', name):
            raise UnsupportedIntent('An exact published intent name is required')
        response = self._request('GET', self.base_url + '/engine/v1/intents',
                                 {'Accept': 'application/json'}, None)
        if response.status != 200:
            raise InvalidResponse('Intent catalog is unavailable')
        catalog = response.json()
        rows = catalog.get('intents') if isinstance(catalog, dict) else None
        if not isinstance(rows, list) or len(rows) > 1024:
            raise InvalidResponse('Intent catalog is invalid')
        matches = [row for row in rows if isinstance(row, dict) and row.get('intent_name') == name]
        if (len(matches) != 1 or matches[0].get('canonical') is not True
                or type(matches[0].get('miner_count')) is not int or matches[0]['miner_count'] <= 0):
            raise UnsupportedIntent('No canonical served intent matches the request')
        response = self._request('GET', self.base_url + '/engine/v1/intents/' + name,
                                 {'Accept': 'application/json'}, None)
        if response.status != 200:
            raise InvalidResponse('Intent schema is unavailable')
        schema = response.json()
        if (not isinstance(schema, dict) or schema.get('intent_name') != name
                or type(schema.get('miner_count')) is not int or schema['miner_count'] <= 0
                or not isinstance(schema.get('lifecycle'), dict)
                or schema['lifecycle'].get('state') != 'active'):
            raise UnsupportedIntent('Intent schema does not confirm an active served intent')
        for section, field in [('request', 'params'), ('response', 'fields')]:
            parent = schema.get(section)
            fields = parent.get(field) if isinstance(parent, dict) else None
            if not isinstance(fields, list) or not 1 <= len(fields) <= 100:
                raise InvalidResponse('Intent schema fields are missing')
            names = set()
            for item in fields:
                if (not isinstance(item, dict) or not isinstance(item.get('name'), str)
                        or not re.fullmatch(r'[a-z][a-z0-9_]{0,79}', item['name'])
                        or item['name'] in names or not isinstance(item.get('type'), str)
                        or not re.fullmatch(r'[a-z][a-z0-9_]{0,39}', item['type'])
                        or ('required' in item and type(item['required']) is not bool)):
                    raise InvalidResponse('Intent schema has ambiguous fields')
                names.add(item['name'])
        return schema

    def discover(self, intent: str | None = None, limit: int = 20) -> list[Offering]:
        url = f"{self.base_url}/api/miners?limit={int(limit)}"
        if intent:
            url += f"&intent={intent}"
        response = self._request(
            "GET",
            url,
            {"Accept": "application/json", "User-Agent": "DealPilotAI"},
            None,
        )
        if response.status != 200:
            raise InvalidResponse(f"miner discovery returned HTTP {response.status}")
        return parse_offerings(response.json())

    def ask(self, intent: str, params: dict, payment_signature: str | None = None) -> HttpResponse:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "DealPilotAI",
        }
        if payment_signature:
            headers["PAYMENT-SIGNATURE"] = payment_signature
        body = json.dumps({"intent": intent, "params": params}, separators=(",", ":")).encode()
        return self._request(
            "POST",
            f"{self.base_url}/engine/v1/ask",
            headers,
            body,
        )
