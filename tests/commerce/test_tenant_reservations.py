"""Authoritative quotes and explicitly approved, unpaid inventory holds."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from commerce.merchant_catalog import MerchantCatalog
from commerce.merchant_directory import MerchantDirectory
from commerce.tenant_reservations import TenantReservations
from tests.commerce.test_merchant_catalog import product


@pytest.fixture
def inventory(tmp_path, monkeypatch):
    clock = [1000]
    monkeypatch.setattr('commerce.tenant_reservations.time', lambda: clock[0])
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/inventory.db')
    directory.bootstrap_platform_owner('platform-owner')
    org = directory.apply('merchant', 'Verified store', 'verified-store')
    directory.decide('platform-owner', org, 'approved', 'Test approval')
    catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
    catalog.create('merchant', product(stock=2))
    service = TenantReservations(directory, clock=lambda: clock[0])
    yield directory, catalog, service, org, clock
    directory.close()


def test_quote_uses_merchant_price_and_requires_separate_hold_approval(inventory):
    directory, catalog, service, org, _ = inventory
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 2, 'quote-1')
    assert quote['total'] == '25.00' and quote['currency'] == 'USD'
    assert quote['organization_id'] == org and quote['payment_status'] == 'UNPAID'
    assert quote['status'] == 'QUOTED'
    assert directory.published_products('verified-store')[0].stock == 2
    held = service.reserve('buyer', quote['id'])
    assert held['status'] == 'HELD' and held['payment_status'] == 'UNPAID'
    assert directory.published_products('verified-store')[0].stock == 0
    assert catalog.products('merchant')[0].stock == 2  # On-hand is not consumed.
    assert service.reserve('buyer', quote['id']) == held


def test_quote_replay_binds_all_inputs_and_does_not_extend_expiry(inventory):
    _, _, service, _, clock = inventory
    first = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'retry-key')
    clock[0] += 100
    assert service.quote('buyer', 'verified-store', 'SKU-1', 1, 'retry-key') == first
    with pytest.raises(ValueError):
        service.quote('buyer', 'verified-store', 'SKU-1', 2, 'retry-key')
    with pytest.raises(ValueError):
        service.quote('buyer', 'verified-store', 'OTHER', 1, 'retry-key')


def test_cancel_expiry_and_restart_release_only_unpaid_holds(inventory):
    directory, catalog, service, _, clock = inventory
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'first')
    service.reserve('buyer', quote['id'])
    restarted = TenantReservations(directory, clock=lambda: clock[0])
    assert restarted.get('buyer', quote['id'])['status'] == 'HELD'
    assert restarted.cancel('buyer', quote['id'])['status'] == 'CANCELED'
    assert restarted.cancel('buyer', quote['id'])['status'] == 'CANCELED'
    with pytest.raises(ValueError):
        service.reserve('buyer', quote['id'])
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 2, 'second')
    service.reserve('buyer', quote['id'])
    clock[0] = quote['expires_at']
    assert service.get('buyer', quote['id'])['status'] == 'EXPIRED'
    assert directory.published_products('verified-store')[0].stock == 2
    assert service.expire() == 1
    assert service.expire() == 0
    assert catalog.products('merchant')[0].stock == 2


def test_price_or_product_change_invalidates_unreserved_quote(inventory):
    _, catalog, service, _, _ = inventory
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'first')
    catalog.upsert('merchant', [product(price='19.00')])
    assert service.get('buyer', quote['id'])['unit_price'] == '12.50'
    with pytest.raises(ValueError):
        service.reserve('buyer', quote['id'])


def test_stock_adjustment_cannot_remove_another_buyers_reserved_units(inventory):
    _, catalog, service, _, _ = inventory
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 2, 'first')
    service.reserve('buyer', quote['id'])
    with pytest.raises(ValueError):
        catalog.adjust_stock('merchant', 'SKU-1', -1, 'Concurrent manual adjustment')
    assert catalog.products('merchant')[0].stock == 2
    service.cancel('buyer', quote['id'])
    assert catalog.adjust_stock('merchant', 'SKU-1', -1, 'Stock correction').stock == 1


def test_concurrent_last_unit_and_duplicate_keys_never_oversell(inventory):
    directory, catalog, service, _, _ = inventory
    catalog.adjust_stock('merchant', 'SKU-1', -1, 'One unit remains')
    quotes = [service.quote(buyer, 'verified-store', 'SKU-1', 1, buyer) for buyer in ['one', 'two']]
    def reserve(index):
        try:
            service.reserve(['one', 'two'][index], quotes[index]['id'])
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(reserve, range(2))).count(True) == 1
    assert directory.published_products('verified-store')[0].stock == 0


def test_other_buyers_and_merchants_cannot_inspect_or_cancel(inventory):
    directory, _, service, org, _ = inventory
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'first')
    directory.apply('other-merchant', 'Other store', 'other-store')
    for actor in ['attacker', 'other-merchant', 'platform-owner']:
        with pytest.raises(PermissionError):
            service.get(actor, quote['id'])
        with pytest.raises(PermissionError):
            service.cancel(actor, quote['id'])
    assert service.get('merchant', quote['id'])['organization_id'] == org
    assert service.list_for('attacker') == []
    assert service.list_for('merchant')[0]['id'] == quote['id']


def test_same_sku_other_merchant_and_multiple_keys_do_not_share_or_stack_stock(inventory):
    directory, _, service, _, _ = inventory
    other = directory.apply('other-merchant', 'Other store', 'other-store')
    directory.decide('platform-owner', other, 'approved', 'Other test merchant')
    MerchantCatalog(directory.catalog_accounts('other-merchant', other)).create('other-merchant',
        product(stock=9, price='99.00'))
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'first')
    service.reserve('buyer', quote['id'])
    another = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'another-key')
    with pytest.raises(ValueError):
        service.reserve('buyer', another['id'])
    assert directory.published_products('verified-store')[0].stock == 1
    assert directory.published_products('other-store')[0].stock == 9
    second = service.quote('buyer', 'other-store', 'SKU-1', 1, 'second-merchant')
    assert second['unit_price'] == '99.00'
    service.reserve('buyer', second['id'])
    assert directory.published_products('other-store')[0].stock == 8
    with pytest.raises(PermissionError):
        service.get('merchant', second['id'])


@pytest.mark.parametrize('quantity', [True, 0, -1, 11, '1', 1.0])
def test_quantities_are_strict_and_bounded(inventory, quantity):
    _, _, service, _, _ = inventory
    with pytest.raises(ValueError):
        service.quote('buyer', 'verified-store', 'SKU-1', quantity, 'invalid')


def test_services_suspended_merchants_and_excessive_totals_rejected(inventory):
    directory, catalog, service, org, _ = inventory
    catalog.create('merchant', product(sku='SERVICE', offering_type='service', stock=0,
        service_scope='Consultation', delivery_terms='Within five days'))
    with pytest.raises(ValueError):
        service.quote('buyer', 'verified-store', 'SERVICE', 1, 'service')
    limited = TenantReservations(directory, max_total=Decimal('10.00'))
    with pytest.raises(ValueError):
        limited.quote('buyer', 'verified-store', 'SKU-1', 1, 'budget')
    quote = service.quote('buyer', 'verified-store', 'SKU-1', 1, 'before-suspension')
    directory.decide('platform-owner', org, 'suspended', 'Suspended merchant')
    with pytest.raises(ValueError):
        service.reserve('buyer', quote['id'])
    assert service.get('buyer', quote['id'])['payment_status'] == 'UNPAID'
