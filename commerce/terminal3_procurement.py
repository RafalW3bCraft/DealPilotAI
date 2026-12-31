"""Prepare private TEE input from the buyer's unchanged held quote.

Internal library only: no endpoint, SDK invocation, DID-account linking,
delegation, spending, payment or stock transition. A positive remote result
would still need fresh quote/session/permission checks by a future dispatcher.
"""
import hashlib
import json
import re
from decimal import Decimal

from sqlalchemy import select

from commerce.schemas import format_money
from commerce.tenant_reservations import inventory_holds, inventory_transaction, tenant_orders


def _valid_agent(agent_did):
    return isinstance(agent_did, str) and re.fullmatch(r'did:t3n:[a-f0-9]{40}', agent_did) is not None


def prepare_policy(reservations, actor, quote_id, *, agent_did, budget_minor):
    """Return sensitive owner-reviewed input, never a public recommendation DTO.

    The agent is selected by trusted operator configuration. This format check
    does not authenticate a DID or establish a link to a website account.
    Supported currencies have exactly two decimal places; token settlement is
    independent and intentionally unsupported here.
    """
    if (not _valid_agent(agent_did)
            or type(budget_minor) is not int or not 0 <= budget_minor <= 1_000_000_000_000):
        raise ValueError('Valid agent and integer private budget required')
    actor = reservations._actor(actor)
    with inventory_transaction(reservations.engine) as conn:
        fixed, _ = _fixed_quote(reservations, conn, actor, quote_id)
        return dict(quote=fixed['quote'], max_total_minor=budget_minor, agent_did=agent_did,
                    valid_from_secs=fixed['valid_from_secs'], valid_until_secs=fixed['valid_until_secs'])


def _fixed_quote(reservations, conn, actor, quote_id):
    """Read and validate the held quote under the stock lock in the caller's transaction."""
    quote = reservations._row(conn, quote_id)
    if actor != quote['shopper_actor']:
        raise PermissionError('Only the quoted buyer may prepare a private policy')
    reservations._store(conn, organization=quote['organization_id'])
    product = reservations._product(conn, quote['organization_id'], quote['snapshot']['sku'])
    quote = reservations._row(conn, quote_id)  # After the catalog lock, like reserve().
    snapshot = quote['snapshot']
    hold = conn.execute(select(inventory_holds).where(
        inventory_holds.c.quote_id == quote_id)).mappings().first()
    ordered = conn.execute(select(tenant_orders.c.id).where(tenant_orders.c.quote_id == quote_id)).first()
    now = int(reservations.clock())
    if (quote['state'] != 'QUOTED'
            or not 0 <= quote['created_at'] <= now < quote['expires_at'] <= quote['created_at'] + 3600
            or hold is None or hold['state'] != 'HELD' or hold['expires_at'] <= now
            or hold['organization_id'] != quote['organization_id'] or hold['shopper_actor'] != actor
            or hold['sku'] != snapshot['sku'] or hold['quantity'] != snapshot['quantity']
            or ordered is not None or product.version != snapshot['product_version']
            or format_money(product.price) != snapshot['unit_price']
            or product.currency != snapshot['currency']
            or snapshot['currency'] not in {'USD', 'EUR', 'GBP', 'INR'}):
        raise ValueError('Active unchanged buyer-held quote required')
    total = product.price * snapshot['quantity'] * 100
    if (not total.is_finite() or total != total.to_integral_value()
            or not 0 < total <= Decimal('1000000000000')
            or format_money(product.price * snapshot['quantity']) != snapshot['total']):
        raise ValueError('Exact supported quote total required')
    canonical = dict(quote_id=quote['id'], organization_id=quote['organization_id'],
                     buyer=actor, created_at=quote['created_at'], expires_at=quote['expires_at'],
                     snapshot=snapshot)
    commitment = hashlib.sha256(json.dumps(canonical, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    return dict(quote=dict(commitment=commitment, total_minor=int(total), currency=snapshot['currency']),
                valid_from_secs=quote['created_at'],
                valid_until_secs=min(quote['expires_at'], hold['expires_at'])), quote['organization_id']
