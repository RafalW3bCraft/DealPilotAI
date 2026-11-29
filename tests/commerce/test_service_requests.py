import pytest

from commerce.merchant_catalog import MerchantCatalog
from commerce.merchant_directory import MerchantDirectory
from commerce.service_requests import ServiceRequests
from tests.commerce.test_merchant_catalog import product


def test_service_request_is_owned_versioned_and_not_a_payment(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    directory.bootstrap_platform_owner('admin')
    org = directory.apply('merchant', 'Services', 'services')
    directory.decide('admin', org, 'approved', 'Reviewed')
    catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
    catalog.create('merchant', product(offering_type='service', stock=0,
        service_scope='A merchant-delivered consultation', delivery_terms='Delivery within five business days'))
    requests = ServiceRequests(directory)
    try:
        created = requests.create('shopper', 'services', 'SKU-1', 'request-123', 'Please discuss my requirements')
        replay = requests.create('shopper', 'services', 'SKU-1', 'request-123', 'Please discuss my requirements')
        assert replay['id'] == created['id']
        assert created['payment_status'] == 'UNPAID'
        assert created['price'] == '12.50' and created['state'] == 'requested'
        with pytest.raises(PermissionError):
            requests.get('stranger', created['id'])
        with pytest.raises(PermissionError):
            requests.transition('shopper', created['id'], 'accepted', 1)
        requests.transition('merchant', created['id'], 'accepted', 1)
        with pytest.raises(ValueError):
            requests.transition('merchant', created['id'], 'in_progress', 1)
        requests.transition('merchant', created['id'], 'in_progress', 2)
        requests.transition('merchant', created['id'], 'delivered', 3)
        requests.transition('shopper', created['id'], 'completed', 4)
        assert requests.get('shopper', created['id'])['state'] == 'completed'
        assert requests.get('shopper', created['id'])['payment_status'] == 'UNPAID'
        with pytest.raises(ValueError):
            requests.create('shopper', 'services', 'SKU-1', 'request-123', 'Changed requirements')
    finally:
        directory.close()
