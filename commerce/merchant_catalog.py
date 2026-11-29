"""Tenant catalog service. Stock audit records are append-only through this API."""
from __future__ import annotations

from time import time
from uuid import uuid4
import re

from sqlalchemy import (
    BigInteger, Column, JSON, MetaData, String, Table, insert, select, update,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from commerce.schemas import CatalogProduct

metadata = MetaData()
MAX_STOCK = 2**63 - 1
READ_ROLES = frozenset({"owner", "operator", "viewer"})
WRITE_ROLES = frozenset({"owner", "operator"})

tenant_products = Table(
    "tenant_products", metadata,
    Column("organization_id", String(64), primary_key=True),
    Column("sku", String(64), primary_key=True),
    Column("content", JSON, nullable=False),
    Column("stock", BigInteger, nullable=False),
    Column("version", BigInteger, nullable=False),
)
tenant_stock_events = Table(
    "tenant_stock_events", metadata,
    Column("id", String(64), primary_key=True),
    Column("organization_id", String(64), nullable=False, index=True),
    Column("sku", String(64), nullable=False),
    Column("actor_user_id", String(64), nullable=False),
    Column("kind", String(16), nullable=False),
    Column("delta", BigInteger, nullable=False),
    Column("stock_before", BigInteger, nullable=False),
    Column("stock_after", BigInteger, nullable=False),
    Column("product_version", BigInteger, nullable=False),
    Column("reason", String(500), nullable=False),
    Column("created_at", BigInteger, nullable=False),
)


class CatalogConflict(ValueError):
    """The catalog changed concurrently; reload before retrying."""


class MerchantCatalog:
    def __init__(self, accounts, db_url=None):
        if db_url is not None and make_url(db_url) != accounts.engine.url:
            raise ValueError("Catalog must use the accounts database")
        self.accounts = accounts
        self.engine = accounts.engine
        if not getattr(accounts, 'schema_managed', False):
            metadata.create_all(self.engine)
            from commerce.tenant_reservations import metadata as reservation_metadata
            reservation_metadata.create_all(self.engine)

    def _identity(self, token, write=False):
        identity = self.accounts.resolve_session(token)
        if identity["role"] not in (WRITE_ROLES if write else READ_ROLES):
            raise PermissionError("Access denied")
        return identity

    @staticmethod
    def _where(identity, sku=None):
        condition = (
            tenant_products.c.organization_id == identity["organization_id"]
        )
        return condition if sku is None else condition & (
            tenant_products.c.sku == sku
        )

    @staticmethod
    def _product(row):
        data = dict(row["content"])
        data.update(sku=row["sku"], stock=row["stock"], version=row["version"])
        return CatalogProduct.model_validate(data)

    @staticmethod
    def _validate_products(products):
        if not isinstance(products, list) or not 1 <= len(products) <= 500:
            raise ValueError("Supply 1–500 products")
        validated, seen = [], set()
        for item in products:
            data = item.model_dump() if isinstance(item, CatalogProduct) else item
            if not isinstance(data, dict) or set(data) - set(CatalogProduct.model_fields):
                raise ValueError("Unexpected product fields")
            product = CatalogProduct.model_validate(data)
            if (re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', product.sku) is None
                    or not 1 <= len(product.title) <= 255
                    or not 1 <= len(product.description) <= 4000
                    or not 1 <= len(product.category) <= 120
                    or not 1 <= len(product.rights_evidence) <= 2000):
                raise ValueError('Catalog identifiers or text exceed supported limits')
            if product.sku in seen:
                raise ValueError("Duplicate SKU")
            if product.stock > MAX_STOCK or product.version >= MAX_STOCK:
                raise ValueError("Stock or version exceeds supported range")
            seen.add(product.sku)
            validated.append(product)
        return validated

    @staticmethod
    def _audit(connection, identity, sku, before, after, version, reason, kind):
        connection.execute(insert(tenant_stock_events).values(
            id=str(uuid4()), organization_id=identity["organization_id"],
            sku=sku, actor_user_id=identity["user_id"], kind=kind,
            delta=after - before, stock_before=before, stock_after=after,
            product_version=version, reason=reason, created_at=int(time()),
        ))

    def products(self, token, *, include_inactive=False):
        identity = self._identity(token)
        with self.engine.connect() as connection:
            rows = connection.execute(
                select(tenant_products).where(self._where(identity))
                .order_by(tenant_products.c.sku)
            ).mappings().all()
        products = [self._product(row) for row in rows]
        return products if include_inactive else [p for p in products if p.active]

    def export(self, token):
        return [
            product.model_dump(mode="json")
            for product in self.products(token, include_inactive=True)
        ]

    def create(self, token, data):
        """Create one product atomically; an existing SKU is never overwritten."""
        identity = self._identity(token, write=True)
        product = self._validate_products([data])[0]
        if product.active and identity.get('approval_status', 'approved') != 'approved':
            raise PermissionError('Merchant approval required before publishing')
        if product.version != 1:
            raise ValueError('A new product must start at version 1')
        content = product.model_dump(mode='json')
        content.pop('stock')
        content.pop('version')
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(tenant_products).values(
                    organization_id=identity['organization_id'], sku=product.sku,
                    content=content, stock=product.stock, version=1,
                ))
                self._audit(connection, identity, product.sku, 0, product.stock,
                            1, 'Initial catalog stock', 'initial')
        except IntegrityError:
            raise CatalogConflict('Product SKU already exists') from None
        return product

    def upsert(self, token, products):
        """Existing version is an optimistic-lock token; existing stock is preserved."""
        identity = self._identity(token, write=True)
        products = self._validate_products(products)
        if any(product.active for product in products) and identity.get('approval_status', 'approved') != 'approved':
            raise PermissionError('Merchant approval required before publishing')
        results = []
        try:
            with self.engine.begin() as connection:
                for product in products:
                    condition = self._where(identity, product.sku)
                    row = connection.execute(
                        select(tenant_products).where(condition)
                    ).mappings().first()
                    content = product.model_dump(mode="json")
                    content.pop("stock")
                    content.pop("version")
                    if row is None:
                        stock, version = product.stock, 1
                        connection.execute(insert(tenant_products).values(
                            organization_id=identity["organization_id"],
                            sku=product.sku, content=content,
                            stock=stock, version=version,
                        ))
                        self._audit(
                            connection, identity, product.sku, 0, stock,
                            version, "Initial catalog stock", "initial",
                        )
                    else:
                        if row["version"] != product.version:
                            raise CatalogConflict("Product version changed")
                        stock, version = row["stock"], row["version"] + 1
                        changed = connection.execute(
                            update(tenant_products).where(
                                condition,
                                tenant_products.c.version == row["version"],
                            ).values(content=content, version=version)
                        )
                        if changed.rowcount != 1:
                            raise CatalogConflict("Product version changed")
                    results.append(CatalogProduct.model_validate({
                        **content, "stock": stock, "version": version,
                    }))
        except IntegrityError:
            raise CatalogConflict("Catalog changed concurrently") from None
        return results

    def adjust_stock(self, token, sku, delta, reason, *, expected_version=None):
        from commerce.tenant_reservations import held_quantity, inventory_transaction
        identity = self._identity(token, write=True)
        if not isinstance(sku, str) or not 1 <= len(sku) <= 64:
            raise ValueError("Invalid SKU")
        if type(delta) is not int or delta == 0 or abs(delta) > MAX_STOCK:
            raise ValueError("Adjustment must be a nonzero supported integer")
        if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 500:
            raise ValueError("A stock adjustment reason is required")
        if expected_version is not None and (
            type(expected_version) is not int or expected_version < 1
        ):
            raise ValueError("Invalid expected version")
        with inventory_transaction(self.engine) as connection:
            condition = self._where(identity, sku)
            row = connection.execute(
                select(tenant_products).where(condition).with_for_update()
            ).mappings().first()
            if row is None:
                raise KeyError("Product not found")
            if expected_version is not None and row["version"] != expected_version:
                raise CatalogConflict("Product version changed")
            stock, version = row["stock"] + delta, row["version"] + 1
            if not 0 <= stock <= MAX_STOCK:
                raise ValueError("Adjustment would produce invalid stock")
            if stock < held_quantity(connection, identity['organization_id'], sku):
                raise CatalogConflict('Adjustment would remove reserved inventory')
            if version >= MAX_STOCK:
                raise ValueError("Product version exceeds supported range")
            changed = connection.execute(
                update(tenant_products).where(
                    condition, tenant_products.c.version == row["version"],
                    tenant_products.c.stock == row["stock"],
                ).values(stock=stock, version=version)
            )
            if changed.rowcount != 1:
                raise CatalogConflict("Product changed concurrently")
            self._audit(
                connection, identity, sku, row["stock"], stock, version,
                reason.strip(), "adjustment",
            )
            return self._product({
                **row, "stock": stock, "version": version,
            })

    def stock_events(self, token, *, sku=None):
        identity = self._identity(token)
        condition = (
            tenant_stock_events.c.organization_id == identity["organization_id"]
        )
        if sku is not None:
            if not isinstance(sku, str) or not 1 <= len(sku) <= 64:
                raise ValueError("Invalid SKU")
            condition &= tenant_stock_events.c.sku == sku
        with self.engine.connect() as connection:
            return [
                dict(row)
                for row in connection.execute(
                    select(tenant_stock_events).where(condition)
                    .order_by(tenant_stock_events.c.created_at,
                              tenant_stock_events.c.id)
                ).mappings()
            ]
