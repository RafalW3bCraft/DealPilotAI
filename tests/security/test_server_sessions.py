"""Security behavior of the shared browser session, without a live identity provider."""
from flask import Flask, session
import pytest
from sqlalchemy import select

from commerce.browser_sessions import BrowserSessionStore, SessionConflict, browser_sessions
from web.server_session import configure_browser_sessions


def make_app(path, now=None):
    app = Flask(__name__)
    app.secret_key = 'isolated-test-encryption-secret-with-enough-entropy'
    app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_NAME='__session')
    store = configure_browser_sessions(app, 'sqlite:///' + str(path))
    if now is not None:
        store.clock = now

    @app.get('/session')
    def read():
        session.setdefault('guest', 'original-guest')
        return {'guest': session['guest'], 'authenticated': 'firebase_session' in session}

    @app.post('/login')
    def login():
        app.session_interface.regenerate(session)
        session['firebase_session'] = 'secret-provider-credential'
        return {'authenticated': True}

    @app.post('/logout')
    def logout():
        app.session_interface.regenerate(session)
        session.clear()
        return {'authenticated': False}

    return app, store


def test_opaque_encrypted_session_restart_rotation_and_replay(tmp_path):
    path = tmp_path / 'sessions.db'
    app, store = make_app(path)
    try:
        client = app.test_client()
        client.get('/session')
        old = client.get_cookie('__session').value
        response = client.post('/login')
        new = client.get_cookie('__session').value
        assert old != new and len(new) == 64
        assert 'secret-provider-credential' not in str(response.headers)
        assert 'Secure' in response.headers['Set-Cookie']
        with store.engine.connect() as connection:
            rows = connection.execute(select(browser_sessions)).mappings().all()
        assert len(rows) == 1
        assert rows[0]['token_hash'] != new
        assert 'secret-provider-credential' not in rows[0]['payload']
        restarted, second = make_app(path)
        try:
            other = restarted.test_client()
            other.set_cookie('__session', new)
            assert other.get('/session').json['authenticated'] is True
            other.post('/logout')
            replay = app.test_client()
            replay.set_cookie('__session', new)
            assert replay.get('/session').json['authenticated'] is False
            replay.set_cookie('__session', old)
            assert replay.get('/session').json['authenticated'] is False
        finally:
            second.close()
    finally:
        store.close()


def test_expired_tampered_and_wrong_key_sessions_do_not_authenticate(tmp_path):
    clock = [1000]
    app, store = make_app(tmp_path / 'sessions.db', lambda: clock[0])
    try:
        client = app.test_client()
        client.post('/login')
        token = client.get_cookie('__session').value
        clock[0] += 3601
        assert client.get('/session').json['authenticated'] is False
        assert store.load(token) is None
        assert store.load('forged') is None
        client.post('/login')
        token = client.get_cookie('__session').value
        wrong = BrowserSessionStore('sqlite:///' + str(tmp_path / 'sessions.db'),
                                    'different-test-secret', clock=lambda: clock[0])
        try:
            assert wrong.load(token) is None
        finally:
            wrong.close()
    finally:
        store.close()


def test_inflight_request_cannot_resurrect_revoked_session(tmp_path):
    app, store = make_app(tmp_path / 'sessions.db')
    try:
        token, version = store.create({'guest': 'guest'})
        store.revoke(token)
        with pytest.raises(SessionConflict):
            store.save(token, version, {'firebase_session': 'stale-token'})
        assert store.load(token) is None
    finally:
        store.close()


def test_concurrent_updates_do_not_overwrite_session_state(tmp_path):
    app, store = make_app(tmp_path / 'sessions.db')
    try:
        token, version = store.create({'guest': 'guest'})
        store.save(token, version, {'guest': 'guest', 'csrf_token': 'new'})
        with pytest.raises(SessionConflict):
            store.save(token, version, {'guest': 'guest', 'csrf_token': 'old'})
        assert store.load(token)[0]['csrf_token'] == 'new'
    finally:
        store.close()


def test_shopper_tokens_never_reach_browser_and_old_session_cannot_replay(tmp_path):
    from web.auth import csrf_token
    from web.shopper_session import register_shopper_session
    from tests.commerce.test_shopper_session_routes import FakeSessions
    app, store = make_app(tmp_path / 'browser.db')
    register_shopper_session(app, FakeSessions())
    app.add_url_rule('/csrf', view_func=lambda: {'csrf_token': csrf_token()})
    try:
        client = app.test_client()
        csrf = client.get('/csrf').json['csrf_token']
        before = client.get_cookie('__session').value
        result = client.post('/api/shopper/session', json={'id_token': 'valid'},
                             headers={'X-CSRF-Token': csrf})
        assert result.status_code == 200
        after = client.get_cookie('__session').value
        assert before != after
        assert client.get_cookie('shopper_session') is None
        assert 'signed-session' not in str(result.headers)
        assert client.get('/api/shopper/session').json['authenticated'] is True
        assert client.get('/csrf').json['csrf_token'] != csrf
        stolen = app.test_client()
        stolen.set_cookie('__session', before)
        assert stolen.get('/api/shopper/session').status_code == 401
        csrf = client.get('/csrf').json['csrf_token']
        client.post('/api/shopper/logout', json={}, headers={'X-CSRF-Token': csrf})
        stolen.set_cookie('__session', after)
        assert stolen.get('/api/shopper/session').status_code == 401
    finally:
        store.close()


def test_session_admission_is_shared_and_does_not_block_existing_sessions(tmp_path):
    first, store = make_app(tmp_path / 'browser.db')
    second, other = make_app(tmp_path / 'browser.db')
    first.config['SESSION_CREATIONS_PER_MINUTE'] = 2
    second.config['SESSION_CREATIONS_PER_MINUTE'] = 2
    try:
        existing = first.test_client()
        assert existing.get('/session').status_code == 200
        assert second.test_client().get('/session').status_code == 200
        denied = second.test_client().get('/session')
        assert denied.status_code == 429 and denied.headers['Retry-After'] == '60'
        assert '__session=' not in str(denied.headers)
        assert existing.get('/session').status_code == 200
        assert existing.post('/login').status_code == 200
    finally:
        store.close()
        other.close()
