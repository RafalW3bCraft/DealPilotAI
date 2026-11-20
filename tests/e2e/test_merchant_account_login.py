"""Browser contract for the standalone account form and the real account API."""
import threading

import pytest
from flask import render_template
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from tests.commerce.test_web_routes import _make_app


@pytest.fixture
def login_server(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, DEMO_MODE='false',
                    ENABLE_MERCHANT_ACCOUNTS='true')
    identity = app.extensions['merchant_accounts'].bootstrap_owner(
        'owner@example.org', 'sufficiently-long-password', 'Example merchant')
    # The coordinator supplies the production route; this fixture only mounts
    # the template for its browser contract and uses the real login endpoint.
    app.add_url_rule('/merchant/account/sign-in', 'account_ui_test',
                     lambda: render_template('merchant_account_login.html'))
    app.view_functions['market_references.panel'] = lambda: 'Market panel'
    server = make_server('127.0.0.1', 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{server.server_port}', identity
    server.shutdown()
    thread.join(timeout=5)


def test_account_form_failure_and_success(login_server):
    base, identity = login_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        page.goto(base + '/merchant/account/sign-in')
        page.get_by_label('Organization ID').fill(identity['organization_id'])
        page.get_by_label('Email').fill('owner@example.org')
        page.get_by_label('Password').fill('wrong-password-123')
        page.get_by_role('button', name='Sign in', exact=True).click()
        assert page.get_by_role('alert').inner_text().startswith('Sign in failed')
        assert page.url.endswith('/merchant/account/sign-in')
        page.get_by_label('Password').fill('sufficiently-long-password')
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.wait_for_url(base + '/merchant/market-references')
        assert page.get_by_text('Market panel').is_visible()
        assert page.request.get(base + '/api/merchant/accounts/me').json()['user_id'] == identity['user_id']
        browser.close()
