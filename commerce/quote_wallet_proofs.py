"""Server-derived wallet-control scope for an existing held goods quote.

Internal preparation only. A quote remains UNPAID and expiring; no payment plan
may be dispatched until a separate atomic order/rail/stock transition exists.
Callers must authenticate and check session revocation on each operation.
"""
import hashlib
import json
from contextlib import nullcontext

from sqlalchemy import select

from commerce.schemas import format_money
from commerce.tenant_reservations import inventory_holds, inventory_transaction, tenant_orders
from integrations.aevum.errors import PaymentUnverified


class QuoteWalletProofs:
    def __init__(self, reservations, proofs):
        if reservations.engine is not proofs.engine:
            raise ValueError('Quote and wallet authority must use the same PostgreSQL engine')
        self.reservations, self.proofs = reservations, proofs

    def _scope_for_order_quote(self, conn, row):
        """Recover immutable pre-conversion proof scope under the order's lock.

        Does not authorize a new hold or ignore an existing order. Used only by
        the trusted order adapter to recheck the original EOA proof at consent.
        """
        quote = self.reservations._row(conn, row['quote_id'])
        if (quote['organization_id'] != row['organization_id']
                or quote['shopper_actor'] != row['shopper_actor']
                or quote['snapshot'] != row['snapshot']):
            raise PaymentUnverified('Original quote differs from order terms')
        canonical = dict(quote_id=quote['id'], organization_id=quote['organization_id'],
                         buyer=quote['shopper_actor'], created_at=quote['created_at'],
                         expires_at=quote['expires_at'], snapshot=quote['snapshot'])
        digest = hashlib.sha256(json.dumps(canonical, sort_keys=True,
            separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        return {'order_reference': 'goods-quote/' + quote['id'], 'terms_hash': digest}

    def _scope(self, actor, quote_id, *, connection=None):
        service = self.reservations
        actor = service._actor(actor)
        with (nullcontext(connection) if connection is not None else inventory_transaction(service.engine)) as conn:
            quote = service._row(conn, quote_id)
            if actor != quote['shopper_actor']:
                raise PermissionError('Only the quoted buyer may bind a wallet')
            service._store(conn, organization=quote['organization_id'])
            snapshot = quote['snapshot']
            product = service._product(conn, quote['organization_id'], snapshot['sku'])
            # Read again after the product lock, matching the inventory writer's
            # lock order. This function never creates or extends a stock hold.
            quote = service._row(conn, quote_id)
            hold = conn.execute(select(inventory_holds).where(
                inventory_holds.c.quote_id == quote_id)).mappings().first()
            ordered = conn.execute(select(tenant_orders.c.id).where(
                tenant_orders.c.quote_id == quote_id)).first()
            now = int(service.clock())
            if (quote['state'] != 'QUOTED' or quote['expires_at'] <= now
                    or hold is None or hold['state'] != 'HELD' or hold['expires_at'] <= now
                    or hold['organization_id'] != quote['organization_id'] or hold['shopper_actor'] != actor
                    or hold['sku'] != snapshot['sku'] or hold['quantity'] != snapshot['quantity']
                    or ordered is not None or product.version != snapshot['product_version']
                    or format_money(product.price) != snapshot['unit_price']
                    or product.currency != snapshot['currency']):
                raise PaymentUnverified('Active unchanged buyer-held quote required')
            canonical = dict(quote_id=quote['id'], organization_id=quote['organization_id'],
                             buyer=actor, created_at=quote['created_at'], expires_at=quote['expires_at'],
                             snapshot=quote['snapshot'])
            digest = hashlib.sha256(json.dumps(canonical, sort_keys=True,
                separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        return {'order_reference': 'goods-quote/' + quote_id, 'terms_hash': digest}

    def issue(self, actor, session_hash, quote_id, address):
        return self.proofs.issue(actor=actor, session_hash=session_hash, address=address,
                                 **self._scope(actor, quote_id))

    def verify(self, actor, session_hash, quote_id, proof_id, signature, rpc):
        scope = self._scope(actor, quote_id)
        result = self.proofs.verify(proof_id, actor=actor, session_hash=session_hash,
                                   signature=signature, rpc=rpc, **scope)
        # A quote can change/cancel or become a PayPal order during RPC. Never
        # return a usable scope based solely on the pre-RPC snapshot.
        if self._scope(actor, quote_id) != scope:
            raise PaymentUnverified('Quote changed while verifying wallet')
        return result

    def require(self, actor, session_hash, quote_id, proof_id, *, connection=None):
        return self.proofs.require(proof_id, actor=actor, session_hash=session_hash,
                                   connection=connection, **self._scope(actor, quote_id, connection=connection))
