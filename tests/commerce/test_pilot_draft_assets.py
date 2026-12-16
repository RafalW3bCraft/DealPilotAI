"""Exercise local draft imports and synthetic persona authority without real accounts."""
import json
from pathlib import Path

import pytest

from commerce.merchant_catalog import MerchantCatalog
from commerce.merchant_directory import MerchantDirectory
from commerce.published_catalog import parse_catalog_csv
from commerce.schemas import CatalogProduct
from commerce.service_requests import ServiceRequests


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'docs/pilot/offerings'


def test_lifecycle_drafts_round_trip_through_real_catalog_parser():
    rows = json.loads((ASSETS / 'lifecycle-drafts.json').read_text())
    products = [CatalogProduct.model_validate(row) for row in rows]
    csv_products = parse_catalog_csv((ASSETS / 'lifecycle-drafts.csv').read_text())
    assert csv_products == products
    for product in products:
        assert product.offering_type == 'service'
        assert product.stock == 0
        assert not product.active and not product.accepting_orders and not product.available


def test_synthetic_personas_preserve_owner_boundaries_and_private_drafts(tmp_path):
    definitions = json.loads((ROOT / 'tests/fixtures/pilot-personas.json').read_text())
    personas = {row['persona']: row for row in definitions['personas']}
    actor = {name: row['actor_id'] for name, row in personas.items()}
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/personas.db')
    try:
        directory.bootstrap_platform_owner(actor['platform_owner'])
        organization = directory.apply(actor['merchant'], 'Synthetic draft store', 'synthetic-drafts')
        for name in ('shopper_comparison', 'shopper_service', 'merchant'):
            assert not directory.is_platform_owner(actor[name])
            with pytest.raises(PermissionError):
                directory.decide(actor[name], organization, 'approved', 'Self approval prohibited')
        directory.decide(actor['platform_owner'], organization, 'approved', 'Synthetic local test only')
        assert directory.identity(actor['merchant'], organization)['role'] == personas['merchant']['organization_role']
        assert directory.memberships(actor['platform_owner']) == []
        for name in ('shopper_comparison', 'shopper_service', 'platform_owner'):
            with pytest.raises(PermissionError):
                MerchantCatalog(directory.catalog_accounts(actor[name], organization)).export(actor[name])
        catalog = MerchantCatalog(directory.catalog_accounts(actor['merchant'], organization))
        rows = json.loads((ASSETS / 'lifecycle-drafts.json').read_text())
        for row in rows:
            catalog.create(actor['merchant'], CatalogProduct.model_validate(row))
        assert len(catalog.export(actor['merchant'])) == len(rows)
        assert directory.published_products('synthetic-drafts') == []
        services = ServiceRequests(directory)
        for row in rows:
            with pytest.raises(ValueError, match='Service unavailable'):
                services.create(actor['shopper_service'], 'synthetic-drafts', row['sku'], row['sku'],
                                'Synthetic evaluation requirement')
        assert services.list_for(actor['shopper_service']) == []
    finally:
        directory.close()
