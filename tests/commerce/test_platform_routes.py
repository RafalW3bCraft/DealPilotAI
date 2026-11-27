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
