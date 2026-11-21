"""Prepare a capped Anjoman request; deliberately performs no network I/O.

This is not an authorization, settlement verifier or enabled paid adapter.
"""
import re
from decimal import Decimal

from .schemas import ALLOWED_SYMBOLS


class InvalidChatRequest(ValueError):
    """The request cannot be safely prepared."""


def prepare_price_request(symbol, max_spend_usdc):
    if not isinstance(symbol, str) or symbol not in ALLOWED_SYMBOLS:
        raise InvalidChatRequest('Unsupported reference asset')
    if (not isinstance(max_spend_usdc, str)
            or not re.fullmatch(r'0(?:\.[0-9]{1,6})?', max_spend_usdc)):
        raise InvalidChatRequest('Spend must be a decimal USDC amount')
    amount = Decimal(max_spend_usdc)
    if not Decimal('0') < amount <= Decimal('0.05'):
        raise InvalidChatRequest('Spend must be positive and no more than 0.05 USDC')
    encoded_amount = float(amount)
    if Decimal(str(encoded_amount)) != amount:
        raise InvalidChatRequest('Spend cannot be represented exactly in the request')
    return {
        'message': f'What is the current price of {symbol} in USD?',
        'stream': False,
        'intent': 'CRYPTO_PRICE_USD',
        'params': {'symbol': symbol},
        'maxSpendUsd': encoded_amount,
    }
