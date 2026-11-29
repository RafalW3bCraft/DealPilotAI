"""Prepare a capped Anjoman request; deliberately performs no network I/O.

This is not an authorization, settlement verifier or enabled paid adapter.
"""
import re
import unicodedata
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


def prepare_shipping_request(origin, destination, weight_kg, max_spend_usdc):
    """Build one published shipping intent, without authorizing or sending it.

    Use coarse public places; these bounded labels remain untrusted provider input.
    Restricted place-name characters exclude URL delimiters and control separators.
    The positive, six-decimal weight subset is stricter than published schema v3.
    No product, inventory, carrier booking or settlement claim is made here.
    """
    for location in (origin, destination):
        if (not isinstance(location, str) or not 1 <= len(location) <= 120
                or location != location.strip()
                or any(not (unicodedata.category(c)[0] in 'LMN' or c in " ,.-'’()")
                       for c in location)
                or location.lower().startswith('www.')):
            raise InvalidChatRequest('A bounded public origin and destination are required')
    if (not isinstance(weight_kg, str)
            or not re.fullmatch(r'(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,6})?', weight_kg)):
        raise InvalidChatRequest('Weight must be a decimal kilogram amount')
    weight = Decimal(weight_kg)
    if not 0 < weight <= 100000:
        raise InvalidChatRequest('Weight must be positive and no more than 100000 kg')
    encoded_weight = float(weight)
    if Decimal(str(encoded_weight)) != weight:
        raise InvalidChatRequest('Weight cannot be represented exactly in the request')
    # Reuse the reviewed spend validator, preserving the legacy price payload.
    spend = prepare_price_request('BTC', max_spend_usdc)['maxSpendUsd']
    return {
        'message': 'Estimate the shipping rate and delivery time for the specified parcel route.',
        'stream': False,
        'intent': 'SHIP_RATE_ETA_GENERAL',
        'params': {'origin': origin, 'destination': destination, 'weight_kg': encoded_weight},
        'maxSpendUsd': spend,
        'paymentMethod': 'escrow',
    }
