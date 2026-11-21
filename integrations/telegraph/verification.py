"""Validate a purchased intelligence body before the app uses it."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from .errors import InvalidResponse
from .schemas import Intelligence


_PRICE_KEYS = ("price_usd", "usd_price", "price")
_NESTED = ("output", "result", "data", "signal", "answer")


def _as_decimal(value) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    if not isinstance(value, (int, float, str, Decimal)):
        return None
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not parsed.is_finite() or parsed <= 0:
        return None
    return parsed


def _price_candidates(body: dict) -> list[Decimal]:
    found: list[Decimal] = []
    containers = [body]
    containers.extend(body[key] for key in _NESTED if isinstance(body.get(key), dict))
    for container in containers:
        for key in _PRICE_KEYS:
            parsed = _as_decimal(container.get(key))
            if parsed is not None:
                found.append(parsed)
    unique = []
    for price in found:
        if all(price != existing for existing in unique):
            unique.append(price)
    return unique


def _provenance(body: dict) -> str:
    value = body.get("signal_hash")
    if isinstance(value, str) and re.fullmatch(r"0x[0-9a-fA-F]{64}", value):
        return value.lower()
    return ""


def verify_price_intelligence(body: object, *, intent: str, params: dict) -> Intelligence:
    """Validate the routed provider, request echo, price and signal-hash shape.

    This is syntactic validation, not authentication of the signal or receipt.
    """
    if not isinstance(body, dict):
        raise InvalidResponse("provider response is not a JSON object")
    miner_id = body.get("miner_id")
    if not isinstance(miner_id, str) or not miner_id.strip() or len(miner_id) > 200:
        raise InvalidResponse("provider response has no routed miner identifier")
    if body.get("intent") != intent:
        raise InvalidResponse("provider response intent does not match the request")
    echoed = body.get("input")
    if not isinstance(echoed, dict) or echoed.get("symbol") != params.get("symbol"):
        raise InvalidResponse("provider response symbol does not match the request")
    field_status = body.get("field_status")
    if field_status is not None and (not isinstance(field_status, dict)
                                     or field_status.get("price_usd") != "ok"):
        raise InvalidResponse("provider did not report a valid price field")
    prices = _price_candidates(body)
    if len(prices) != 1:
        raise InvalidResponse("provider response does not contain one positive USD price")
    provenance = _provenance(body)
    if not provenance:
        raise InvalidResponse("provider response has no provenance identifier")
    return Intelligence(
        intent=intent,
        params=dict(params),
        price_usd=prices[0],
        signal_hash=provenance,
        miner_id=miner_id.strip(),
        raw=body,
    )
