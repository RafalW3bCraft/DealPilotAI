"""Merchant-bound quotes and explicit, expiring UNPAID stock holds.

This module never dispatches a payment, consumes stock or grants fulfillment.
Do not attach a payment rail until its authority/reconciliation lifecycle is
implemented: an ambiguous payment must not use this unpaid expiry policy.
"""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
import hashlib
import json
import re
from time import time
from uuid import uuid4

from sqlalchemy import (BigInteger, CheckConstraint, Column, ForeignKey, ForeignKeyConstraint,
    Index, JSON, MetaData, String, Table, UniqueConstraint, func, insert, or_, select, update)
from sqlalchemy.exc import IntegrityError

from commerce.merchant_accounts import organizations
from commerce.merchant_catalog import MerchantCatalog, tenant_products
from commerce.schemas import format_money

metadata = MetaData()
goods_quotes = Table(
    'tenant_goods_quotes', metadata,
    Column('id', String(32), primary_key=True),
    Column('organization_id', String(64), ForeignKey(organizations.c.id), nullable=False),
    Column('shopper_actor', String(64), nullable=False),
    Column('request_key', String(128), nullable=False),
    Column('input_hash', String(64), nullable=False),
    Column('snapshot', JSON, nullable=False),
    Column('created_at', BigInteger, nullable=False),
    Column('expires_at', BigInteger, nullable=False),
    Column('state', String(16), nullable=False),
    UniqueConstraint('shopper_actor', 'request_key'),
    UniqueConstraint('id', 'organization_id', 'shopper_actor'),
    CheckConstraint("state IN ('QUOTED','CANCELED')"),
    CheckConstraint('expires_at > created_at'),
)
inventory_holds = Table(
    'tenant_inventory_holds', metadata,
    Column('quote_id', String(32), primary_key=True),
    Column('organization_id', String(64), nullable=False),
    Column('shopper_actor', String(64), nullable=False),
    Column('sku', String(64), nullable=False),
    Column('quantity', BigInteger, nullable=False),
    Column('expires_at', BigInteger, nullable=False),
    Column('state', String(16), nullable=False),
    ForeignKeyConstraint(['quote_id', 'organization_id', 'shopper_actor'],
                         [goods_quotes.c.id, goods_quotes.c.organization_id, goods_quotes.c.shopper_actor]),
    ForeignKeyConstraint(['organization_id', 'sku'],
                         [tenant_products.c.organization_id, tenant_products.c.sku]),
    CheckConstraint('quantity BETWEEN 1 AND 10'),
    CheckConstraint("state IN ('HELD','CANCELED','EXPIRED')"),
)
Index('ix_tenant_hold_availability', inventory_holds.c.organization_id, inventory_holds.c.sku,
      inventory_holds.c.state, inventory_holds.c.expires_at)
Index('uq_active_tenant_hold', inventory_holds.c.shopper_actor, inventory_holds.c.organization_id,
      inventory_holds.c.sku, unique=True, sqlite_where=inventory_holds.c.state == 'HELD',
      postgresql_where=inventory_holds.c.state == 'HELD')

# Orders replace an unpaid hold atomically. Pending/ambiguous orders retain stock
# without consulting the original quote expiry. No provider payload is stored.
RETAINED_ORDER_STATES = ('PREPARED', 'CREATE_PENDING', 'AWAITING_APPROVAL', 'CAPTURE_PENDING', 'REQUIRES_REVIEW')
tenant_orders = Table(
    'tenant_goods_orders', metadata,
    Column('id', String(32), primary_key=True),
    Column('quote_id', String(32), nullable=False, unique=True),
    Column('organization_id', String(64), nullable=False),
    Column('shopper_actor', String(64), nullable=False),
    Column('sku', String(64), nullable=False),
    Column('quantity', BigInteger, nullable=False),
    Column('snapshot', JSON, nullable=False),
    Column('recipient', String(42), nullable=False),
    Column('provider', String(32), nullable=False),
    Column('provider_order_id', String(64), unique=True),
    Column('capture_id', String(64), unique=True),
    Column('approval_url', String(2048)),
    Column('state', String(24), nullable=False),
    Column('fulfillment_state', String(24), nullable=False),
    Column('version', BigInteger, nullable=False),
    Column('created_at', BigInteger, nullable=False),
    Column('expires_at', BigInteger, nullable=False),
    ForeignKeyConstraint(['quote_id', 'organization_id', 'shopper_actor'],
                         [goods_quotes.c.id, goods_quotes.c.organization_id, goods_quotes.c.shopper_actor]),
    ForeignKeyConstraint(['organization_id', 'sku'],
                         [tenant_products.c.organization_id, tenant_products.c.sku]),
    CheckConstraint('quantity BETWEEN 1 AND 10'),
    CheckConstraint("provider IN ('paypal_sandbox','qday_testnet')"),
    CheckConstraint("(provider = 'paypal_sandbox' AND length(recipient) = 13) OR "
                    "(provider = 'qday_testnet' AND length(recipient) = 42 AND approval_url IS NULL "
                    "AND state IN ('PREPARED','CAPTURE_PENDING','REQUIRES_REVIEW','PAID','CANCELED'))"),
    CheckConstraint("state IN ('PREPARED','CREATE_PENDING','AWAITING_APPROVAL','CAPTURE_PENDING','REQUIRES_REVIEW','PAID','CANCELED')"),
    CheckConstraint("fulfillment_state IN ('UNFULFILLED','PROCESSING','READY','DELIVERED','COMPLETED')"),
    CheckConstraint("state = 'PAID' OR fulfillment_state = 'UNFULFILLED'"),
    CheckConstraint("state != 'PAID' OR (capture_id IS NOT NULL AND provider_order_id IS NOT NULL)"),
    CheckConstraint('version > 0'),
    CheckConstraint('expires_at > created_at'),
)
Index('ix_tenant_order_stock', tenant_orders.c.organization_id, tenant_orders.c.sku, tenant_orders.c.state)


@contextmanager
def inventory_transaction(engine):
    """Serialize SQLite writers; PostgreSQL callers lock the relevant product."""
    with engine.begin() as connection:
        if engine.dialect.name == 'sqlite':
            connection.exec_driver_sql('BEGIN IMMEDIATE')
        yield connection


def retained_order_condition(now):
    """Unsent orders expire; once dispatched, uncertainty cannot release stock."""
    return or_(tenant_orders.c.state.in_(RETAINED_ORDER_STATES[1:]),
               (tenant_orders.c.state == 'PREPARED') & (tenant_orders.c.expires_at > now))


def held_quantity(connection, organization, sku, *, now=None):
    now = int(time()) if now is None else now
    unpaid = connection.execute(select(func.coalesce(func.sum(inventory_holds.c.quantity), 0)).where(
        inventory_holds.c.organization_id == organization, inventory_holds.c.sku == sku,
        inventory_holds.c.state == 'HELD', inventory_holds.c.expires_at > now,
    )).scalar_one()
    retained = connection.execute(select(func.coalesce(func.sum(tenant_orders.c.quantity), 0)).where(
        tenant_orders.c.organization_id == organization, tenant_orders.c.sku == sku,
        retained_order_condition(now))).scalar_one()
    return unpaid + retained


class TenantReservations:
    TTL_SECONDS = 600

    def __init__(self, directory, *, clock=None, max_total=Decimal('500.00')):
        self.directory, self.engine = directory, directory.engine
        self.clock = clock or time
        if isinstance(max_total, bool) or not isinstance(max_total, (str, int, Decimal)):
            raise ValueError('Invalid quote limit')
        self.max_total = Decimal(max_total)
        if not self.max_total.is_finite() or not 0 < self.max_total <= Decimal('1000000'):
            raise ValueError('Invalid quote limit')
        if not directory.schema_managed:
            metadata.create_all(self.engine)

    @staticmethod
    def _actor(actor):
        if not isinstance(actor, str) or re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', actor) is None:
            raise ValueError('Invalid verified actor')
        return actor

    @staticmethod
    def _store(connection, *, slug=None, organization=None):
        from commerce.merchant_directory import storefronts
        condition = storefronts.c.slug == slug if slug is not None else storefronts.c.organization_id == organization
        store = connection.execute(select(storefronts).where(
            condition, storefronts.c.status == 'approved').with_for_update()).mappings().first()
        if store is None:
            raise ValueError('Merchant unavailable')
        return store

    @staticmethod
    def _product(connection, organization, sku):
        row = connection.execute(select(tenant_products).where(
            tenant_products.c.organization_id == organization, tenant_products.c.sku == sku,
        ).with_for_update()).mappings().first()
        if row is None:
            raise ValueError('Product unavailable')
        product = MerchantCatalog._product(row)
        if not product.active or product.offering_type != 'physical':
            raise ValueError('Physical product unavailable')
        return product

    @staticmethod
    def _row(connection, identifier):
        if not isinstance(identifier, str) or re.fullmatch(r'[a-f0-9]{32}', identifier) is None:
            raise ValueError('Invalid quote identifier')
        row = connection.execute(select(goods_quotes).where(goods_quotes.c.id == identifier)).mappings().first()
        if row is None:
            raise PermissionError('Quote unavailable')
        return row

    def _authorize(self, actor, row, *, write=False):
        actor = self._actor(actor)
        if actor == row['shopper_actor']:
            return
        identity = self.directory.identity(actor, row['organization_id'])
        if write and identity['role'] not in {'owner', 'operator'}:
            raise PermissionError('Write access denied')

    def _view(self, connection, row, actor):
        order = connection.execute(select(tenant_orders.c.id, tenant_orders.c.state, tenant_orders.c.expires_at, tenant_orders.c.provider).where(
            tenant_orders.c.quote_id == row['id'])).mappings().first()
        payment = ('EXPIRED' if order and order['state'] == 'PREPARED'
                   and order['expires_at'] <= int(self.clock()) else order['state'] if order else 'UNPAID')
        hold = connection.execute(select(inventory_holds).where(
            inventory_holds.c.quote_id == row['id'])).mappings().first()
        state = hold['state'] if hold else row['state']
        if state not in {'CANCELED', 'EXPIRED'} and row['expires_at'] <= int(self.clock()):
            state = 'EXPIRED'
        buyer = actor == row['shopper_actor']
        can_cancel = buyer or self.directory.identity(actor, row['organization_id'])['role'] in {'owner', 'operator'}
        return {'id': row['id'], 'organization_id': row['organization_id'], **row['snapshot'],
                'expires_at': row['expires_at'], 'status': 'ORDERED' if order else state,
                'order_id': order['id'] if order else None,
                'payment_status': payment,
                'payment_provider': order['provider'] if order else None,
                'can_prepare': buyer and state == 'HELD' and order is None,
                'can_reserve': buyer and state == 'QUOTED' and order is None,
                'can_cancel': can_cancel and state in {'QUOTED', 'HELD'} and order is None}

    def _expire_rows(self, connection, condition, now):
        rows = connection.execute(select(inventory_holds).where(condition,
            inventory_holds.c.state == 'HELD', inventory_holds.c.expires_at <= now)
            .order_by(inventory_holds.c.expires_at, inventory_holds.c.quote_id)
            .limit(1000).with_for_update(skip_locked=True)).mappings().all()
        for row in rows:
            connection.execute(update(inventory_holds).where(
                inventory_holds.c.quote_id == row['quote_id']).values(state='EXPIRED'))
            self.directory._audit(connection, 'system-expiry', row['organization_id'],
                                  'inventory_expired', row['quote_id'])
        return len(rows)

    def quote(self, actor, slug, sku, quantity, key):
        actor = self._actor(actor)
        if (not isinstance(slug, str) or not 1 <= len(slug) <= 64
                or not isinstance(sku, str) or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', sku) is None
                or type(quantity) is not int or not 1 <= quantity <= 10
                or not isinstance(key, str) or re.fullmatch(r'[A-Za-z0-9._-]{1,128}', key) is None):
            raise ValueError('Valid product, quantity and request key required')
        digest = hashlib.sha256(json.dumps([slug, sku, quantity]).encode()).hexdigest()
        try:
            with inventory_transaction(self.engine) as connection:
                store = self._store(connection, slug=slug)
                existing = connection.execute(select(goods_quotes).where(
                    goods_quotes.c.shopper_actor == actor, goods_quotes.c.request_key == key,
                )).mappings().first()
                if existing is not None:
                    if existing['input_hash'] != digest:
                        raise ValueError('Request key reused with different inputs')
                    return self._view(connection, existing, actor)
                organization = store['organization_id']
                product = self._product(connection, organization, sku)
                now = int(self.clock())
                if product.stock - held_quantity(connection, organization, sku, now=now) < quantity:
                    raise ValueError('Insufficient available inventory')
                total = product.price * quantity
                if total > self.max_total:
                    raise ValueError('Quote exceeds configured limit')
                row = dict(id=uuid4().hex, organization_id=organization, shopper_actor=actor,
                    request_key=key, input_hash=digest, created_at=now, expires_at=now + self.TTL_SECONDS,
                    state='QUOTED', snapshot={'sku': sku, 'title': product.title,
                    'unit_price': format_money(product.price), 'quantity': quantity,
                    'total': format_money(total), 'currency': product.currency, 'product_version': product.version})
                connection.execute(insert(goods_quotes).values(**row))
                self.directory._audit(connection, actor, organization, 'goods_quoted', row['id'])
                return self._view(connection, row, actor)
        except IntegrityError:
            # Same buyer/key may race across stores. Never replace its original binding.
            with self.engine.connect() as connection:
                existing = connection.execute(select(goods_quotes).where(
                    goods_quotes.c.shopper_actor == actor, goods_quotes.c.request_key == key)).mappings().first()
                if existing is None or existing['input_hash'] != digest:
                    raise ValueError('Quote request conflict') from None
                return self._view(connection, existing, actor)

    def get(self, actor, identifier):
        with self.engine.connect() as connection:
            row = self._row(connection, identifier)
            self._authorize(actor, row)
            return self._view(connection, row, actor)

    def reserve(self, actor, identifier):
        actor = self._actor(actor)
        try:
            with inventory_transaction(self.engine) as connection:
                row = self._row(connection, identifier)
                if actor != row['shopper_actor']:
                    raise PermissionError('Only the quoted buyer may approve a hold')
                self._store(connection, organization=row['organization_id'])
                snapshot = row['snapshot']
                product = self._product(connection, row['organization_id'], snapshot['sku'])
                # Cancellation may have committed while this request waited for the product lock.
                row = self._row(connection, identifier)
                now = int(self.clock())
                if row['state'] != 'QUOTED' or row['expires_at'] <= now:
                    raise ValueError('Quote expired or canceled')
                existing = connection.execute(select(inventory_holds).where(
                    inventory_holds.c.quote_id == identifier)).mappings().first()
                if existing is not None:
                    if existing['state'] != 'HELD':
                        raise ValueError('Hold cannot be reopened')
                    return self._view(connection, row, actor)
                retained = connection.execute(select(tenant_orders.c.id).where(
                    tenant_orders.c.shopper_actor == actor, tenant_orders.c.organization_id == row['organization_id'],
                    tenant_orders.c.sku == product.sku, retained_order_condition(now))).first()
                if retained is not None:
                    raise ValueError('An order already retains inventory for this buyer and product')
                if (product.version != snapshot['product_version']
                        or format_money(product.price) != snapshot['unit_price']
                        or product.currency != snapshot['currency']):
                    raise ValueError('Catalog changed; request a new quote')
                if product.stock - held_quantity(connection, row['organization_id'], product.sku, now=now) < snapshot['quantity']:
                    raise ValueError('Insufficient available inventory')
                self._expire_rows(connection, (inventory_holds.c.organization_id == row['organization_id'])
                    & (inventory_holds.c.sku == product.sku), now)
                connection.execute(insert(inventory_holds).values(quote_id=identifier,
                    organization_id=row['organization_id'], shopper_actor=actor, sku=product.sku,
                    quantity=snapshot['quantity'], expires_at=row['expires_at'], state='HELD'))
                self.directory._audit(connection, actor, row['organization_id'], 'inventory_held', identifier)
                return self._view(connection, row, actor)
        except IntegrityError:
            raise ValueError('An active hold already exists for this buyer and product') from None

    def cancel(self, actor, identifier):
        with inventory_transaction(self.engine) as connection:
            row = self._row(connection, identifier)
            self._authorize(actor, row, write=True)
            # Same lock as reserve/stock adjustment; quote state is re-read after waiting.
            connection.execute(select(tenant_products).where(
                tenant_products.c.organization_id == row['organization_id'],
                tenant_products.c.sku == row['snapshot']['sku']).with_for_update()).first()
            row = self._row(connection, identifier)
            if connection.execute(select(tenant_orders.c.id).where(tenant_orders.c.quote_id == identifier)).first():
                raise ValueError('This hold was converted to an order; use the order workflow')
            if row['state'] != 'CANCELED':
                connection.execute(update(goods_quotes).where(goods_quotes.c.id == identifier).values(state='CANCELED'))
                connection.execute(update(inventory_holds).where(inventory_holds.c.quote_id == identifier,
                    inventory_holds.c.state == 'HELD').values(state='CANCELED'))
                self.directory._audit(connection, actor, row['organization_id'], 'inventory_canceled', identifier)
            return self._view(connection, self._row(connection, identifier), actor)

    def expire(self):
        with inventory_transaction(self.engine) as connection:
            return self._expire_rows(connection, inventory_holds.c.quote_id.is_not(None), int(self.clock()))

    def list_for(self, actor):
        actor = self._actor(actor)
        orgs = [m['organization_id'] for m in self.directory.memberships(actor)
                if m['status'] not in {'rejected', 'suspended'}]
        with self.engine.connect() as connection:
            rows = connection.execute(select(goods_quotes).where(
                (goods_quotes.c.shopper_actor == actor) | goods_quotes.c.organization_id.in_(orgs))
                .order_by(goods_quotes.c.created_at.desc(), goods_quotes.c.id).limit(100)).mappings().all()
            return [self._view(connection, row, actor) for row in rows]
