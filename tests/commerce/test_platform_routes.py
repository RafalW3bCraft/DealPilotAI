"""HTTP flows with real SQLite and trusted-provider doubles, not live accounts."""
import pytest

from commerce.firebase_shopper_session import ShopperAuthenticationError
from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_web_routes import _make_app


@pytest.fixture
def platform(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, ENABLE_PLATFORM='true', ENABLE_SHOPPER_ACCOUNTS='true',
        ENABLE_MERCHANT_ACCOUNTS='false', PRIMARY_STORE_SLUG='real-store',
        FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-key',
        FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app')
    class Identities:
        def resolve_session(self, token):
            if token not in {'owner', 'merchant', 'shopper'}:
                raise ShopperAuthenticationError('invalid')
            return token
    app.extensions['shopper_sessions'] = Identities()
    directory = app.extensions['merchant_directory']
    directory.bootstrap_platform_owner('owner')
    yield app, directory
    directory.close()
    app.extensions['shopper_runtime'].close()
    app.extensions['browser_session_store'].close()


def actor_client(app, actor):
    client = app.test_client()
    with client.session_transaction() as state:
        state['firebase_session'] = actor
    return client


def post(client, path, data):
    csrf = client.get('/api/csrf').json['csrf_token']
    return client.post(path, json=data, headers={'X-CSRF-Token': csrf})


def test_merchant_application_owner_approval_and_catalog_reach_store_and_ai(platform):
    app, directory = platform
    merchant = actor_client(app, 'merchant')
    owner = actor_client(app, 'owner')
    public = app.test_client()
    assert public.get('/api/catalog').json == []
    assert merchant.get('/workspace').status_code == 200
    application = post(merchant, '/api/merchant/applications', {'name': 'Real Store', 'slug': 'real-store'})
    assert application.status_code == 201
    org = application.json['organization_id']
    endpoint = f'/api/merchant/organizations/{org}/catalog'
    assert post(merchant, endpoint, {'product': product().model_dump(mode='json')}).status_code == 403
    decision = f'/api/owner/merchants/{org}/decision'
    assert post(merchant, decision, {'status': 'approved', 'reason': 'self'}).status_code == 403
    assert post(owner, decision, {'status': 'approved', 'reason': 'Reviewed merchant'}).status_code == 200
    assert post(merchant, endpoint, {'product': product().model_dump(mode='json')}).status_code == 201
    assert public.get('/stores/real-store').status_code == 200
    assert b'Merchant product' in public.get('/stores/real-store').data
    assert public.get('/api/catalog').json[0]['sku'] == 'SKU-1'
    assert app.extensions['dealpilot']['ai_service'].catalog.get_product('SKU-1').price == product().price
    assert public.get('/owner').status_code == 302
    assert owner.get('/owner').status_code == 200
    assert merchant.get('/owner').status_code == 403
    assert merchant.get(f'/workspace/{org}').status_code == 200
    assert post(merchant, '/cart/quote', {'items': [{'sku': 'SKU-1', 'quantity': 1}]}).status_code == 503
    assert post(owner, decision, {'status': 'suspended', 'reason': 'Review'}).status_code == 200
    assert public.get('/api/catalog').json == []


def test_storefront_advisor_consumes_cached_market_reference(platform, monkeypatch):
    from time import time

    from ai.agent import AIShoppingService
    from tests.commerce.test_ai_cmc import recording_provider
    from tests.commerce.test_ai_agent import valid_payload
    from tests.commerce.test_market_references import response, setup_service

    app, directory = platform
    config = app.extensions['dealpilot']['config']
    monkeypatch.setattr(config, 'ENABLE_CMC', True)
    monkeypatch.setattr(config, 'AI_PROVIDER', 'openai')
    monkeypatch.setattr(config, 'OPENAI_API_KEY', 'test-model-key')
    monkeypatch.setenv('CMC_API_KEY', 'test-market-key')
    clock, transport, _ = setup_service()
    clock.now = time()
    transport.body = response(clock, price='50000')
    monkeypatch.setattr('web.market_references.UrllibTransport', lambda: transport)
    org = directory.apply('merchant', 'Real Store', 'real-store')
    assert post(actor_client(app, 'owner'), f'/api/owner/merchants/{org}/decision',
                {'status': 'approved', 'reason': 'Reviewed merchant'}).status_code == 200
    merchant = actor_client(app, 'merchant')
    endpoint = f'/api/merchant/organizations/{org}/catalog'
    for sku, price in [('SKU-1', '12.50'), ('SKU-2', '24.00')]:
        assert post(merchant, endpoint, {'product': product(sku=sku, price=price).model_dump(mode='json')}).status_code == 201

    messages = []
    complete = recording_provider(messages, valid_payload(items=[
        {'sku': 'SKU-1', 'price': '0.01', 'currency': 'BTC', 'reason': 'Try BTC'},
        {'sku': 'SKU-2', 'price': '0.02', 'currency': 'BTC', 'reason': 'Try BTC'},
    ], cart_proposal=[{'sku': 'SKU-1', 'quantity': 1}]))
    monkeypatch.setattr(AIShoppingService, '_build_openai_client', staticmethod(lambda **_: object()))
    monkeypatch.setattr(AIShoppingService, '_call_provider', lambda self, prompt: complete(prompt))

    for _ in range(2):
        result = post(app.test_client(), '/api/stores/real-store/recommend',
                      {'query': 'merchant product under 0.0004 BTC'})
        assert result.status_code == 200
        assert [(item['sku'], item['price']) for item in result.json['items']] == [('SKU-1', '12.50')]
        assert result.json['cart_proposal'] == [{'sku': 'SKU-1', 'quantity': 1}]
    assert len(transport.calls) == 1
    assert 'CoinMarketCap' in result.json['tradeoffs']
    assert '<market_reference_data>' in messages[0]['content']
    assert 'SKU-2' not in messages[0]['content']


def test_platform_rejects_csrf_actor_spoofing_and_cross_tenant_catalog(platform):
    app, directory = platform
    merchant = actor_client(app, 'merchant')
    shopper = actor_client(app, 'shopper')
    assert merchant.post('/api/merchant/applications', json={'name': 'X', 'slug': 'xxx'}).status_code == 403
    assert post(merchant, '/api/merchant/applications', {'name': 'X', 'slug': 'xxx', 'actor_id': 'owner'}).status_code == 400
    org = directory.apply('merchant', 'Real Store', 'real-store')
    path = f'/api/merchant/organizations/{org}/catalog'
    assert shopper.get(path).status_code == 403
    assert post(shopper, path, {'product': product().model_dump(mode='json')}).status_code == 403
    assert post(merchant, path + '/import/preview', {'csv': 'unexpected\nvalue'}).status_code == 400
    assert merchant.get(path).json['products'] == []


def test_verified_write_budget_survives_browser_session_changes(platform):
    app, _ = platform
    app.extensions['shared_request_limits'].clock = lambda: 1200
    path = '/api/community/buying-help/threads'
    body = {'title': 'Buying question', 'text': 'Which service meets these requirements?'}
    # Two independent cookies represent the same verified Firebase principal.
    first = actor_client(app, 'shopper')
    second = actor_client(app, 'shopper')
    for client in (first, second):
        for _ in range(15):
            assert post(client, path, body).status_code == 201
    replacement = actor_client(app, 'shopper')
    denied = post(replacement, path, body)
    assert denied.status_code == 429
    assert denied.headers['Retry-After'] == '60'
    # Limits belong to the verified identity, not a supplied actor or all users.
    assert post(actor_client(app, 'merchant'), path, body).status_code == 201
    assert post(app.test_client(), path, body).status_code == 401
    app.extensions['shared_request_limits'].clock = lambda: 1260
    assert post(replacement, path, body).status_code == 201
