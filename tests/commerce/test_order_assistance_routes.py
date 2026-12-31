"""Account tools derive identity from trusted sessions, not prompts or supplied IDs."""
import pytest

from commerce.merchant_catalog import MerchantCatalog
from commerce.tenant_orders import TenantOrders
from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_platform_routes import platform, actor_client, post  # noqa: F401
from tests.commerce.test_tenant_orders import SandboxGateway


@pytest.fixture
def account_tools(platform):
    app, directory = platform
    org = directory.apply('merchant', 'Real store', 'real-store')
    directory.decide('owner', org, 'approved', 'Local fixture review')
    catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
    catalog.create('merchant', product(stock=3))
    reservations = app.extensions['tenant_reservations']
    quote = reservations.quote('shopper', 'real-store', 'SKU-1', 1, 'account-fixture')
    reservations.reserve('shopper', quote['id'])
    return app, directory, org, quote


def test_help_requires_csrf_fresh_identity_and_no_cache(account_tools):
    app, _, _, quote = account_tools
    anonymous = app.test_client()
    assert anonymous.get('/assistant').status_code == 302
    assert anonymous.post('/api/assistant/help', json={'topic': 'overview'}).status_code == 403
    assert post(anonymous, '/api/assistant/help', {'topic': 'overview'}).status_code == 401
    buyer = actor_client(app, 'shopper')
    response = post(buyer, '/api/assistant/help', {'topic': 'overview'})
    assert response.status_code == 200
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.headers['Referrer-Policy'] == 'no-referrer'
    assert any(r['id'] == quote['id'] for r in response.json['records'])
    assert response.json['ai_provider_used'] is False


@pytest.mark.parametrize('actor', ['owner', 'merchant'])
def test_owner_and_merchant_cannot_read_customer_orders_through_account_tools(account_tools, actor):
    app, _, _, quote = account_tools
    response = post(actor_client(app, actor), '/api/assistant/help',
                    {'topic': 'payment', 'kind': 'reservation', 'id': quote['id']})
    assert response.status_code == 403
    assert post(actor_client(app, actor), '/api/assistant/help', {'topic': 'overview'}).json['records'] == []


@pytest.mark.parametrize('data', [
    {'topic': 'overview', 'actor': 'shopper'}, {'topic': 'capture'}, {'topic': ['refund']},
    {'topic': 'payment', 'kind': 'goods'}, {'topic': 'refund', 'id': '00'*16},
    {'topic': 'payment', 'kind': 'arbitrary', 'id': '00'*16},
])
def test_unknown_intents_fields_and_reference_contracts_are_rejected(account_tools, data):
    app, *_ = account_tools
    assert post(actor_client(app, 'shopper'), '/api/assistant/help', data).status_code == 400


def test_hold_cancellation_requires_explicit_confirmation_and_preserves_payment(account_tools):
    app, _, _, quote = account_tools
    buyer = actor_client(app, 'shopper')
    endpoint = '/api/assistant/orders/reservation/' + quote['id'] + '/cancel'
    data = {'consent': False, 'expected_state': 'HELD', 'version': None}
    assert post(buyer, endpoint, data).status_code == 400
    data['consent'] = True
    response = post(buyer, endpoint, data)
    assert response.status_code == 200
    assert response.json['facts']['state'] == 'CANCELED'
    assert response.json['facts']['payment_status'] == 'UNPAID'
    assert post(buyer, endpoint, data).status_code == 200


def test_refund_request_is_merchant_review_not_payment_execution(account_tools):
    app, directory, org, quote = account_tools
    gateway = SandboxGateway()
    orders = TenantOrders(app.extensions['tenant_reservations'], gateway=gateway, recipients={org: 'MERCHANT12345'})
    app.extensions['tenant_orders'] = orders
    order = orders.prepare('shopper', quote['id'])
    orders.dispatch('shopper', order['id'])
    gateway.order['status'] = 'APPROVED'
    original = orders.capture('shopper', order['id'])
    buyer = actor_client(app, 'shopper')
    endpoint = '/api/assistant/orders/goods/' + order['id'] + '/support'
    data = {'request_type': 'refund', 'reason': '<script>untrusted text</script>', 'request_key': 'review-1', 'consent': True}
    first = post(buyer, endpoint, data)
    assert first.status_code == 201
    assert first.json['payment_changed'] is first.json['refund_executed'] is False
    assert first.json == post(buyer, endpoint, data).json
    assert post(actor_client(app, 'merchant'), endpoint, data).status_code == 403
    assert orders.get('shopper', order['id']) == original
    assert len(gateway.captured) == 1
    assert first.json['conversation_url'].startswith('/messenger?conversation=')


def test_assistant_cannot_issue_payments_or_invent_recorded_status(account_tools):
    app, _, _, quote = account_tools
    buyer = actor_client(app, 'shopper')
    response = post(buyer, '/api/assistant/help', {'topic': 'payment', 'kind': 'reservation', 'id': quote['id']})
    assert response.json['facts']['payment_status'] == 'UNPAID'
    assert response.json['fresh_chain_check'] is False
    assert buyer.post('/api/assistant/orders/goods/' + '00'*16 + '/capture').status_code == 404
    forged = {'consent': True, 'expected_state': 'HELD', 'version': None, 'amount': '0.01'}
    assert post(buyer, '/api/assistant/orders/reservation/' + quote['id'] + '/cancel', forged).status_code == 400


def test_uncertain_payment_is_review_response_not_500_or_raw_provider_error(account_tools, monkeypatch):
    from commerce.order_assistance import OrderAssistance
    from integrations.aevum.errors import PaymentUnverified
    app, _, _, quote = account_tools
    def uncertain(*args, **kwargs):
        raise PaymentUnverified('private upstream diagnostic')
    monkeypatch.setattr(OrderAssistance, 'status', uncertain)
    result = post(actor_client(app, 'shopper'), '/api/assistant/help',
                  {'topic': 'payment', 'kind': 'qday', 'id': quote['id']})
    assert result.status_code == 409 and 'requires review' in result.json['error']
    assert 'private upstream' not in result.text


def test_unavailable_merchant_has_actionable_safe_fallback(account_tools, monkeypatch):
    from commerce.order_assistance import OrderAssistance, MerchantSupportUnavailable
    app, _, _, quote = account_tools
    def unavailable(*args, **kwargs):
        raise MerchantSupportUnavailable('private organization detail')
    monkeypatch.setattr(OrderAssistance, 'request_support', unavailable)
    data = {'consent': True, 'request_type': 'refund', 'reason': 'Please review', 'request_key': 'retry'}
    result = post(actor_client(app, 'shopper'), '/api/assistant/orders/goods/'+quote['id']+'/support', data)
    assert result.status_code == 503 and result.json['support_url'] == '/messenger'
    assert 'No request was sent' in result.json['error'] and 'private organization' not in result.text
