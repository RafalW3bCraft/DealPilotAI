"""Read-only Anjoman account balance; this client cannot make paid requests.

An API key can also authorize spending elsewhere, so never expose or log it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import requests

BALANCE_URL = 'https://backend.telegraphprotocol.com/engine/escrow/balance'
_MAX_RESPONSE_BYTES = 65536


class BalanceError(Exception):
    """The account balance could not be safely obtained."""


@dataclass(frozen=True)
class AccountBalance:
    effective: Decimal
    escrow: Decimal
    debt: Decimal


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON field')
        result[key] = value
    return result


def _amount(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError('Invalid balance')
    try:
        number = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ValueError('Invalid balance') from None
    if not number.is_finite() or number < 0:
        raise ValueError('Invalid balance')
    return number


class AnjomanBalanceClient:
    """GET one fixed official endpoint, with no redirects and no retries."""

    def __init__(self, api_key, *, request=None):
        if (not isinstance(api_key, str) or not api_key.strip()
                or any(c in api_key for c in '\r\n')):
            raise BalanceError('Anjoman API key is not configured correctly')
        self._key = api_key.strip()
        self._request = request or requests.get

    def get_balance(self):
        try:
            response = self._request(
                BALANCE_URL,
                headers={'Authorization': 'Bearer ' + self._key, 'Accept': 'application/json'},
                timeout=10, allow_redirects=False, stream=True,
            )
            try:
                if response.status_code != 200:
                    raise BalanceError('Anjoman balance request failed; check account and key')
                parts, size = [], 0
                for part in response.iter_content(chunk_size=8192):
                    size += len(part)
                    if size > _MAX_RESPONSE_BYTES:
                        raise BalanceError('Anjoman balance response is too large')
                    parts.append(part)
                raw = b''.join(parts)
            finally:
                response.close()
        except BalanceError:
            raise
        except Exception:
            raise BalanceError('Anjoman balance service unavailable') from None
        try:
            body = json.loads(raw, parse_float=Decimal, object_pairs_hook=_unique_pairs)
            if not isinstance(body, dict):
                raise ValueError('Invalid response')
            return AccountBalance(
                effective=_amount(body['effectiveBalance']),
                escrow=_amount(body['escrowBalance']),
                debt=_amount(body['agentDebt']),
            )
        except (ValueError, TypeError, KeyError, UnicodeDecodeError):
            raise BalanceError('Anjoman balance response is invalid') from None
