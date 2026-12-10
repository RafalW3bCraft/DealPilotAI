"""Turn a checked callback observation into catalog-grounded shopping advice.

This function does not fetch chain data, authenticate deployments, place orders,
or run automatically. Its caller must establish callback provenance and control
when a configured model is allowed to incur costs.
"""
from dataclasses import dataclass
import re

from ai.agent import AIShoppingService
from ai.search import search_tokens
from .callback_evidence import CallbackEvidence


class AdviceUnavailable(ValueError):
    """The event cannot safely be mapped to an available merchant product."""


@dataclass(frozen=True)
class PriceGuardAdvice:
    event_id: str
    sku: str
    catalog_price: str
    currency: str
    signal_reference_cents: int
    signal_observed_cents: int
    recommendation: dict
    provider: str
    fallback: bool
    model_observation: dict | None = None


def advise_callback(event, *, sku_bindings, catalog, shopping_service, actor_id):
    """Ask the existing grounded shopping service for alternatives, without purchasing.

    ``sku_bindings`` is trusted application configuration, never browser input.
    Event price values are signals and are not authoritative catalog prices.
    """
    if not isinstance(event, CallbackEvidence) or not isinstance(sku_bindings, dict):
        raise AdviceUnavailable('A callback observation and configured SKU mapping are required')
    if not isinstance(shopping_service, AIShoppingService):
        raise AdviceUnavailable('The catalog-grounded shopping service is required')
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise AdviceUnavailable('An actor is required')
    sku = sku_bindings.get(event.sku_hash)
    if not isinstance(sku, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', sku):
        raise AdviceUnavailable('Callback SKU is not mapped')
    product = catalog.get_product(sku)
    if (product is None or not getattr(product, 'available', product.active and product.stock > 0)
            or product.currency != 'USD'):
        raise AdviceUnavailable('Mapped merchant product is unavailable')
    if shopping_service.catalog is not catalog:
        raise AdviceUnavailable('Shopping service and product catalog must match')
    # A single bounded word cannot carry the full instructions from untrusted
    # catalog text into the user message. Titles remain in the data delimiter.
    # Preserve the disclosure in catalog/model data. It is not a product type
    # and should not displace the useful search term in the isolated profile.
    title = re.sub(r'^\s*SAMPLE\s*·\s*', '', product.title, count=1, flags=re.IGNORECASE)
    words = [word.lower() for word in re.findall(r'\b[A-Za-z]{3,24}\b', title)
             if search_tokens(word)]
    if not words:
        raise AdviceUnavailable('Product has no supported search term')
    query = (f'Find catalog alternatives for {words[0]}. An unverified price signal rose from '
             f'{event.reference_cents} to {event.observed_cents} cents.')
    candidates = shopping_service.tools.catalog_search(query=query, limit=8)
    if not any(item['sku'] == sku for item in candidates):
        raise AdviceUnavailable('Mapped product is absent from the model catalog context')
    recommendation = shopping_service.recommend(query=query, actor_id=actor_id, required_context_sku=sku)
    current = catalog.get_product(sku)
    if (current is None or not getattr(current, 'available', current.active and current.stock > 0)
            or (current.price, current.currency, getattr(current, 'version', None)) !=
               (product.price, product.currency, getattr(product, 'version', None))):
        raise AdviceUnavailable('Mapped product changed during inference')
    # Never expose a cart proposal as an automatic action.
    result = recommendation.model_dump(exclude={'cart_proposal'})
    return PriceGuardAdvice(
        event_id=event.event_id, sku=sku, catalog_price=str(product.price), currency=product.currency,
        signal_reference_cents=event.reference_cents, signal_observed_cents=event.observed_cents,
        recommendation=result, provider=recommendation.provider, fallback=recommendation.fallback,
    )
