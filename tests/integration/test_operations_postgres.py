"""Real PostgreSQL JSON/aggregate report; no provider or payment action."""
import pytest
from sqlalchemy import select

from commerce.merchant_catalog import tenant_products
from commerce.operations import owner_operations
from commerce.tenant_orders import TenantOrders
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


def test_postgres_counts_published_catalog_without_changing_stock(postgres_inventory):
    directory, catalog, reservations = postgres_inventory
    orders = TenantOrders(reservations)
    with pytest.raises(PermissionError):
        owner_operations(directory, 'merchant', orders)
    report = owner_operations(directory, 'admin', orders)
    assert report['catalog'] == {'approved_stores': 1, 'pending_stores': 0, 'published_offerings': 1}
    assert report['payments']['states'] == {} and report['payments']['sandbox_dispatch_configured'] is False
    assert report['production_readiness_certified'] is False
    organization = directory.memberships('merchant')[0]['organization_id']
    directory.decide('admin', organization, 'suspended', 'Test suspension')
    assert owner_operations(directory, 'admin', orders)['catalog']['published_offerings'] == 0
    with directory.engine.connect() as conn:
        assert conn.execute(select(tenant_products.c.stock)).scalar_one() == 1
