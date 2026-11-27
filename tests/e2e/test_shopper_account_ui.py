"""Browser UI contract uses SDK doubles; no Firebase account or email is created."""
import threading
from pathlib import Path

import pytest
from flask import Flask
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from tests.commerce.test_shopper_session_routes import FakeSessions
from web.auth import csrf_token
from web.shopper_session import register_shopper_session
from web.server_session import configure_browser_sessions


@pytest.fixture
def server(tmp_path):
    root = Path(__file__).resolve().parents[2]
    app = Flask(__name__, template_folder=str(root / 'templates'), static_folder=str(root / 'static'))
    app.secret_key = 'isolated-test-session-secret'
    store = configure_browser_sessions(app, f'sqlite:///{tmp_path}/browser.db')
    config = {'apiKey': 'public-test-key', 'authDomain': 'test.firebaseapp.com',
              'projectId': 'test-project', 'appId': 'test-app'}
    register_shopper_session(app, FakeSessions(), web_config=config)
    app.add_url_rule('/api/csrf', view_func=lambda: {'csrf_token': csrf_token()})
    http = make_server('127.0.0.1', 0, app, threaded=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{http.server_port}'
    http.shutdown()
    thread.join(timeout=5)
    store.close()


def test_registration_verification_signin_recovery_and_logout(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        headers = {'Access-Control-Allow-Origin': '*'}
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers,
                       body='export function initializeApp(config) { return config; }'))
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers, body='''
export function getAuth() { return {}; }
export const inMemoryPersistence = {};
export async function setPersistence() {}
const user = () => ({emailVerified: window.__verified === true, getIdToken: async () => 'valid'});
export async function createUserWithEmailAndPassword() { return {user: user()}; }
export async function signInWithEmailAndPassword() { return {user: user()}; }
export async function sendEmailVerification() { window.__verificationCount = (window.__verificationCount || 0) + 1; }
export async function sendPasswordResetEmail() { window.__resetSent = true; }
export async function signOut() {}
'''))
        page.goto(server + '/shopper/account')
        page.get_by_label('Email').fill('shopper@example.org')
        page.get_by_label('Password').fill('long-test-password')
        page.get_by_role('button', name='Create account').click()
        expect(page.locator('#shopper-message')).to_contain_text('Check your email')
        assert page.evaluate('window.__verificationCount') == 1
        page.get_by_label('Password').fill('long-test-password')
        page.get_by_role('button', name='Resend verification email').click()
        expect(page.locator('#shopper-message')).to_contain_text('Verification email requested')
        assert page.evaluate('window.__verificationCount') == 2
        page.get_by_label('Password').fill('long-test-password')
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.locator('#shopper-message')).to_contain_text('Verify your email')
        assert page.request.get(server + '/api/shopper/session').status == 401
        page.evaluate('window.__verified = true')
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.locator('#shopper-message')).to_contain_text('Signed in')
        assert page.request.get(server + '/api/shopper/session').status == 200
        page.get_by_role('button', name='Sign out').click()
        expect(page.locator('#shopper-message')).to_contain_text('Signed out')
        assert page.request.get(server + '/api/shopper/session').status == 401
        page.get_by_role('button', name='Forgot password').click()
        expect(page.locator('#shopper-message')).to_contain_text('If an account exists')
        assert page.evaluate('window.__resetSent') is True
        browser.close()


def test_shopper_registration_explains_weak_password_and_provider_failure(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        headers = {'Access-Control-Allow-Origin': '*'}
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers,
                       body='export function initializeApp(config) { return config; }'))
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers, body='''
export function getAuth() { return {}; }
export const inMemoryPersistence = {};
export async function setPersistence() {}
export async function createUserWithEmailAndPassword() { throw {code: 'auth/network-request-failed'}; }
export async function signInWithEmailAndPassword() {}
export async function sendEmailVerification() {}
export async function sendPasswordResetEmail() {}
export async function signOut() {}
'''))
        page.goto(server + '/shopper/account')
        page.get_by_label('Email').fill('shopper@example.org')
        page.get_by_label('Password').fill('short')
        page.get_by_role('button', name='Create account').click()
        expect(page.locator('#shopper-message')).to_contain_text('at least 12 characters')
        page.get_by_label('Password').fill('a-long-test-password')
        page.get_by_role('button', name='Create account').click()
        expect(page.locator('#shopper-message')).to_contain_text('network')
        browser.close()


def test_signin_does_not_claim_success_when_session_cannot_be_read(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        headers = {'Access-Control-Allow-Origin': '*'}
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers,
                       body='export function initializeApp(config) { return config; }'))
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers, body='''
export function getAuth() { return {}; }
export const inMemoryPersistence = {};
export async function setPersistence() {}
export async function signInWithEmailAndPassword() { return {user: {emailVerified: true, getIdToken: async () => 'valid'}}; }
export async function createUserWithEmailAndPassword() {}
export async function sendEmailVerification() {}
export async function sendPasswordResetEmail() {}
export async function signOut() {}
'''))
        def session_route(route):
            if route.request.method == 'GET':
                route.fulfill(status=401, json={'authenticated': False})
            else:
                route.continue_()
        page.route('**/api/shopper/session', session_route)
        page.goto(server + '/shopper/account')
        page.get_by_label('Email').fill('shopper@example.org')
        page.get_by_label('Password').fill('long-test-password')
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.locator('#shopper-message')).to_contain_text('session could not be confirmed')
        expect(page.get_by_role('button', name='Sign out')).to_be_hidden()
        browser.close()


def test_account_explains_sdk_load_failure_without_dead_controls(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route('https://www.gstatic.com/firebasejs/**', lambda route: route.abort())
        page.goto(server + '/shopper/account')
        expect(page.locator('#shopper-message')).to_contain_text('could not load')
        expect(page.get_by_role('button', name='Sign in', exact=True)).to_be_disabled()
        expect(page.get_by_role('button', name='Reload account service')).to_be_visible()
        browser.close()


def test_existing_session_is_confirmed_after_reload_without_firebase_password(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        csrf = page.request.get(server + '/api/csrf').json()['csrf_token']
        response = page.request.post(server + '/api/shopper/session', data={'id_token': 'valid'},
                                    headers={'X-CSRF-Token': csrf})
        assert response.status == 200
        page.route('https://www.gstatic.com/firebasejs/**', lambda route: route.abort())
        page.goto(server + '/shopper/account')
        expect(page.locator('#shopper-message')).to_contain_text('Signed in')
        expect(page.get_by_role('button', name='Sign out')).to_be_visible()
        expect(page.locator('#shopper-auth-form')).to_be_hidden()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.get_by_role('button', name='Sign out').click()
        expect(page.locator('#shopper-message')).to_contain_text('Signed out')
        assert page.request.get(server + '/api/shopper/session').status == 401
        browser.close()


@pytest.mark.parametrize(('action', 'expected'), [
    ('Create account', 'If you registered before'),
    ('Sign in', 'secure website session could not be created'),
    ('Forgot password', 'network error'),
])
def test_account_distinguishes_recovery_network_and_exchange_failures(server, action, expected):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        headers = {'Access-Control-Allow-Origin': '*'}
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers,
                       body='export function initializeApp(config) { return config; }'))
        page.route('https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js',
                   lambda route: route.fulfill(content_type='text/javascript', headers=headers, body='''
export function getAuth() { return {}; }
export const inMemoryPersistence = {};
export async function setPersistence() {}
export async function signInWithEmailAndPassword() { return {user: {emailVerified: true, getIdToken: async () => 'valid'}}; }
export async function createUserWithEmailAndPassword() { throw {code: 'auth/email-already-in-use'}; }
export async function sendEmailVerification() {}
export async function sendPasswordResetEmail() { throw {code: 'auth/network-request-failed'}; }
export async function signOut() {}
'''))
        def session_route(route):
            route.fulfill(status=503 if route.request.method == 'POST' else 401,
                          json={'authenticated': False})
        page.route('**/api/shopper/session', session_route)
        page.goto(server + '/shopper/account')
        page.get_by_label('Email', exact=True).fill('shopper@example.org')
        page.get_by_label('Password', exact=True).fill('long-test-password')
        page.get_by_role('button', name=action, exact=True).click()
        expect(page.locator('#shopper-message')).to_contain_text(expected)
        expect(page.get_by_role('button', name='Sign out')).to_be_hidden()
        browser.close()


def test_failed_session_check_is_unknown_and_does_not_assert_signed_out(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route('**/api/shopper/session', lambda route: route.fulfill(status=503, json={'error': 'Unavailable'}))
        page.goto(server + '/shopper/account')
        expect(page.locator('#shopper-session-state')).to_have_text('Session status unavailable')
        expect(page.locator('#shopper-message')).to_contain_text('You have not been signed out')
        expect(page.locator('#shopper-auth-form')).to_have_attribute('aria-busy', 'false')
        expect(page.get_by_role('button', name='Reload account service')).to_be_visible()
        browser.close()
