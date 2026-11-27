"""Public setup state never implies a payment or a provider verification."""
from tests.security.test_web_security import _make_app
from tests.commerce.test_platform_routes import platform  # noqa: F401


def test_public_capabilities_are_honest_and_do_not_leak_configuration(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path)
    client = app.test_client()
    response = client.get('/integrations')
    assert response.status_code == 200
    text = response.get_data(as_text=True)
    assert 'Payments stay under your control' in text
    assert 'No crypto transfers are enabled' in text
    assert 'Configuration is not transaction evidence' in text
    assert 'Owner access unavailable' not in client.get('/shop').get_data(as_text=True)
    assert 'Content-Security-Policy' in response.headers
    assert response.headers['Cache-Control'] == 'no-store'
    for secret in ('COMMERCE_DATABASE_URL', 'FLASK_SECRET_KEY', 'FEATHERLESS_API_KEY'):
        assert secret not in text


def test_enabled_platform_navigation_and_setup(platform):
    app, _ = platform
    client = app.test_client()
    page = client.get('/integrations').get_data(as_text=True)
    assert 'Email accounts available' in page
    assert 'Apply for a merchant store' in page
    assert 'href="/shopper/account"' in page
    assert client.get('/shopper/account').status_code == 200


def test_platform_browsing_survives_all_payment_switches_off(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, DEMO_MODE='true', ENABLE_MERCHANT_CHECKOUT='false',
        ENABLE_EXTERNAL_AFFILIATE='false', ENABLE_PLATFORM='true',
        ENABLE_SHOPPER_ACCOUNTS='true', ENABLE_MERCHANT_ACCOUNTS='false',
        FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-key',
        FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app')
    client = app.test_client()
    for path in ('/', '/shop', '/platform', '/integrations', '/shopper/account', '/stores', '/offers'):
        assert client.get(path).status_code == 200, path
    assert client.get('/api/catalog').json == []
    csrf = client.get('/api/csrf').json['csrf_token']
    assert client.post('/cart/quote', json={'items': [{'sku': 'UNKNOWN', 'quantity': 1}]},
        headers={'X-CSRF-Token': csrf}).status_code == 503
