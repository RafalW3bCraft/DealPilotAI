"""Mobile/desktop navigation uses a local catalog and identity doubles only."""
import pytest
from playwright.sync_api import expect, sync_playwright

from tests.commerce.test_platform_routes import platform  # noqa: F401
from tests.e2e.test_platform_journeys import platform_server  # noqa: F401


@pytest.mark.parametrize('width', [320, 390, 1280])
def test_platform_navigation_availability_and_merchant_paths(platform_server, width):
    _, url = platform_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': width, 'height': 844})
        # This journey checks navigation, not real Firebase authentication.
        page.route('https://www.gstatic.com/**', lambda route: route.abort())
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + '/integrations')
        expect(page.get_by_role('heading', name='Payments stay under your control')).to_be_visible()
        expect(page.get_by_role('link', name='Payments & integrations')).to_have_attribute('aria-current', 'page')
        page.get_by_text('Prepare an Aevum test wallet for invoice payments', exact=True).click()
        expect(page.get_by_text('Aevum Testnet · chain 44005')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.get_by_text('Your workspace', exact=True).focus()
        page.keyboard.press('Enter')
        expect(page.get_by_role('link', name='Account & sign in')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for path in ('/shop', '/offers', '/stores', '/community', '/platform'):
            response = page.goto(url + path)
            assert response.status == 200
            assert page.locator('main#main-content').count() == 1
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), path
        page.goto(url + '/integrations')
        page.get_by_role('link', name='Apply for a merchant store').click()
        # An anonymous merchant starts with email sign-in, never an assigned role.
        page.wait_for_url('**/shopper/account')
        expect(page.get_by_role('heading', name='Welcome to DealPilot')).to_be_visible()
        assert not errors
        browser.close()
