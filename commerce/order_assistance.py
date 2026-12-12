"""Private deterministic account tools. No model, payment or wallet dispatch."""
from __future__ import annotations

import hashlib
import json
import re

from sqlalchemy import select

from commerce.merchant_directory import _actor
from commerce.service_requests import service_requests
from commerce.tenant_reservations import goods_quotes, tenant_orders

_IDENTIFIER = re.compile(r'[a-f0-9]{32}')
_KEY = re.compile(r'[A-Za-z0-9_-]{1,64}')
_PATHS = {'goods': '/goods-orders/', 'qday': '/qday/orders/',
          'service': '/service-requests', 'reservation': '/reservations/'}
_RAILS = {'goods': 'paypal_sandbox', 'qday': 'qday_testnet'}


class MerchantSupportUnavailable(ValueError):
    """A historical merchant cannot currently accept a new conversation."""


class OrderAssistance:
    def __init__(self, reservations, goods, services, support, *, qday=None):
        self.reservations, self.goods = reservations, goods
        self.services, self.support, self.qday = services, support, qday
        self.directory = reservations.directory
        self.engine = self.directory.engine

    @staticmethod
    def _table(kind):
        if not isinstance(kind, str) or kind not in _PATHS:
            raise ValueError('Unsupported record type')
        return service_requests if kind == 'service' else goods_quotes if kind == 'reservation' else tenant_orders

    def _owned(self, actor, kind, identifier):
        actor = _actor(actor)
        table = self._table(kind)
        if not isinstance(identifier, str) or not _IDENTIFIER.fullmatch(identifier):
            raise PermissionError('Record unavailable')
        conditions = [table.c.id == identifier, table.c.shopper_actor == actor]
        if kind in _RAILS:
            conditions.append(table.c.provider == _RAILS[kind])
        with self.engine.connect() as connection:
            row = connection.execute(select(table).where(*conditions)).mappings().first()
        if row is None:
            # Merchant/owner access to an order does not make it their purchase.
            raise PermissionError('Record unavailable')
        return row

    def status(self, actor, kind, identifier):
        row = self._owned(actor, kind, identifier)
        service = {'goods': self.goods, 'qday': self.qday,
                   'service': self.services, 'reservation': self.reservations}[kind]
        if service is None:
            raise ValueError('This payment workflow is unavailable; contact merchant support')
        value = service.get(actor, identifier)
        state = value.get('state', value.get('status', value['payment_status']))
        version = value.get('version')
        facts = dict(id=identifier, kind=kind, title=row['snapshot'].get('title', 'Merchant offering'),
                     state=state, payment_status=value['payment_status'],
                     fulfillment_state=value.get('fulfillment_state'), version=version,
                     currency=value.get('currency', value.get('catalog_currency')),
                     total=value.get('total', value.get('price', value.get('catalog_total'))))
        if kind == 'qday':
            facts.update(amount_atomic=value['amount_atomic'], asset_decimals=value['asset_decimals'],
                         chain_id=value['chain_id'])
        can_cancel = ('canceled' in value.get('allowed_states', []) if kind == 'service'
                      else value['payment_status'] == 'PREPARED' and value['requires_buyer_consent']
                      if kind == 'qday' else bool(value.get('can_cancel')))
        paid = kind in _RAILS and value['payment_status'] == 'PAID'
        return dict(mode='verified_account_tools', ai_provider_used=False, facts=facts,
                    url=_PATHS[kind] + (identifier if kind != 'service' else ''),
                    can_cancel=can_cancel, can_refund_request=paid,
                    can_return_request=paid and value.get('fulfillment_state') in {'DELIVERED', 'COMPLETED'},
                    fresh_chain_check=False,
                    message='Stored account status. Review the order page for payment verification and buyer approval.')

    def overview(self, actor):
        actor = _actor(actor)
        records = []
        for kind in _PATHS:
            if kind == 'qday' and self.qday is None:
                continue
            table = self._table(kind)
            conditions = [table.c.shopper_actor == actor]
            if kind in _RAILS:
                conditions.append(table.c.provider == _RAILS[kind])
            with self.engine.connect() as connection:
                identifiers = connection.execute(select(table.c.id).where(*conditions)
                    .order_by(table.c.id.desc()).limit(20)).scalars().all()
            for identifier in identifiers:
                result = self.status(actor, kind, identifier)
                records.append({**result['facts'], 'url': result['url']})
        return dict(mode='verified_account_tools', ai_provider_used=False,
                    records=records, message='Your purchases, stock holds and service requests (up to 20 of each). Private account data is not sent to AI.')

    def cancel(self, actor, kind, identifier, consent, expected_state, version):
        if consent is not True or not isinstance(expected_state, str):
            raise ValueError('Explicit cancellation confirmation required')
        current = self.status(actor, kind, identifier)
        facts = current['facts']
        if kind != 'reservation' and (type(version) is not int or version < 1):
            raise ValueError('Current record version required')
        if kind == 'reservation' and version is not None:
            raise ValueError('Reservation version must be null')
        if facts['state'] in {'CANCELED', 'canceled'}:
            current['message'] = 'Cancellation recorded. No payment or refund was executed.'
            return current
        if facts['state'] != expected_state or facts['version'] != version or not current['can_cancel']:
            raise ValueError('Cancellation unavailable or record changed; review its current state')
        if kind == 'service':
            self.services.transition(actor, identifier, 'canceled', version)
        elif kind == 'reservation':
            self.reservations.cancel(actor, identifier)
        else:
            (self.goods if kind == 'goods' else self.qday).cancel_prepared(actor, identifier)
        result = self.status(actor, kind, identifier)
        result['message'] = 'Cancellation recorded. No payment or refund was executed.'
        return result

    def request_support(self, actor, kind, identifier, request_type, reason, request_key, consent):
        if (consent is not True or not isinstance(request_type, str) or request_type not in {'return', 'refund'}
                or not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 2000
                or not isinstance(request_key, str) or not _KEY.fullmatch(request_key)):
            raise ValueError('Explicit request type, reason, stable key and consent required')
        # Resolve and recheck authority through the original domain, never client text.
        current = self.status(actor, kind, identifier)
        if not current['can_' + request_type + '_request']:
            raise ValueError('This request is unavailable for the current order state')
        row = self._owned(actor, kind, identifier)
        store = next((s for s in self.directory.stores()
                      if s['organization_id'] == row['organization_id']), None)
        if store is None:
            raise MerchantSupportUnavailable('Merchant support is currently unavailable; contact the platform operator')
        digest = hashlib.sha256(json.dumps([actor, kind, identifier, request_type, request_key]).encode()).hexdigest()
        # Existing durable uniqueness and payload-conflict checks make retries safe
        # even if opening succeeded but the message response was interrupted.
        conversation = self.support.open(actor, store['slug'], 'assist-' + digest)
        text = (f'{request_type.title()} review request for {kind} order {identifier}.\n'
                'Request only: no refund, transfer or fulfillment change has been executed.\n'
                + reason.strip())
        result = self.support.send(actor, conversation['id'], 'assist-' + digest, text)
        return dict(request_status='REQUESTED', refund_executed=False, payment_changed=False,
                    conversation_url='/messenger?conversation=' + conversation['id'], message_id=result['id'])
