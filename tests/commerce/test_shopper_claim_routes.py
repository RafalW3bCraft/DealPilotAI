"""Claim route with real storage and fake authenticated identities."""
from pathlib import Path

import pytest
from flask import Flask

from commerce.cart_service import CartService
from commerce.catalog import Catalog
from commerce.guest_order_claims import GuestOrderClaims
from commerce.schemas import CartItem
from commerce.storage import CommerceStorage
from tests.commerce.test_cart_service import FakeConfig
from tests.commerce.test_shopper_session_routes import FakeSessions
from web.auth import csrf_token
from web.shopper_session import register_shopper_session
from web.server_session import configure_browser_sessions


@pytest.fixture
def setup(tmp_path):
    storage = CommerceStorage(f'sqlite:///{tmp_path}/claim.db')
    cart = CartService(Catalog(Path(__file__).resolve().parents[2] / 'config/merchant_catalog.json'), storage, FakeConfig())
    quote = cart.create_quote('guest-owner', [CartItem(sku='DP-LAMP-001', quantity=1)])
    attempt = storage.create_checkout_attempt(storage.get_quote(quote.quote_id).id, 'guest-owner', 'request-a', 'ORDER_CREATED')
    claims = GuestOrderClaims(storage.engine)
    app = Flask(__name__)
    app.secret_key = 'isolated-test-session-secret'
    browser_store = configure_browser_sessions(app, f'sqlite:///{tmp_path}/browser.db')
    register_shopper_session(app, FakeSessions(), claims)
    app.add_url_rule('/csrf', view_func=lambda: {'csrf_token': csrf_token()})
    yield app, claims, attempt.id
    storage.engine.dispose()
    browser_store.close()


def test_explicit_claim_requires_csrf_account_and_server_owned_guest(setup):
    app, claims, attempt_id = setup
    client = app.test_client()
    with client.session_transaction() as session:
        session['actor_id'] = 'guest-owner'
    csrf = client.get('/csrf').json['csrf_token']
    data = {'attempt_id': attempt_id, 'consent': True}
    assert client.post('/api/shopper/claim-order', json=data).status_code == 403
    headers = {'X-CSRF-Token': csrf}
    assert client.post('/api/shopper/claim-order', json=data, headers=headers).status_code == 401
    assert client.post('/api/shopper/session', json={'id_token': 'valid'}, headers=headers).status_code == 200
    headers = {'X-CSRF-Token': client.get('/csrf').json['csrf_token']}
    assert client.post('/api/shopper/claim-order', json={**data, 'actor_id': 'forged'}, headers=headers).status_code == 400
    assert client.post('/api/shopper/claim-order', json={'attempt_id': attempt_id, 'consent': False}, headers=headers).status_code == 400
    response = client.post('/api/shopper/claim-order', json=data, headers=headers)
    assert response.status_code == 200 and response.json['claimed'] is True
    assert claims.has_access(attempt_id, 'opaque-actor-id')
    assert client.post('/api/shopper/claim-order', json=data, headers=headers).json['claimed'] is False


def test_other_guest_and_expired_account_cannot_claim(setup):
    app, claims, attempt_id = setup
    client = app.test_client()
    with client.session_transaction() as session:
        session['actor_id'] = 'another-guest'
    headers = {'X-CSRF-Token': client.get('/csrf').json['csrf_token']}
    client.post('/api/shopper/session', json={'id_token': 'valid'}, headers=headers)
    headers = {'X-CSRF-Token': client.get('/csrf').json['csrf_token']}
    data = {'attempt_id': attempt_id, 'consent': True}
    assert client.post('/api/shopper/claim-order', json=data, headers=headers).status_code == 404
    with client.session_transaction() as state:
        state['firebase_session'] = 'revoked'
    assert client.post('/api/shopper/claim-order', json=data, headers=headers).status_code == 401
    assert not claims.has_access(attempt_id, 'opaque-actor-id')


def test_claimed_order_is_readable_only_by_verified_account_without_reconciliation(monkeypatch, tmp_path):
    from tests.commerce.test_web_routes import _make_app
    app = _make_app(monkeypatch, tmp_path, DEMO_MODE='false')
    services = app.extensions['dealpilot']
    storage = services['storage']
    assert services['catalog'].list_products() == []
    # Seed a historical order explicitly in this isolated test. Non-demo app
    # startup must not obtain test products from the repository JSON catalog.
    cart = CartService(Catalog(Path(__file__).resolve().parents[2] / 'config/merchant_catalog.json'),
                       storage, FakeConfig())
    quote = cart.create_quote('guest-owner', [CartItem(sku='DP-LAMP-001', quantity=1)])
    attempt = storage.create_checkout_attempt(storage.get_quote(quote.quote_id).id, 'guest-owner', 'request-b', 'ORDER_CREATED')
    claims = GuestOrderClaims(storage.engine)
    sessions = FakeSessions()
    browser_store = configure_browser_sessions(app, f'sqlite:///{tmp_path}/browser.db')
    register_shopper_session(app, sessions, claims)
    app.extensions['shopper_sessions'] = sessions
    app.extensions['shopper_claims'] = claims
    class Reconciler:
        def __init__(self):
            self.calls = 0
        def reconcile(self, _):
            self.calls += 1
    reconciler = Reconciler()
    services['checkout_service'] = reconciler
    owner = app.test_client()
    with owner.session_transaction() as browser:
        browser['actor_id'] = 'guest-owner'
    csrf = owner.get('/api/csrf').json['csrf_token']
    headers = {'X-CSRF-Token': csrf}
    assert owner.post('/api/shopper/session', json={'id_token': 'valid'}, headers=headers).status_code == 200
    headers = {'X-CSRF-Token': owner.get('/api/csrf').json['csrf_token']}
    assert owner.post('/api/shopper/claim-order', json={'attempt_id': attempt.id, 'consent': True}, headers=headers).status_code == 200
    new_browser = app.test_client()
    with new_browser.session_transaction() as state:
        state['firebase_session'] = 'signed-session'
    assert new_browser.get(f'/orders/{attempt.id}').status_code == 200
    assert new_browser.get(f'/orders/{attempt.id}/status.json').status_code == 200
    assert reconciler.calls == 0
    stranger = app.test_client()
    assert stranger.get(f'/orders/{attempt.id}/status.json').status_code == 404
    with new_browser.session_transaction() as state:
        state['firebase_session'] = 'revoked'
    assert new_browser.get(f'/orders/{attempt.id}/status.json').status_code == 404
    assert reconciler.calls == 0
    browser_store.close()
