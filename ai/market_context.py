"""Convert an explicit asset budget into a USD catalog search limit."""

import re
from datetime import datetime, timezone
from decimal import Decimal, localcontext

from integrations.coinmarketcap.errors import CmcError
from integrations.coinmarketcap.market import SUPPORTED_IDS, MarketService

BUDGET_PREFIX = r"\b(?:under|below|max(?:imum)?|up\s*to|budget(?:\s*of)?|less\s+than)\s*"
_SYMBOLS = "|".join(SUPPORTED_IDS)
ASSET_BUDGET_RE = re.compile(
    BUDGET_PREFIX + rf"([+-]?[0-9.,]+(?:e[+-]?[0-9]+)?)\s+({_SYMBOLS})\b",
    re.IGNORECASE | re.ASCII,
)
_AMOUNT_RE = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,18})?")


def resolve_market_context(query: str, service: MarketService | None) -> tuple[dict, Decimal] | None:
    if service is None:
        return None
    matches = ASSET_BUDGET_RE.findall(query)
    if len(matches) != 1:
        return None
    amount, symbol = matches[0]
    if not _AMOUNT_RE.fullmatch(amount):
        return None

    try:
        quote = service.latest_usd_quote(symbol.upper())
    except CmcError:
        return None

    # MarketService validates freshness, identity and the exact positive price.
    # Canonicalize the timestamp before putting external data in a prompt.
    source_time = datetime.fromisoformat(quote['last_updated'].replace('Z', '+00:00'))
    quantity = Decimal(amount)
    price = Decimal(quote['price'])
    with localcontext() as ctx:
        ctx.prec = len(quantity.as_tuple().digits) + len(price.as_tuple().digits)
        search_limit = quantity * price

    return {
        'symbol': symbol.upper(),
        'currency': 'USD',
        'price': quote['price'],
        'last_updated': source_time.astimezone(timezone.utc).isoformat(),
        'attribution': 'CoinMarketCap',
        'reference_only': True,
        'checkout_rate': False,
    }, search_limit
