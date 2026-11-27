"""Even disabled account routes must not be cached by Hosting ahead of activation."""
from tests.commerce.test_web_routes import _make_app


def test_disabled_accounts_errors_and_storefront_have_baseline_headers(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, ENABLE_PLATFORM='false', ENABLE_SHOPPER_ACCOUNTS='false')
    client = app.test_client()
    for path in ['/shop', '/api/catalog', '/api/shopper/session', '/shopper/account',
                 '/community', '/messenger', '/missing-page']:
        response = client.get(path)
        assert response.headers.get('X-Content-Type-Options') == 'nosniff'
        assert response.headers.get('X-Frame-Options') == 'DENY'
        assert response.headers.get('Referrer-Policy') == 'no-referrer'
        if path != '/shop':
            assert response.headers.get('Cache-Control') == 'no-store'


def test_platform_csp_is_preserved_and_static_assets_remain_cacheable(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, ENABLE_PLATFORM='false', ENABLE_SHOPPER_ACCOUNTS='false')
    # Applying baseline middleware must never remove a stronger route policy.
    from flask import jsonify
    @app.get('/workspace/header-check')
    def protected():
        response = jsonify(ok=True)
        response.headers['Content-Security-Policy'] = "default-src 'self'"
        return response
    client = app.test_client()
    asset = client.get('/static/css/dealpilot.css')
    assert asset.status_code == 200
    assert asset.headers.get('Cache-Control') != 'no-store'
    response = client.get('/workspace/header-check')
    assert response.headers.get('Content-Security-Policy') == "default-src 'self'"
    assert response.headers.get('Cache-Control') == 'no-store'
