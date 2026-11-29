from decimal import Decimal

from commerce.merchant_catalog import MerchantCatalog
from commerce.merchant_directory import MerchantDirectory
from commerce.published_catalog import PublishedCatalog, parse_catalog_csv
from tests.commerce.test_merchant_catalog import product
import pytest


def test_published_catalog_reads_live_tenant_changes_without_restart(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    try:
        directory.bootstrap_platform_owner('admin')
        org = directory.apply('merchant', 'Merchant', 'test-store')
        directory.decide('admin', org, 'approved', 'Reviewed')
        merchant = MerchantCatalog(directory.catalog_accounts('merchant', org))
        published = PublishedCatalog(directory, 'test-store')
        assert published.list_products() == []
        merchant.create('merchant', product(title='Desk lamp'))
        assert published.search_products('lamp', budget_max=Decimal('13'))[0].sku == 'SKU-1'
        merchant.upsert('merchant', [product(title='Desk lamp', price='15.00')])
        assert published.get_product('SKU-1').price == Decimal('15.00')
        assert published.search_products('lamp', budget_max=Decimal('13')) == []
        directory.decide('admin', org, 'suspended', 'Investigating')
        assert published.get_product('SKU-1') is None
    finally:
        directory.close()


def test_csv_preview_validates_all_rows_without_writing():
    header = 'sku,title,description,price,currency,stock,category,version,rights_evidence,active\n'
    row = 'SKU-1,Service,Description,12.50,USD,3,Services,1,Owner supplied,true\n'
    result = parse_catalog_csv(header + row)
    assert result[0].price == Decimal('12.50')
    assert result[0].active is True
    for invalid in [header + row + row, header + row.replace('true', 'possibly'),
                    header + row.replace('12.50', '-1'), 'unexpected\nvalue\n']:
        with pytest.raises(ValueError):
            parse_catalog_csv(invalid)


def test_ai_can_recommend_available_service_without_inventing_stock_or_cart(tmp_path):
    import json
    from types import SimpleNamespace
    from ai.agent import AIShoppingService
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    try:
        directory.bootstrap_platform_owner('admin')
        org = directory.apply('merchant', 'Services', 'services')
        directory.decide('admin', org, 'approved', 'Reviewed')
        MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant',
            product(title='Consultation', category='Consulting', offering_type='service', stock=0,
                    service_scope='A consultation about purchasing', delivery_terms='Within five days'))
        captured = []
        def provider(messages):
            captured.extend(messages)
            return json.dumps({'intent_summary': 'Consultation', 'items': [{'sku': 'SKU-1',
                'reason': 'Suggested service', 'price': '999.00', 'currency': 'USD'}],
                'tradeoffs': '', 'missing_info': [], 'cart_proposal': [{'sku': 'SKU-1', 'quantity': 1}],
                'confidence': 'high'})
        result = AIShoppingService(SimpleNamespace(), PublishedCatalog(directory, 'services'), provider=provider).recommend('consultation')
        assert not result.fallback and result.items[0].price == '12.50'
        assert result.cart_proposal == []
        assert 'stock=not applicable' in captured[0]['content']
        assert 'A consultation about purchasing' in captured[0]['content']
    finally:
        directory.close()
