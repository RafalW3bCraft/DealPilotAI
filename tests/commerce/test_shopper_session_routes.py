"""Local route contract with fake provider, never a live authentication test."""
import pytest
from flask import Flask

from commerce.firebase_shopper_session import ShopperAuthenticationError
from web.auth import csrf_token
from web.shopper_session import register_shopper_session
from web.server_session import configure_browser_sessions


class FakeSessions:
    def create_session(self, token):
        if token != 'valid':
            raise ShopperAuthenticationError('invalid')
        return 'signed-session'

    def resolve_session(self, cookie):
        if cookie != 'signed-session':
            raise ShopperAuthenticationError('invalid')
        return 'opaque-actor-id'


@pytest.fixture
def app(tmp_path):
    app = Flask(__name__)
    app.secret_key = 'isolated-session-test-secret'
    store = configure_browser_sessions(app, f'sqlite:///{tmp_path}/browser.db')
    register_shopper_session(app, FakeSessions())
    app.add_url_rule('/csrf', view_func=lambda: {'csrf_token': csrf_token()})
    yield app
    store.close()


def test_login_csrf_secure_cookie_me_and_logout(app):
    client = app.test_client()
    assert client.post('/api/shopper/session', json={'id_token': 'valid'}).status_code == 403
    csrf = client.get('/csrf').json['csrf_token']
    response = client.post('/api/shopper/session', json={'id_token': 'valid'}, headers={'X-CSRF-Token': csrf})
    assert response.status_code == 200
    csrf = client.get('/csrf').json['csrf_token']
    assert response.headers['Cache-Control'] == 'no-store'
    cookie = response.headers.getlist('Set-Cookie')[0]
    assert 'Secure' in cookie and 'HttpOnly' in cookie and 'SameSite=Lax' in cookie
    assert client.get('/api/shopper/session').json == {'authenticated': True}
    assert app.test_client().get('/api/shopper/session').status_code == 401
    assert client.post('/api/shopper/logout', json={}).status_code == 403
    assert client.post('/api/shopper/logout', json={}, headers={'X-CSRF-Token': csrf}).status_code == 200
    assert client.get('/api/shopper/session').status_code == 401


def test_invalid_session_and_bad_requests_fail_closed(app):
    client = app.test_client()
    csrf = client.get('/csrf').json['csrf_token']
    header = {'X-CSRF-Token': csrf}
    assert client.post('/api/shopper/session', json={'id_token': 'wrong'}, headers=header).status_code == 401
    assert client.post('/api/shopper/session', json={'id_token': 'valid', 'actor_id': 'forged'}, headers=header).status_code == 400
    with client.session_transaction() as state:
        state['firebase_session'] = 'revoked'
    assert client.get('/api/shopper/session').status_code == 401


def test_shopper_auth_page_requires_explicit_public_configuration(tmp_path):
    app = Flask(__name__, template_folder='../../templates', static_folder='../../static')
    app.secret_key = 'isolated-session-test-secret'
    store = configure_browser_sessions(app, f'sqlite:///{tmp_path}/browser.db')
    config = {'apiKey': 'public-test-key', 'authDomain': 'test.firebaseapp.com',
              'projectId': 'test-project', 'appId': 'test-app'}
    register_shopper_session(app, FakeSessions(), web_config=config)
    response = app.test_client().get('/shopper/account')
    assert response.status_code == 200
    assert response.headers['Cache-Control'] == 'no-store'
    assert b'Create account' in response.data
    assert b'Forgot password' in response.data
    assert b'public-test-key' in response.data
    store.close()


def test_shopper_auth_page_is_unavailable_without_configuration(app):
    assert app.test_client().get('/shopper/account').status_code == 404


def test_shopper_page_rejects_invalid_or_mismatched_firebase_configuration(tmp_path):
    from types import SimpleNamespace
    app = Flask(__name__)
    app.secret_key = 'isolated-session-test-secret'
    store = configure_browser_sessions(app, f'sqlite:///{tmp_path}/browser.db')
    with pytest.raises(ValueError):
        register_shopper_session(app, SimpleNamespace(project_id='expected'), web_config={
            'apiKey': 'public-key', 'authDomain': 'test.firebaseapp.com',
            'projectId': 'another', 'appId': 'test-app',
        })
    with pytest.raises(ValueError):
        register_shopper_session(app, FakeSessions(), web_config={'apiKey': 'incomplete'})
    store.close()
