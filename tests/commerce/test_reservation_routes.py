"""Verified-account HTTP boundaries; no provider payment is performed."""
from tests.commerce.test_platform_routes import platform, actor_client, post  # noqa: F401
from tests.commerce.test_merchant_catalog import product
from commerce.merchant_catalog import MerchantCatalog


def test_goods_quote_hold_release_flow_rejects_price_and_actor_injection(platform):
    app, directory = platform
    org = directory.apply('merchant', 'Real store', 'real-store')
    directory.decide('owner', org, 'approved', 'Merchant reviewed')
    MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant', product(stock=1))
    shopper, merchant = actor_client(app, 'shopper'), actor_client(app, 'merchant')
    path = '/api/stores/real-store/goods/quotes'
    data = {'sku': 'SKU-1', 'quantity': 1, 'request_key': 'one-quote'}
    assert post(app.test_client(), path, data).status_code == 401
    assert shopper.post(path, json=data).status_code == 403
    assert post(shopper, path, {**data, 'price': '0.01'}).status_code == 400
    assert post(shopper, path, {**data, 'organization_id': 'other'}).status_code == 400
    result = post(shopper, path, data)
    assert result.status_code == 201 and result.json['total'] == '12.50'
    identifier = result.json['id']
    hold = f'/api/goods/quotes/{identifier}/hold'
    assert post(shopper, hold, {'consent': False}).status_code == 400
    assert post(shopper, hold, {'consent': 1}).status_code == 400
    assert post(merchant, hold, {'consent': True}).status_code == 403
    assert post(shopper, hold, {'consent': True}).json['status'] == 'HELD'
    assert app.test_client().get('/api/catalog').json[0]['stock'] == 0
    assert b'HELD' in merchant.get('/reservations').data
    owner = actor_client(app, 'owner')
    assert owner.get(f'/reservations/{identifier}').status_code == 403
    assert post(owner, f'/api/goods/quotes/{identifier}/cancel', {}).status_code == 403
    assert post(shopper, f'/api/goods/quotes/{identifier}/cancel', {}).json['status'] == 'CANCELED'
    assert app.test_client().get('/api/catalog').json[0]['stock'] == 1
