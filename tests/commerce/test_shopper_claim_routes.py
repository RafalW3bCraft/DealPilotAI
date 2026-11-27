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


@pytest.fixture
def setup(tmp_path):
    storage = CommerceStorage(f'sqlite:///{tmp_path}/claim.db')
    cart = CartService(Catalog(Path(__file__).resolve().parents[2] / 'config/merchant_catalog.json'), storage, FakeConfig())
    quote = cart.create_quote('guest-owner', [CartItem(sku='DP-LAMP-001', quantity=1)])
    attempt = storage.create_checkout_attempt(storage.get_quote(quote.quote_id).id, 'guest-owner', 'request-a', 'ORDER_CREATED')
    claims = GuestOrderClaims(storage.engine)
    app = Flask(__name__)
    app.secret_key = 'isolated-test-session-secret'
    register_shopper_session(app, FakeSessions(), claims)
    app.add_url_rule('/csrf', view_func=lambda: {'csrf_token': csrf_token()})
    yield app, claims, attempt.id
    storage.engine.dispose()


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
    data = {'attempt_id': attempt_id, 'consent': True}
    assert client.post('/api/shopper/claim-order', json=data, headers=headers).status_code == 404
    client.set_cookie('shopper_session', 'revoked', secure=True)
    assert client.post('/api/shopper/claim-order', json=data, headers=headers).status_code == 401
    assert not claims.has_access(attempt_id, 'opaque-actor-id')
