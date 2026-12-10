"""QDay goods adapter accepts only authentic physical stock; digital drafts stay services."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_tenant_reservations import inventory  # noqa: F401 — fixture

ROOT = Path(__file__).resolve().parents[2]
WEBSITE_DRAFT = ROOT / 'docs/pilot/offerings/website-webapp-draft.json'
CATALOG_DRAFTS = ROOT / 'docs/pilot/offerings/catalog-drafts.json'


def test_website_source_kit_draft_is_explicitly_a_zero_stock_service():
    items = json.loads(WEBSITE_DRAFT.read_text())
    assert len(items) == 1
    item = items[0]
    assert item['sku'] == 'DP-WEB-SOURCE-001'
    assert item['offering_type'] == 'service'
    assert item['stock'] == 0
    assert item['active'] is False
    assert item['accepting_orders'] is False


def test_digital_kit_drafts_are_not_physical_goods():
    items = json.loads(CATALOG_DRAFTS.read_text())
    assert items
    for item in items:
        assert item['offering_type'] == 'service'
        assert item['stock'] == 0
        assert item['active'] is False


def test_tenant_reservations_reject_service_offerings(inventory):
    _, catalog, service, _, _ = inventory
    catalog.create('merchant', product(
        sku='DP-WEB-SOURCE-001',
        title='Website source kit draft',
        description='Digital evaluation draft only',
        price='9.00',
        stock=0,
        category='Websites',
        offering_type='service',
        service_scope='One nonexclusive ZIP; no hosting.',
        delivery_terms='Manual digital delivery after acceptance.',
        accepting_orders=True,
    ))
    with pytest.raises(ValueError, match='Physical product unavailable'):
        service.quote('buyer', 'verified-store', 'DP-WEB-SOURCE-001', 1, 'svc-1')


def test_inactive_physical_goods_also_rejected(inventory):
    _, catalog, service, _, _ = inventory
    catalog.create('merchant', product(
        sku='PHYS-INACTIVE-1',
        title='Inactive physical sample',
        description='Owned item but not published',
        price='1.00',
        stock=1,
        category='Goods',
        active=False,
        offering_type='physical',
        delivery_terms='local handoff',
        accepting_orders=False,
    ))
    with pytest.raises(ValueError, match='Physical product unavailable'):
        service.quote('buyer', 'verified-store', 'PHYS-INACTIVE-1', 1, 'phys-1')
