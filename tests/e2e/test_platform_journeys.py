"""Local browser journeys with provider doubles and synthetic test catalog only."""
import threading

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from tests.commerce.test_platform_routes import platform  # noqa: F401
from commerce.merchant_catalog import MerchantCatalog
from tests.commerce.test_merchant_catalog import product


@pytest.fixture
def platform_server(platform):
    app, directory = platform
    org = directory.apply('merchant', 'Test Services', 'real-store')
    directory.decide('owner', org, 'approved', 'Synthetic test fixture')
    catalog = MerchantCatalog(directory.catalog_accounts('merchant', org))
    catalog.create('merchant', product(offering_type='service', stock=0,
        title='Test consultation', service_scope='A test consultation', delivery_terms='Within five days'))
    server = make_server('127.0.0.1', 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield app, f'http://127.0.0.1:{server.server_port}'
    server.shutdown()
    thread.join(timeout=5)


def signed_context(browser, app, actor):
    client = app.test_client()
    with client.session_transaction() as state:
        state['firebase_session'] = actor
    context = browser.new_context(viewport={'width': 390, 'height': 844})
    context.add_cookies([{'name': '__session', 'value': client.get_cookie('__session').value,
                         'domain': '127.0.0.1', 'path': '/', 'httpOnly': True,
                         'secure': True, 'sameSite': 'Lax'}])
    return context


def test_service_request_community_and_private_support_browser_journeys(platform_server):
    app, url = platform_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        shopper = signed_context(browser, app, 'shopper')
        merchant = signed_context(browser, app, 'merchant')
        page = shopper.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + '/stores/real-store')
        page.get_by_label('Your requirements').fill('Please help me plan my purchase')
        page.get_by_role('button', name='Request this service').click()
        expect(page.locator('.service-request-form [role="status"]')).to_contain_text('Saved')
        page.goto(url + '/service-requests')
        expect(page.get_by_text('Test consultation', exact=True)).to_be_visible()
        page.goto(url + '/community')
        page.get_by_label('Title', exact=True).fill('Choosing a consultation')
        page.get_by_label('Your question or update').fill('What scope should I ask about?')
        page.get_by_role('button', name='Post discussion').click()
        expect(page.locator('.community-form [role="status"]')).to_contain_text('Saved')
        page.reload()
        expect(page.get_by_role('link', name='Choosing a consultation')).to_be_visible()
        page.goto(url + '/stores/real-store')
        page.get_by_role('button', name='Contact merchant').click()
        page.wait_for_url('**/messenger?conversation=*')
        page.get_by_label('Your message').fill('Can you explain the delivery terms?')
        page.get_by_role('button', name='Send message', exact=True).click()
        expect(page.locator('#support-messages')).to_contain_text('Can you explain the delivery terms?')
        other = merchant.new_page()
        other.goto(page.url)
        expect(other.locator('#support-messages')).to_contain_text('Can you explain the delivery terms?')
        assert errors == []
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        shopper.close()
        merchant.close()
        browser.close()


def test_physical_quote_requires_approval_then_releases_inventory_in_browser(platform_server):
    app, url = platform_server
    directory = app.extensions['merchant_directory']
    org = directory.memberships('merchant')[0]['organization_id']
    MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant',
        product(sku='TEST-GOODS', title='Test physical goods', stock=1))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        shopper = signed_context(browser, app, 'shopper')
        page = shopper.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + '/stores/real-store')
        page.get_by_role('button', name='Review merchant quote').click()
        page.wait_for_url('**/reservations/*')
        expect(page.get_by_text('Total: USD 12.50', exact=True)).to_be_visible()
        expect(page.locator('strong')).to_have_text('QUOTED')
        assert next(p for p in directory.published_products('real-store') if p.sku == 'TEST-GOODS').stock == 1
        page.get_by_role('button', name='Approve inventory hold').click()
        expect(page.locator('strong')).to_have_text('HELD')
        assert next(p for p in directory.published_products('real-store') if p.sku == 'TEST-GOODS').stock == 0
        page.get_by_role('button', name='Cancel quote or release hold').click()
        expect(page.locator('strong')).to_have_text('CANCELED')
        assert next(p for p in directory.published_products('real-store') if p.sku == 'TEST-GOODS').stock == 1
        assert errors == []
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        shopper.close()
        browser.close()


def test_tenant_order_approval_capture_and_manual_fulfillment_browser(platform_server):
    from commerce.tenant_orders import TenantOrders
    from tests.commerce.test_tenant_orders import SandboxGateway
    app, url = platform_server
    directory = app.extensions['merchant_directory']
    org = directory.memberships('merchant')[0]['organization_id']
    MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant',
        product(sku='ORDER-GOODS', title='Synthetic order goods', stock=1))
    gateway = SandboxGateway()
    app.extensions['tenant_orders'] = TenantOrders(app.extensions['tenant_reservations'],
        gateway=gateway, recipients={org: 'MERCHANT12345'})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        shopper = signed_context(browser, app, 'shopper')
        merchant = signed_context(browser, app, 'merchant')
        page = shopper.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + '/stores/real-store')
        page.get_by_role('button', name='Review merchant quote').click()
        page.wait_for_url('**/reservations/*')
        page.get_by_role('button', name='Approve inventory hold').click()
        expect(page.get_by_role('button', name='Prepare sandbox order')).to_be_visible()
        page.get_by_label('I want to prepare my sandbox order', exact=False).check()
        page.get_by_role('button', name='Prepare sandbox order').click()
        page.wait_for_url('**/goods-orders/*')
        page.get_by_label('I authorize this sandbox payment operation', exact=False).check()
        page.get_by_role('button', name='Create sandbox payment request').click()
        expect(page.locator('strong')).to_have_text('AWAITING_APPROVAL')
        # Provider approval is doubled, never a real user/provider sign-in.
        gateway.order['status'] = 'APPROVED'
        page.get_by_label('I authorize this sandbox payment operation', exact=False).check()
        page.get_by_role('button', name='Verify approval and capture sandbox payment').click()
        expect(page.locator('strong')).to_have_text('PAID')
        other = merchant.new_page()
        other.goto(page.url)
        other.get_by_label('Non-sensitive action note').fill('Manually preparing order')
        other.get_by_role('button', name='Record fulfillment update').click()
        expect(other.get_by_text('Fulfillment: PROCESSING', exact=False)).to_be_visible()
        assert len(gateway.captured) == 1 and errors == []
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        shopper.close()
        merchant.close()
        browser.close()
