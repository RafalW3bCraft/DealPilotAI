"""The shared merchant credential is limited to the explicitly labeled demo."""
import time

import pytest

from tests.commerce.test_web_routes import _csrf, _make_app


@pytest.fixture
def legacy_app(monkeypatch, tmp_path):
    return _make_app(
        monkeypatch, tmp_path, DEMO_MODE='false',
        DASHBOARD_TOKEN='test-shared-token', ENABLE_MERCHANT_CHECKOUT='true',
    )


@pytest.fixture(params=['bearer', 'session'])
def legacy_client(legacy_app, request):
    client = legacy_app.test_client()
    headers = {}
    if request.param == 'bearer':
        headers['Authorization'] = 'Bearer test-shared-token'
    else:
        with client.session_transaction() as session:
            session['merchant_authenticated_until'] = int(time.time()) + 600
    return client, headers


def test_legacy_credentials_cannot_view_global_order(legacy_app, legacy_client, monkeypatch):
    import web.commerce_routes as routes

    monkeypatch.setattr(routes, '_fetch_attempt', lambda storage, key: {
        'attempt_id': 7, 'buyer_id': 'another-buyer', 'status': 'AWAITING_BUYER_APPROVAL',
    })
    monkeypatch.setattr(routes, '_fetch_capture', lambda storage, key: None)
    client, headers = legacy_client
    assert client.get('/orders/7/status.json', headers=headers).status_code == 404


def test_legacy_credentials_cannot_recover_global_order(legacy_app, legacy_client):
    class Checkout:
        calls = []

        def recover_created_order(self, *args):
            self.calls.append(args)
            return {'status': 'ORDER_CREATED'}

    checkout = Checkout()
    legacy_app.extensions['dealpilot']['checkout_service'] = checkout
    client, headers = legacy_client
    headers['X-CSRF-Token'] = _csrf(client)
    response = client.post('/merchant/orders/7/recover', json={'paypal_order_id': 'ORDER123'}, headers=headers)
    assert response.status_code in (401, 403, 404)
    assert checkout.calls == []


@pytest.mark.parametrize('path', ['/merchant', '/api/users'])
def test_legacy_credentials_cannot_open_privileged_views(legacy_client, path):
    client, headers = legacy_client
    assert client.get(path, headers=headers).status_code in (401, 403, 404)


def test_shared_token_login_does_not_create_nondemo_session(legacy_app):
    client = legacy_app.test_client()
    response = client.post('/merchant/login', data={
        'csrf_token': _csrf(client), 'token': 'test-shared-token',
    })
    assert response.status_code in (401, 403, 404)
    with client.session_transaction() as session:
        assert 'merchant_authenticated_until' not in session


def test_demo_shared_token_still_allows_dashboard(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, DASHBOARD_TOKEN='demo-token')
    client = app.test_client()
    assert client.get('/merchant', headers={'Authorization': 'Bearer demo-token'}).status_code == 200


def test_nondemo_checkout_fails_closed_until_inventory_is_authoritative(legacy_app):
    class Checkout:
        calls = []
        def start_checkout(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            return {'attempt_id': 1}
    checkout=Checkout()
    legacy_app.extensions['dealpilot']['checkout_service']=checkout
    client=legacy_app.test_client()
    response=client.post('/checkout/start',json={'quote_id':'q','csrf_token':_csrf(client)})
    assert response.status_code==503
    assert checkout.calls==[]


@pytest.mark.parametrize('path',['/api/stats','/api/deals'])
def test_nondemo_global_commerce_metrics_are_not_public(legacy_app,path):
    assert legacy_app.test_client().get(path).status_code in (401,403,404)
