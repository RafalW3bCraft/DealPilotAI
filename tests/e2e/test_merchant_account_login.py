"""Browser contract for the standalone account form and the real account API."""
import threading
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from tests.commerce.test_web_routes import _make_app


@pytest.fixture
def login_server(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, DEMO_MODE='false',
                    ENABLE_MERCHANT_ACCOUNTS='true', ENABLE_CMC='true')
    identity = app.extensions['merchant_accounts'].bootstrap_owner(
        'owner@example.org', 'sufficiently-long-password', 'Example merchant')
    app.extensions['cmc_market'] = SimpleNamespace(latest_usd_quote=lambda symbol: SimpleNamespace(
        symbol=symbol, price='90000', id=1, last_updated='2026-11-20T00:00:00Z'))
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
        page.wait_for_url(base + '/merchant/account')
        page.get_by_role('link', name='Market references').click()
        page.wait_for_url(base + '/merchant/market-references')
        assert page.get_by_role('heading', name='Market references').is_visible()
        assert page.get_by_text('Reference only; this is not a checkout exchange rate.', exact=False).is_visible()
        assert page.request.get(base + '/api/merchant/accounts/me').json()['user_id'] == identity['user_id']
        browser.close()


def test_owner_workspace_requires_login_and_shows_catalog(login_server):
    base, identity = login_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        page.goto(base + '/merchant/account')
        assert page.url.endswith('/merchant/account/sign-in')
        page.get_by_label('Organization ID').fill(identity['organization_id'])
        page.get_by_label('Email').fill('owner@example.org')
        page.get_by_label('Password').fill('sufficiently-long-password')
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.wait_for_url(base + '/merchant/account')
        assert page.get_by_role('heading', name='Merchant workspace').is_visible()
        assert page.get_by_text('not connected to the public storefront', exact=False).is_visible()
        assert page.get_by_role('link', name='Market references').is_visible()
        page.get_by_role('button', name='Sign out').click()
        page.wait_for_url(base + '/merchant/account/sign-in')
        assert page.request.get(base + '/api/merchant/accounts/me').status == 403
        browser.close()


def test_owner_can_adjust_only_organization_catalog_stock(login_server):
    base, identity = login_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(base + '/merchant/account/sign-in')
        page.get_by_label('Organization ID').fill(identity['organization_id'])
        page.get_by_label('Email').fill('owner@example.org')
        page.get_by_label('Password').fill('sufficiently-long-password')
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.wait_for_url(base + '/merchant/account')
        page.get_by_text('Add a product').click()
        page.get_by_label('SKU').fill('TEST-1')
        page.get_by_label('Product name').fill('Desk <lamp>')
        page.get_by_label('Description').fill('Test lamp')
        page.get_by_label('Category').fill('Desk')
        page.get_by_label('Price (USD)').fill('12.00')
        page.get_by_label('Initial stock').fill('4')
        page.get_by_label('Inventory rights or ownership evidence').fill('owned')
        with page.expect_navigation(wait_until='domcontentloaded'):
            page.get_by_role('button', name='Create product').click()
        assert page.get_by_role('cell', name='Desk <lamp>').is_visible()
        assert page.locator('img').count() == 0
        page.get_by_label('Change in units').fill('2')
        page.get_by_label('Reason').fill('Received stock')
        with page.expect_navigation(wait_until='domcontentloaded'):
            page.get_by_role('button', name='Save stock adjustment').click()
        assert page.request.get(base + '/api/merchant/catalog').json()['products'][0]['stock'] == 6
        browser.close()


def test_owner_invites_and_merchant_registers_then_signs_in(login_server):
    base, identity = login_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        owner = browser.new_page()
        owner.goto(base + '/merchant/account/sign-in')
        owner.get_by_label('Organization ID').fill(identity['organization_id'])
        owner.get_by_label('Email').fill('owner@example.org')
        owner.get_by_label('Password').fill('sufficiently-long-password')
        owner.get_by_role('button', name='Sign in', exact=True).click()
        owner.wait_for_url(base + '/merchant/account')
        owner.get_by_label('Invite email').fill('staff@example.org')
        owner.get_by_label('Account role').select_option('operator')
        owner.get_by_role('button', name='Create invitation').click()
        invitation = owner.locator('#invitation-token')
        invitation.wait_for(state='visible')
        token = invitation.input_value()
        assert len(token) >= 32
        visitor = browser.new_page()
        visitor.goto(base + '/merchant/account/register')
        visitor.get_by_label('Invitation code').fill(token)
        visitor.get_by_label('Password', exact=True).fill('new-merchant-password')
        visitor.get_by_label('Confirm password').fill('new-merchant-password')
        visitor.get_by_role('button', name='Create account').click()
        visitor.get_by_text('Account created').wait_for()
        assert identity['organization_id'] in visitor.locator('main').inner_text()
        assert visitor.request.get(base + '/api/merchant/accounts/me').status == 403
        visitor.get_by_role('link', name='Sign in').click()
        visitor.get_by_label('Organization ID').fill(identity['organization_id'])
        visitor.get_by_label('Email').fill('staff@example.org')
        visitor.get_by_label('Password').fill('new-merchant-password')
        visitor.get_by_role('button', name='Sign in', exact=True).click()
        visitor.wait_for_url(base + '/merchant/account')
        assert visitor.request.get(base + '/api/merchant/accounts/me').json()['role'] == 'operator'
        browser.close()
