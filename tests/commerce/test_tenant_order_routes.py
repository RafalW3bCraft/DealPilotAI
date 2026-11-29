"""HTTP payment authority and field validation; all identity/provider calls doubled."""
from commerce.merchant_catalog import MerchantCatalog
from commerce.tenant_orders import TenantOrders
from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_platform_routes import platform, actor_client, post  # noqa: F401
from tests.commerce.test_tenant_orders import SandboxGateway


def test_order_routes_fail_closed_and_require_buyer_consent(platform):
    app, directory = platform
    org = directory.apply('merchant', 'Order store', 'real-store')
    directory.decide('owner', org, 'approved', 'Synthetic test approval')
    MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant', product(stock=1))
    reservations = app.extensions['tenant_reservations']
    quote = reservations.quote('shopper', 'real-store', 'SKU-1', 1, 'order')
    reservations.reserve('shopper', quote['id'])
    shopper, merchant = actor_client(app, 'shopper'), actor_client(app, 'merchant')
    prepare = f"/api/goods/quotes/{quote['id']}/order"
    assert post(shopper, prepare, {'consent': True}).status_code == 400  # default-disabled gateway
    gateway = SandboxGateway()
    app.extensions['tenant_orders'] = TenantOrders(reservations, gateway=gateway, recipients={org: 'MERCHANT12345'})
    assert post(app.test_client(), prepare, {'consent': True}).status_code == 401
    assert shopper.post(prepare, json={'consent': True}).status_code == 403
    for invalid in [{'consent': 1}, {'consent': True, 'recipient': 'ATTACKER'},
                    {'consent': True, 'price': '0.01'}, {'consent': True, 'shopper_actor': 'merchant'}]:
        assert post(shopper, prepare, invalid).status_code == 400
    assert post(merchant, prepare, {'consent': True}).status_code == 403
    order = post(shopper, prepare, {'consent': True}).json
    base = f"/api/goods/orders/{order['id']}"
    assert b'PREPARED' in shopper.get('/goods-orders/' + order['id']).data
    assert actor_client(app, 'owner').get('/goods-orders/' + order['id']).status_code == 403
    assert post(shopper, base + '/dispatch', {'consent': False}).status_code == 400
    assert post(merchant, base + '/dispatch', {'consent': True}).status_code == 403
    assert post(shopper, base + '/dispatch', {'consent': True}).json['payment_status'] == 'AWAITING_APPROVAL'
    assert post(shopper, base + '/capture', {'consent': 1}).status_code == 400
    assert post(shopper, base + '/reconcile', {'paid': True}).status_code == 400
    assert post(shopper, base + '/cancel', {}).status_code == 400  # remote payment may exist
    gateway.order['status'] = 'APPROVED'
    paid = post(shopper, base + '/capture', {'consent': True}).json
    assert paid['payment_status'] == 'PAID'
    fulfillment = {'state': 'PROCESSING', 'version': paid['version'], 'reason': 'Manual handling started'}
    assert post(shopper, base + '/fulfillment', fulfillment).status_code == 403
    assert post(merchant, base + '/fulfillment', {**fulfillment, 'payment_status': 'PAID'}).status_code == 400
    assert post(merchant, base + '/fulfillment', fulfillment).json['fulfillment_state'] == 'PROCESSING'
