"""Sandbox-only tenant goods payments and manually recorded fulfillment.

The gateway is server-injected, never a browser-provided payment observation.
Default construction disables dispatch. Unknown provider outcomes retain stock;
only an authenticated GET with exact bindings can mark an order paid. No refund,
post-dispatch cancellation, webhook shortcut or live-money adapter is provided.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from types import MappingProxyType
import re
from urllib.parse import urlsplit
from uuid import uuid4

from sqlalchemy import insert, select, update

from commerce.merchant_catalog import MerchantCatalog, tenant_products
from commerce.schemas import format_money
from commerce.tenant_reservations import (
    RETAINED_ORDER_STATES, inventory_holds, inventory_transaction, tenant_orders,
)


class TenantOrders:
    def __init__(self, reservations, *, gateway=None, recipients=None):
        self.reservations, self.directory = reservations, reservations.directory
        self.engine, self.gateway = reservations.engine, gateway
        selected = dict(recipients or {})
        if any(not isinstance(org, str) or not isinstance(mid, str)
               or re.fullmatch(r'[A-Z0-9]{13}', mid) is None for org, mid in selected.items()):
            raise ValueError('Explicit sandbox merchant recipient required')
        self.recipients = MappingProxyType(selected)

    @staticmethod
    def _row(connection, identifier):
        if not isinstance(identifier, str) or re.fullmatch(r'[a-f0-9]{32}', identifier) is None:
            raise PermissionError('Order unavailable')
        row = connection.execute(select(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier)).mappings().first()
        if row is None or row['provider'] != 'paypal_sandbox':
            raise PermissionError('Order unavailable')
        return row

    def _role(self, actor, row):
        actor = self.reservations._actor(actor)
        if actor == row['shopper_actor']:
            return 'shopper'
        return self.directory.identity(actor, row['organization_id'])['role']

    @staticmethod
    def _allowed(role, row):
        if row['state'] != 'PAID':
            return set()
        if role == 'shopper':
            return {'COMPLETED'} if row['fulfillment_state'] == 'DELIVERED' else set()
        if role in {'owner', 'operator'}:
            return {'UNFULFILLED': {'PROCESSING'}, 'PROCESSING': {'READY'},
                    'READY': {'DELIVERED'}}.get(row['fulfillment_state'], set())
        return set()

    def _view(self, row, actor):
        if row['provider'] != 'paypal_sandbox':
            raise PermissionError('Order unavailable')
        role = self._role(actor, row)
        expired = row['state'] == 'PREPARED' and row['expires_at'] <= int(self.reservations.clock())
        return {**row['snapshot'], 'id': row['id'], 'quote_id': row['quote_id'],
                'organization_id': row['organization_id'], 'provider': row['provider'],
                'payment_status': 'EXPIRED' if expired else row['state'],
                'fulfillment_state': row['fulfillment_state'], 'expires_at': row['expires_at'],
                'version': row['version'], 'provider_order_id': row['provider_order_id'],
                'capture_id': row['capture_id'],
                'approval_url': row['approval_url'] if role == 'shopper' and row['state'] == 'AWAITING_APPROVAL' else None,
                'can_dispatch': role == 'shopper' and row['state'] == 'PREPARED' and not expired and self.gateway is not None,
                'can_capture': role == 'shopper' and row['state'] == 'AWAITING_APPROVAL' and self.gateway is not None,
                'can_cancel': role == 'shopper' and row['state'] == 'PREPARED',
                'can_reconcile': role in {'shopper', 'owner', 'operator'} and bool(row['provider_order_id'])
                    and row['state'] not in {'PAID', 'CANCELED'} and self.gateway is not None,
                'allowed_fulfillment': sorted(self._allowed(role, row))}

    def get(self, actor, identifier):
        with self.engine.connect() as connection:
            return self._view(self._row(connection, identifier), actor)

    def list_for(self, actor):
        actor = self.reservations._actor(actor)
        orgs = [m['organization_id'] for m in self.directory.memberships(actor)
                if m['status'] not in {'suspended', 'rejected'}]
        with self.engine.connect() as connection:
            rows = connection.execute(select(tenant_orders).where(
                ((tenant_orders.c.shopper_actor == actor) | tenant_orders.c.organization_id.in_(orgs)),
                tenant_orders.c.provider == 'paypal_sandbox')
                .order_by(tenant_orders.c.created_at.desc(), tenant_orders.c.id).limit(100)).mappings().all()
        return [self._view(row, actor) for row in rows]

    def prepare(self, actor, quote_id):
        actor = self.reservations._actor(actor)
        if self.gateway is None:
            raise ValueError('Sandbox payment workflow is disabled')
        with inventory_transaction(self.engine) as connection:
            quote = self.reservations._row(connection, quote_id)
            if actor != quote['shopper_actor']:
                raise PermissionError('Only the buyer may prepare payment')
            self.reservations._store(connection, organization=quote['organization_id'])
            product = self.reservations._product(connection, quote['organization_id'], quote['snapshot']['sku'])
            existing = connection.execute(select(tenant_orders).where(tenant_orders.c.quote_id == quote_id)).mappings().first()
            if existing is not None:
                if existing['provider'] != 'paypal_sandbox':
                    raise ValueError('Quote already belongs to another payment workflow')
                return self._view(existing, actor)
            hold = connection.execute(select(inventory_holds).where(
                inventory_holds.c.quote_id == quote_id).with_for_update()).mappings().first()
            snapshot = quote['snapshot']
            if (hold is None or hold['state'] != 'HELD' or quote['state'] != 'QUOTED'
                    or hold['expires_at'] <= int(self.reservations.clock())):
                raise ValueError('An active approved inventory hold is required')
            if (product.version != snapshot['product_version'] or product.currency != 'USD'
                    or format_money(product.price) != snapshot['unit_price']):
                raise ValueError('Catalog changed or currency unsupported; request a new quote')
            recipient = self.recipients.get(quote['organization_id'])
            if recipient is None:
                raise ValueError('Approved sandbox recipient is not configured')
            row = dict(id=uuid4().hex, quote_id=quote_id, organization_id=quote['organization_id'],
                shopper_actor=actor, sku=product.sku, quantity=snapshot['quantity'], snapshot=dict(snapshot),
                recipient=recipient, provider='paypal_sandbox', state='PREPARED',
                fulfillment_state='UNFULFILLED', version=1, created_at=int(self.reservations.clock()),
                expires_at=quote['expires_at'],
                provider_order_id=None, capture_id=None, approval_url=None)
            # Transfer the stock claim under the product and hold locks. The old
            # unpaid hold closes; only the new order now contributes to held stock.
            connection.execute(insert(tenant_orders).values(**row))
            connection.execute(update(inventory_holds).where(inventory_holds.c.quote_id == quote_id).values(state='CANCELED'))
            self.directory._audit(connection, actor, row['organization_id'], 'hold_converted_to_order', row['id'])
            return self._view(row, actor)

    def _claim(self, actor, identifier, expected, target):
        """Persist authority before any network mutation; concurrent callers lose."""
        with inventory_transaction(self.engine) as connection:
            row = self._row(connection, identifier)
            if actor != row['shopper_actor']:
                raise PermissionError('Only the buyer may authorize a payment operation')
            self.reservations._store(connection, organization=row['organization_id'])
            connection.execute(select(tenant_products.c.sku).where(
                tenant_products.c.organization_id == row['organization_id'],
                tenant_products.c.sku == row['sku']).with_for_update()).first()
            row = self._row(connection, identifier)
            if row['state'] != expected:
                return None
            if expected == 'PREPARED' and row['expires_at'] <= int(self.reservations.clock()):
                connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier).values(
                    state='CANCELED', version=row['version'] + 1))
                self.directory._audit(connection, actor, row['organization_id'], 'prepared_order_expired', identifier)
                return None
            connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier).values(
                state=target, version=row['version'] + 1))
            self.directory._audit(connection, actor, row['organization_id'], 'payment_' + target.lower(), identifier)
            return dict(row)

    def _review(self, identifier):
        with self.engine.begin() as connection:
            row = self._row(connection, identifier)
            if row['state'] not in {'PAID', 'CANCELED', 'REQUIRES_REVIEW'}:
                connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier,
                    tenant_orders.c.state == row['state']).values(state='REQUIRES_REVIEW', version=row['version'] + 1))
                self.directory._audit(connection, 'payment-verifier', row['organization_id'],
                                      'payment_requires_review', identifier)

    @staticmethod
    def _identifier(value):
        if not isinstance(value, str) or re.fullmatch(r'[A-Z0-9]{1,64}', value) is None:
            raise ValueError('Invalid provider identifier')
        return value

    @staticmethod
    def _amount(value, snapshot):
        if not isinstance(value, dict) or value.get('currency_code') != snapshot['currency']:
            raise ValueError('Payment currency mismatch')
        amount = value.get('value')
        if not isinstance(amount, str) or re.fullmatch(r'(0|[1-9][0-9]{0,8})\.[0-9]{2}', amount) is None:
            raise ValueError('Invalid payment amount')
        try:
            if Decimal(amount) != Decimal(snapshot['total']):
                raise ValueError('Payment amount mismatch')
        except InvalidOperation:
            raise ValueError('Invalid payment amount') from None

    def _validate(self, payload, row, *, creating=False):
        if not isinstance(payload, dict) or payload.get('intent') != 'CAPTURE':
            raise ValueError('Invalid order response')
        provider_id = self._identifier(payload.get('id'))
        if not creating and provider_id != row['provider_order_id']:
            raise ValueError('Provider order substitution')
        units = payload.get('purchase_units')
        if not isinstance(units, list) or len(units) != 1 or not isinstance(units[0], dict):
            raise ValueError('Exactly one purchase unit required')
        unit = units[0]
        if any(unit.get(field) != row['id'] for field in ('reference_id', 'custom_id', 'invoice_id')):
            raise ValueError('Invoice binding mismatch')
        if not isinstance(unit.get('payee'), dict) or unit['payee'].get('merchant_id') != row['recipient']:
            raise ValueError('Merchant recipient mismatch')
        self._amount(unit.get('amount'), row['snapshot'])
        return provider_id, unit

    @staticmethod
    def _approval_url(payload):
        links = payload.get('links', [])
        if not isinstance(links, list):
            raise ValueError('Invalid approval links')
        for link in links:
            if not isinstance(link, dict) or link.get('rel') not in {'approve', 'payer-action'}:
                continue
            href = link.get('href')
            if not isinstance(href, str) or len(href) > 2048 or any(ord(c) < 32 for c in href):
                continue
            parsed = urlsplit(href)
            if (parsed.scheme == 'https' and parsed.netloc == 'www.sandbox.paypal.com'
                    and parsed.path == '/checkoutnow' and not parsed.fragment):
                return href
        raise ValueError('Trusted sandbox approval link missing')

    def dispatch(self, actor, identifier):
        if self.gateway is None:
            raise ValueError('Sandbox payment workflow is disabled')
        row = self._claim(actor, identifier, 'PREPARED', 'CREATE_PENDING')
        if row is None:
            return self.get(actor, identifier)
        try:
            payload = self.gateway.create_order(intent='CAPTURE', request_id='create-' + row['id'], purchase_units=[{
                'reference_id': row['id'], 'custom_id': row['id'], 'invoice_id': row['id'],
                'payee': {'merchant_id': row['recipient']},
                'amount': {'value': row['snapshot']['total'], 'currency_code': row['snapshot']['currency']}}])
            provider_id, _ = self._validate(payload, row, creating=True)
            if payload.get('status') not in {'CREATED', 'PAYER_ACTION_REQUIRED', 'APPROVED'}:
                raise ValueError('Unexpected created-order state')
            approval = self._approval_url(payload)
            with self.engine.begin() as connection:
                changed = connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier,
                    tenant_orders.c.state == 'CREATE_PENDING').values(provider_order_id=provider_id,
                    approval_url=approval, state='AWAITING_APPROVAL', version=tenant_orders.c.version + 1))
                if changed.rowcount != 1:
                    raise ValueError('Order changed during creation')
        except Exception:
            # Never log provider payloads or allow a timeout to release stock.
            self._review(identifier)
        return self.get(actor, identifier)

    def _settle(self, row, payload):
        _, unit = self._validate(payload, row)
        if payload.get('status') != 'COMPLETED':
            raise ValueError('Order not completed')
        payments = unit.get('payments')
        captures = payments.get('captures') if isinstance(payments, dict) else None
        if not isinstance(captures, list) or len(captures) != 1 or not isinstance(captures[0], dict):
            raise ValueError('Exactly one verified capture required')
        capture = captures[0]
        capture_id = self._identifier(capture.get('id'))
        if capture.get('status') != 'COMPLETED' or capture.get('final_capture') is not True:
            raise ValueError('Capture is not final and completed')
        self._amount(capture.get('amount'), row['snapshot'])
        with inventory_transaction(self.engine) as connection:
            product_row = connection.execute(select(tenant_products).where(
                tenant_products.c.organization_id == row['organization_id'],
                tenant_products.c.sku == row['sku']).with_for_update()).mappings().one()
            current = self._row(connection, row['id'])
            if current['state'] == 'PAID':
                if current['capture_id'] != capture_id:
                    raise ValueError('Conflicting settlement')
                return
            if current['state'] not in RETAINED_ORDER_STATES or not current['provider_order_id']:
                raise ValueError('Invalid payment transition')
            before = product_row['stock']
            if before < current['quantity']:
                raise ValueError('Inventory requires manual reconciliation')
            after, version = before - current['quantity'], product_row['version'] + 1
            connection.execute(update(tenant_products).where(
                tenant_products.c.organization_id == current['organization_id'],
                tenant_products.c.sku == current['sku']).values(stock=after, version=version))
            connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == current['id']).values(
                state='PAID', capture_id=capture_id, approval_url=None, version=current['version'] + 1))
            MerchantCatalog._audit(connection, {'organization_id': current['organization_id'],
                'user_id': 'payment-verifier'}, current['sku'], before, after, version,
                'Verified sandbox order ' + current['id'], 'sale')
            self.directory._audit(connection, 'payment-verifier', current['organization_id'], 'payment_verified', current['id'])

    def capture(self, actor, identifier):
        if self.gateway is None:
            raise ValueError('Sandbox payment workflow is disabled')
        row = self._claim(actor, identifier, 'AWAITING_APPROVAL', 'CAPTURE_PENDING')
        if row is None:
            return self.get(actor, identifier)
        try:
            observed = self.gateway.get_order(row['provider_order_id'])
            self._validate(observed, row)
            if observed.get('status') == 'COMPLETED':
                self._settle(row, observed)
            elif observed.get('status') == 'APPROVED':
                # POST output is not settlement evidence: independently GET again.
                self.gateway.capture_order(row['provider_order_id'], request_id='capture-' + row['id'])
                self._settle(row, self.gateway.get_order(row['provider_order_id']))
            elif observed.get('status') in {'CREATED', 'PAYER_ACTION_REQUIRED'}:
                with self.engine.begin() as connection:
                    connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier,
                        tenant_orders.c.state == 'CAPTURE_PENDING').values(state='AWAITING_APPROVAL',
                        version=tenant_orders.c.version + 1))
            else:
                raise ValueError('Approval not independently verified')
        except Exception:
            self._review(identifier)
        return self.get(actor, identifier)

    def reconcile(self, actor, identifier):
        with self.engine.connect() as connection:
            row = self._row(connection, identifier)
        role = self._role(actor, row)
        if role not in {'shopper', 'owner', 'operator'}:
            raise PermissionError('Reconciliation denied')
        if row['state'] in {'PAID', 'CANCELED'}:
            return self._view(row, actor)
        if self.gateway is None or not row['provider_order_id']:
            raise ValueError('Provider reference or sandbox gateway unavailable; manual review required')
        try:
            observed = self.gateway.get_order(row['provider_order_id'])
            self._validate(observed, row)
            if observed.get('status') == 'COMPLETED':
                self._settle(row, observed)
            elif observed.get('status') not in {'CREATED', 'PAYER_ACTION_REQUIRED', 'APPROVED'}:
                raise ValueError('Unexpected provider state')
            # A normal unpaid GET is not a failure. Leave AWAITING_APPROVAL
            # usable, but never restore retry authority after an unknown capture.
            # A concurrent in-flight capture also keeps its durable ownership.
        except Exception:
            self._review(identifier)
        return self.get(actor, identifier)

    def cancel_prepared(self, actor, identifier):
        with inventory_transaction(self.engine) as connection:
            row = self._row(connection, identifier)
            if actor != row['shopper_actor']:
                raise PermissionError('Only the buyer may cancel before dispatch')
            connection.execute(select(tenant_products.c.sku).where(
                tenant_products.c.organization_id == row['organization_id'],
                tenant_products.c.sku == row['sku']).with_for_update()).first()
            row = self._row(connection, identifier)
            if row['state'] not in {'PREPARED', 'CANCELED'}:
                raise ValueError('Remote payment may exist; reconcile instead of releasing inventory')
            if row['state'] == 'PREPARED':
                connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier).values(
                    state='CANCELED', version=row['version'] + 1))
                self.directory._audit(connection, actor, row['organization_id'], 'prepared_order_canceled', identifier)
        return self.get(actor, identifier)

    def expire_prepared(self):
        """Bounded cleanup, serialized with dispatch; never touches sent orders."""
        now, count = int(self.reservations.clock()), 0
        with self.engine.connect() as connection:
            candidates = connection.execute(select(tenant_orders.c.id).where(
                tenant_orders.c.provider == 'paypal_sandbox',
                tenant_orders.c.state == 'PREPARED', tenant_orders.c.expires_at <= now)
                .order_by(tenant_orders.c.expires_at, tenant_orders.c.id).limit(1000)).scalars().all()
        for identifier in candidates:
            with inventory_transaction(self.engine) as connection:
                row = self._row(connection, identifier)
                connection.execute(select(tenant_products.c.sku).where(
                    tenant_products.c.organization_id == row['organization_id'],
                    tenant_products.c.sku == row['sku']).with_for_update()).first()
                changed = connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier,
                    tenant_orders.c.state == 'PREPARED', tenant_orders.c.expires_at <= now).values(
                    state='CANCELED', version=tenant_orders.c.version + 1))
                if changed.rowcount == 1:
                    self.directory._audit(connection, 'system-expiry', row['organization_id'],
                                          'prepared_order_expired', identifier)
                    count += 1
        return count

    def fulfill(self, actor, identifier, state, version, reason):
        if (type(version) is not int or version < 1 or not isinstance(state, str)
                or not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 500):
            raise ValueError('State, version and non-sensitive fulfillment note required')
        with inventory_transaction(self.engine) as connection:
            row = self._row(connection, identifier)
            role = self._role(actor, row)
            if state not in self._allowed(role, row):
                raise PermissionError('Fulfillment transition denied')
            changed = connection.execute(update(tenant_orders).where(tenant_orders.c.provider == 'paypal_sandbox', tenant_orders.c.id == identifier,
                tenant_orders.c.version == version, tenant_orders.c.state == 'PAID',
                tenant_orders.c.fulfillment_state == row['fulfillment_state']).values(
                fulfillment_state=state, version=version + 1))
            if changed.rowcount != 1:
                raise ValueError('Order changed; reload')
            self.directory._audit(connection, actor, row['organization_id'], 'goods_' + state.lower(),
                                  identifier + ': ' + reason.strip()[:465])
        return self.get(actor, identifier)
