"""Old signed cookies preserve guest ownership only during an explicit cutover."""
import time

import pytest
from flask import session
from flask.sessions import SecureCookieSessionInterface

from tests.security.test_server_sessions import make_app
from web.auth import csrf_token, current_actor_id


def cutover_app(path):
    app, store = make_app(path)
    app.config['LEGACY_GUEST_CUTOVER_UNTIL'] = int(time.time()) + 600

    @app.get('/guest')
    def guest():
        return {'actor_id': current_actor_id(), 'csrf_token': csrf_token(), 'keys': sorted(session)}

    return app, store


def signed_cookie(app, data):
    return SecureCookieSessionInterface().get_signing_serializer(app).dumps(data)


def test_cutover_preserves_only_guest_identity_and_cannot_replay_after_logout(tmp_path):
    path = tmp_path / 'cutover.db'
    app, store = cutover_app(path)
    actor = 'a' * 32
    old = signed_cookie(app, {'actor_id': actor, 'csrf_token': 'old-csrf',
                             'firebase_session': 'untrusted-old-auth', 'merchant_authenticated_until': 9999999999})
    try:
        client = app.test_client()
        client.set_cookie('__session', old)
        response = client.get('/guest')
        assert response.json['actor_id'] == actor
        assert response.json['csrf_token'] != 'old-csrf'
        assert response.json['keys'] == ['actor_id', 'csrf_token']
        new = client.get_cookie('__session').value
        assert len(new) == 64 and new != old
        client.post('/logout')
        restarted, second = cutover_app(path)
        try:
            replay = restarted.test_client()
            replay.set_cookie('__session', old)
            assert replay.get('/guest').status_code == 409
            # The consumed legacy cookie is cleared; a new guest may start safely.
            assert replay.get_cookie('__session') is None
            assert replay.get('/guest').json['actor_id'] != actor
        finally:
            second.close()
    finally:
        store.close()


@pytest.mark.parametrize('invalid', ['disabled', 'expired-window', 'bad-signature', 'invalid-actor', 'expired-cookie'])
def test_cutover_rejects_untrusted_or_out_of_window_ownership(tmp_path, monkeypatch, invalid):
    app, store = cutover_app(tmp_path / 'cutover.db')
    actor = 'b' * 32
    cookie = signed_cookie(app, {'actor_id': actor})
    if invalid == 'disabled':
        app.config['LEGACY_GUEST_CUTOVER_UNTIL'] = 0
    elif invalid == 'expired-window':
        app.config['LEGACY_GUEST_CUTOVER_UNTIL'] = int(time.time()) - 1
    elif invalid == 'bad-signature':
        cookie += 'tampered'
    elif invalid == 'invalid-actor':
        cookie = signed_cookie(app, {'actor_id': '../forged'})
    elif invalid == 'expired-cookie':
        real_now = time.time()
        with monkeypatch.context() as patch:
            patch.setattr('itsdangerous.timed.time.time', lambda: real_now - 40 * 86400)
            cookie = signed_cookie(app, {'actor_id': actor})
    try:
        client = app.test_client()
        client.set_cookie('__session', cookie)
        assert client.get('/guest').json['actor_id'] != actor
    finally:
        store.close()


def test_cutover_admission_failure_does_not_consume_guest_ownership(tmp_path):
    app, store = cutover_app(tmp_path / 'cutover.db')
    app.config['SESSION_CREATIONS_PER_MINUTE'] = 1
    limits = app.extensions['shared_request_limits']
    limits.clock = lambda: 1200
    actor = 'c' * 32
    try:
        assert app.test_client().get('/guest').status_code == 200
        client = app.test_client()
        cookie = signed_cookie(app, {'actor_id': actor})
        client.set_cookie('__session', cookie)
        assert client.get('/guest').status_code == 429
        assert client.get_cookie('__session').value == cookie
        limits.clock = lambda: 1260
        assert client.get('/guest').json['actor_id'] == actor
    finally:
        store.close()


def test_old_cookie_cannot_authorize_post_or_skip_explicit_order_claim(tmp_path):
    from commerce.cart_service import CartService
    from commerce.catalog import Catalog
    from commerce.guest_order_claims import GuestOrderClaims
    from commerce.schemas import CartItem
    from commerce.storage import CommerceStorage
    from pathlib import Path
    from tests.commerce.test_cart_service import FakeConfig
    from tests.commerce.test_shopper_session_routes import FakeSessions
    from web.shopper_session import register_shopper_session

    app, store = cutover_app(tmp_path / 'cutover.db')
    storage = CommerceStorage(f'sqlite:///{tmp_path}/orders.db')
    claims = GuestOrderClaims(storage.engine)
    register_shopper_session(app, FakeSessions(), claims)
    actor = 'd' * 32
    catalog = Catalog(Path(__file__).resolve().parents[2] / 'config/merchant_catalog.json')
    quote = CartService(catalog, storage, FakeConfig()).create_quote(
        actor, [CartItem(sku='DP-LAMP-001', quantity=1)])
    row = storage.get_quote(quote.quote_id)
    attempt = storage.create_checkout_attempt(row.id, actor, 'cutover-claim', 'ORDER_CREATED')
    try:
        client = app.test_client()
        client.set_cookie('__session', signed_cookie(app, {'actor_id': actor, 'csrf_token': 'old-csrf'}))
        assert client.post('/api/shopper/session', json={'id_token': 'valid'},
                           headers={'X-CSRF-Token': 'old-csrf'}).status_code == 403
        csrf = client.get('/guest').json['csrf_token']
        assert client.post('/api/shopper/session', json={'id_token': 'valid'},
                           headers={'X-CSRF-Token': csrf}).status_code == 200
        assert not claims.has_access(attempt.id, 'opaque-actor-id')
        csrf = client.get('/guest').json['csrf_token']
        data = {'attempt_id': attempt.id, 'consent': False}
        assert client.post('/api/shopper/claim-order', json=data,
                           headers={'X-CSRF-Token': csrf}).status_code == 400
        data['consent'] = True
        assert client.post('/api/shopper/claim-order', json=data,
                           headers={'X-CSRF-Token': csrf}).json == {'claimed': True}
        assert claims.has_access(attempt.id, 'opaque-actor-id')
        preserved = storage.get_attempt(attempt.id)
        assert preserved.buyer_id == actor and preserved.status == 'ORDER_CREATED'
    finally:
        store.close()
        storage.engine.dispose()


def test_cutover_rolls_back_consumption_when_session_insert_fails(tmp_path, monkeypatch):
    from commerce.browser_sessions import legacy_guest_cutovers
    from sqlalchemy import select
    app, store = cutover_app(tmp_path / 'cutover.db')
    original = store._encode
    try:
        def broken(_):
            raise ValueError('isolated encryption failure')
        monkeypatch.setattr(store, '_encode', broken)
        with pytest.raises(ValueError, match='encryption failure'):
            store.migrate_guest('e' * 32, 'new-csrf', deadline=int(time.time()) + 600)
        with store.engine.connect() as connection:
            assert connection.execute(select(legacy_guest_cutovers)).first() is None
        monkeypatch.setattr(store, '_encode', original)
        token, _ = store.migrate_guest('e' * 32, 'new-csrf', deadline=int(time.time()) + 600)
        assert store.load(token)[0]['actor_id'] == 'e' * 32
    finally:
        store.close()
