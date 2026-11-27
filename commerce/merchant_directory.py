"""Approval and membership for principals already verified by the identity layer.

Actor IDs are not credentials. Public callers must derive them from a verified
server session. No email matching, browser-supplied roles, or self-approval.
"""
from __future__ import annotations

import re
import time
from uuid import uuid4

from sqlalchemy import BigInteger, CheckConstraint, Column, ForeignKey, MetaData, String, Table, create_engine, event, insert, select, update
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from commerce.merchant_accounts import metadata as legacy_metadata, organizations, users, memberships
from commerce.merchant_catalog import metadata as catalog_metadata, tenant_products
from commerce.schemas import CatalogProduct

metadata = MetaData()
storefronts = Table(
    'merchant_storefronts', metadata,
    Column('organization_id', String(64), ForeignKey(organizations.c.id), primary_key=True),
    Column('slug', String(64), nullable=False, unique=True),
    Column('status', String(16), nullable=False),
    Column('version', BigInteger, nullable=False),
    CheckConstraint("status IN ('pending','approved','rejected','suspended')"),
)
platform_memberships = Table(
    'platform_memberships', metadata,
    Column('actor_id', String(64), primary_key=True),
    Column('organization_id', String(64), ForeignKey(organizations.c.id), primary_key=True),
    Column('role', String(16), nullable=False),
    CheckConstraint("role IN ('owner','operator','viewer')"),
)
platform_roles = Table(
    'platform_roles', metadata,
    Column('slot', String(32), primary_key=True),
    Column('actor_id', String(64), nullable=False, unique=True),
)
legacy_links = Table(
    'merchant_identity_links', metadata,
    Column('legacy_user_id', String(64), ForeignKey(users.c.id), primary_key=True),
    Column('actor_id', String(64), nullable=False, unique=True),
)
platform_audit = Table(
    'platform_audit_events', metadata,
    Column('id', String(32), primary_key=True),
    Column('actor_id', String(64), nullable=False),
    Column('organization_id', String(64)),
    Column('operation', String(48), nullable=False),
    Column('reason', String(500), nullable=False),
    Column('created_at', BigInteger, nullable=False),
)


def _actor(actor):
    if not isinstance(actor, str) or re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', actor) is None:
        raise ValueError('Invalid verified actor')
    return actor


class MerchantDirectory:
    def __init__(self, db_url, *, create_schema=True):
        self.schema_managed = not create_schema
        url = make_url(db_url)
        if url.get_backend_name() not in {'sqlite', 'postgresql'}:
            raise ValueError('Unsupported database')
        if url.get_backend_name() == 'sqlite' and (
            not url.database or ':memory:' in url.database or url.query.get('mode') == 'memory'
        ):
            raise ValueError('A durable database is required')
        options = {'connect_args': {'timeout': 30}} if url.get_backend_name() == 'sqlite' else {}
        self.engine = create_engine(url, hide_parameters=True, **options)
        if url.get_backend_name() == 'sqlite':
            @event.listens_for(self.engine, 'connect')
            def foreign_keys(connection, _):
                connection.execute('PRAGMA foreign_keys=ON')
        if create_schema:
            legacy_metadata.create_all(self.engine)
            catalog_metadata.create_all(self.engine)
            metadata.create_all(self.engine)
            from commerce.tenant_reservations import metadata as reservation_metadata
            reservation_metadata.create_all(self.engine)

    def close(self):
        self.engine.dispose()

    @staticmethod
    def _audit(connection, actor, organization, operation, reason):
        connection.execute(insert(platform_audit).values(
            id=uuid4().hex, actor_id=actor, organization_id=organization,
            operation=operation, reason=reason, created_at=int(time.time())))

    def bootstrap_platform_owner(self, actor):
        """Internal CLI only, after verifying the intended Firebase UID."""
        actor = _actor(actor)
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(platform_roles).values(slot='platform_owner', actor_id=actor))
                self._audit(connection, actor, None, 'platform_owner_bootstrap', 'Internal owner bootstrap')
        except IntegrityError:
            raise ValueError('Platform owner already configured') from None

    def link_legacy_member(self, actor, legacy_user_id, organization, slug):
        """Internal operator CLI only; verify the exact Firebase UID first.

        Preserve the old account and grant only its explicitly selected stored
        organization role. Email similarity is never used as linking evidence.
        """
        actor = _actor(actor)
        if not isinstance(slug, str) or re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) is None or not 3 <= len(slug) <= 64:
            raise ValueError('Invalid store slug')
        try:
            with self.engine.begin() as connection:
                role = connection.execute(select(memberships.c.role).where(
                    memberships.c.user_id == legacy_user_id,
                    memberships.c.organization_id == organization)).scalar_one_or_none()
                if role not in {'owner', 'operator', 'viewer'}:
                    raise ValueError('Exact legacy membership not found')
                linked = connection.execute(select(legacy_links.c.actor_id).where(
                    legacy_links.c.legacy_user_id == legacy_user_id)).scalar_one_or_none()
                if linked is not None and linked != actor:
                    raise ValueError('Legacy account already linked to another verified identity')
                if linked is None:
                    connection.execute(insert(legacy_links).values(legacy_user_id=legacy_user_id, actor_id=actor))
                profile = connection.execute(select(storefronts).where(
                    storefronts.c.organization_id == organization)).mappings().first()
                if profile is None:
                    connection.execute(insert(storefronts).values(organization_id=organization,
                        slug=slug, status='pending', version=1))
                elif profile['slug'] != slug:
                    raise ValueError('Existing storefront slug differs')
                current_role = connection.execute(select(platform_memberships.c.role).where(
                    platform_memberships.c.actor_id == actor,
                    platform_memberships.c.organization_id == organization)).scalar_one_or_none()
                if current_role is None:
                    connection.execute(insert(platform_memberships).values(
                        actor_id=actor, organization_id=organization, role=role))
                elif current_role != role:
                    raise ValueError('Conflicting existing role requires operator review')
                self._audit(connection, 'internal-operator', organization,
                            'legacy_identity_link', 'Explicit verified subject linked to stored membership: ' + actor)
        except IntegrityError:
            raise ValueError('Conflicting identity or store mapping') from None

    def is_platform_owner(self, actor):
        actor = _actor(actor)
        with self.engine.connect() as connection:
            return connection.execute(select(platform_roles.c.actor_id).where(
                platform_roles.c.slot == 'platform_owner', platform_roles.c.actor_id == actor)).first() is not None

    def apply(self, actor, name, slug):
        actor = _actor(actor)
        if (not isinstance(name, str) or not 1 <= len(name.strip()) <= 200
                or not isinstance(slug, str) or re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) is None
                or not 3 <= len(slug) <= 64):
            raise ValueError('Supply a store name and a 3–64 character lowercase store slug')
        organization = str(uuid4())
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(organizations).values(
                    id=organization, name=name.strip(), email_domain='identity-managed.invalid'))
                connection.execute(insert(storefronts).values(
                    organization_id=organization, slug=slug, status='pending', version=1))
                connection.execute(insert(platform_memberships).values(
                    actor_id=actor, organization_id=organization, role='owner'))
                self._audit(connection, actor, organization, 'merchant_application', 'Merchant application created')
        except IntegrityError:
            raise ValueError('Store slug unavailable') from None
        return organization

    def memberships(self, actor):
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(select(
                platform_memberships.c.organization_id, platform_memberships.c.role,
                storefronts.c.slug, storefronts.c.status, organizations.c.name,
            ).select_from(platform_memberships.join(storefronts,
                platform_memberships.c.organization_id == storefronts.c.organization_id).join(
                    organizations, platform_memberships.c.organization_id == organizations.c.id)).where(
                platform_memberships.c.actor_id == _actor(actor))).mappings()]

    def identity(self, actor, organization):
        actor = _actor(actor)
        with self.engine.connect() as connection:
            row = connection.execute(select(platform_memberships.c.role, storefronts.c.status)
                .select_from(platform_memberships.join(storefronts,
                    platform_memberships.c.organization_id == storefronts.c.organization_id))
                .where(platform_memberships.c.actor_id == actor,
                       platform_memberships.c.organization_id == organization)).mappings().first()
        if row is None or row['status'] in {'rejected', 'suspended'}:
            raise PermissionError('Merchant access denied')
        return {'user_id': actor, 'organization_id': organization,
                'role': row['role'], 'approval_status': row['status']}

    def applications(self, actor):
        if not self.is_platform_owner(actor):
            raise PermissionError('Platform owner required')
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(select(
                storefronts, organizations.c.name).select_from(storefronts.join(organizations))
                .order_by(storefronts.c.slug)).mappings()]

    def decide(self, actor, organization, status, reason):
        if not self.is_platform_owner(actor):
            raise PermissionError('Platform owner required')
        if (status not in {'approved', 'rejected', 'suspended'} or not isinstance(reason, str)
                or not 1 <= len(reason.strip()) <= 500):
            raise ValueError('Decision and reason required')
        with self.engine.begin() as connection:
            row = connection.execute(select(storefronts).where(
                storefronts.c.organization_id == organization)).mappings().first()
            if row is None:
                raise ValueError('Unknown application')
            transitions = {'pending': {'approved', 'rejected'}, 'approved': {'suspended'},
                           'suspended': {'approved', 'rejected'}, 'rejected': set()}
            if status not in transitions[row['status']]:
                raise ValueError('Invalid approval transition')
            changed = connection.execute(update(storefronts).where(
                storefronts.c.organization_id == organization, storefronts.c.version == row['version'],
            ).values(status=status, version=row['version'] + 1))
            if changed.rowcount != 1:
                raise ValueError('Application changed; reload')
            self._audit(connection, actor, organization, 'merchant_' + status, reason.strip())

    def stores(self):
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(select(
                storefronts.c.organization_id, storefronts.c.slug, organizations.c.name,
            ).select_from(storefronts.join(organizations)).where(
                storefronts.c.status == 'approved').order_by(storefronts.c.slug)).mappings()]

    def published_products(self, slug):
        from commerce.tenant_reservations import held_quantity
        with self.engine.connect() as connection:
            rows = connection.execute(select(tenant_products)
                .select_from(tenant_products.join(storefronts,
                    tenant_products.c.organization_id == storefronts.c.organization_id))
                .where(storefronts.c.slug == slug, storefronts.c.status == 'approved')
                .order_by(tenant_products.c.sku)).mappings().all()
            products = [CatalogProduct.model_validate({**row['content'], 'sku': row['sku'],
                'stock': max(0, row['stock'] - held_quantity(connection, row['organization_id'], row['sku']))
                    if row['content'].get('offering_type', 'physical') == 'physical' else row['stock'],
                'version': row['version']}) for row in rows]
        return [product for product in products if product.active]

    def catalog_accounts(self, actor, organization):
        """Internal adapter for an actor already authenticated by the HTTP layer.

        The actor argument is never accepted as a browser bearer token.
        """
        directory = self
        class VerifiedMembership:
            engine = directory.engine
            schema_managed = directory.schema_managed
            def resolve_session(self, principal):
                if principal != actor:
                    raise PermissionError('Principal mismatch')
                return directory.identity(actor, organization)
        return VerifiedMembership()
