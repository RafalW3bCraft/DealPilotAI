"""Manual service fulfillment, explicitly independent from payment settlement."""
import hashlib
import json
from uuid import uuid4

from sqlalchemy import BigInteger, CheckConstraint, Column, JSON, MetaData, String, Table, UniqueConstraint, insert, select, update
from sqlalchemy.exc import IntegrityError

from commerce.merchant_directory import _actor

metadata = MetaData()
service_requests = Table(
    'service_requests', metadata,
    Column('id', String(32), primary_key=True),
    Column('shopper_actor', String(64), nullable=False),
    Column('organization_id', String(64), nullable=False, index=True),
    Column('request_key', String(128), nullable=False),
    Column('input_hash', String(64), nullable=False),
    Column('snapshot', JSON, nullable=False),
    Column('state', String(24), nullable=False),
    Column('payment_status', String(16), nullable=False),
    Column('version', BigInteger, nullable=False),
    UniqueConstraint('shopper_actor', 'request_key'),
    CheckConstraint("state IN ('requested','accepted','in_progress','delivered','completed','rejected','canceled')"),
    CheckConstraint("payment_status = 'UNPAID'"),
)


class ServiceRequests:
    def __init__(self, directory, *, create_schema=True):
        self.directory = directory
        self.engine = directory.engine
        if create_schema:
            metadata.create_all(self.engine)

    @staticmethod
    def _view(row):
        return {**row['snapshot'], 'id': row['id'], 'organization_id': row['organization_id'],
                'state': row['state'], 'payment_status': row['payment_status'], 'version': row['version']}

    def _row(self, identifier):
        if not isinstance(identifier, str) or len(identifier) != 32:
            raise PermissionError('Request unavailable')
        with self.engine.connect() as connection:
            row = connection.execute(select(service_requests).where(
                service_requests.c.id == identifier)).mappings().first()
        if row is None:
            raise PermissionError('Request unavailable')
        return row

    def _role(self, actor, row):
        if row['shopper_actor'] == _actor(actor):
            return 'shopper'
        return self.directory.identity(actor, row['organization_id'])['role']

    def get(self, actor, identifier):
        row = self._row(identifier)
        role = self._role(actor, row)
        return {**self._view(row), 'allowed_states': sorted(self._allowed(role, row['state']))}

    @staticmethod
    def _allowed(role, state):
        shopper = {'requested': {'canceled'}, 'accepted': {'canceled'}, 'delivered': {'completed'}}
        merchant = {'requested': {'accepted', 'rejected'}, 'accepted': {'in_progress', 'canceled'},
                    'in_progress': {'delivered'}}
        permitted = shopper if role == 'shopper' else merchant if role in {'owner', 'operator'} else {}
        return permitted.get(state, set())

    def list_for(self, actor):
        actor = _actor(actor)
        organizations = [m['organization_id'] for m in self.directory.memberships(actor)
                         if m['status'] not in {'suspended', 'rejected'}]
        with self.engine.connect() as connection:
            rows = connection.execute(select(service_requests).where(
                (service_requests.c.shopper_actor == actor)
                | service_requests.c.organization_id.in_(organizations))
                .order_by(service_requests.c.id).limit(100)).mappings().all()
        return [{**self._view(row), 'allowed_states': sorted(self._allowed(self._role(actor, row), row['state']))}
                for row in rows]

    def create(self, actor, slug, sku, key, requirements):
        actor = _actor(actor)
        if (not isinstance(key, str) or not 1 <= len(key) <= 128 or not key.isascii()
                or not isinstance(requirements, str) or not 1 <= len(requirements.strip()) <= 2000
                or not isinstance(sku, str) or not isinstance(slug, str)):
            raise ValueError('Request key and requirements are required')
        digest = hashlib.sha256(json.dumps([slug, sku, requirements.strip()]).encode()).hexdigest()
        def previous():
            with self.engine.connect() as connection:
                return connection.execute(select(service_requests).where(
                    service_requests.c.shopper_actor == actor, service_requests.c.request_key == key)).mappings().first()
        existing = previous()
        if existing is not None:
            if existing['input_hash'] != digest:
                raise ValueError('Request key already used for different input')
            return self._view(existing)
        store = next((s for s in self.directory.stores() if s['slug'] == slug), None)
        product = next((p for p in self.directory.published_products(slug) if p.sku == sku), None)
        if store is None or product is None or product.offering_type != 'service' or not product.available:
            raise ValueError('Service unavailable')
        snapshot = {'sku': sku, 'title': product.title, 'price': str(product.price),
                    'currency': product.currency, 'product_version': product.version,
                    'service_scope': product.service_scope, 'delivery_terms': product.delivery_terms,
                    'requirements': requirements.strip()}
        row = dict(id=uuid4().hex, shopper_actor=actor, organization_id=store['organization_id'],
                   request_key=key, input_hash=digest, snapshot=snapshot,
                   state='requested', payment_status='UNPAID', version=1)
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(service_requests).values(**row))
                self.directory._audit(connection, actor, store['organization_id'], 'service_requested', row['id'])
        except IntegrityError:
            existing = previous()
            if existing is None or existing['input_hash'] != digest:
                raise ValueError('Request conflict') from None
            return self._view(existing)
        return self._view(row)

    def transition(self, actor, identifier, state, version):
        row = self._row(identifier)
        role = self._role(actor, row)
        if type(version) is not int or version < 1 or not isinstance(state, str):
            raise ValueError('State and version required')
        if state not in self._allowed(role, row['state']):
            raise PermissionError('Transition not allowed')
        with self.engine.begin() as connection:
            changed = connection.execute(update(service_requests).where(
                service_requests.c.id == identifier, service_requests.c.version == version,
                service_requests.c.state == row['state'],
            ).values(state=state, version=version + 1))
            if changed.rowcount != 1:
                raise ValueError('Request changed; reload')
            self.directory._audit(connection, actor, row['organization_id'], 'service_' + state, identifier)
        return self.get(actor, identifier)
