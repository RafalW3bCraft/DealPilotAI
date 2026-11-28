"""Owner operational views use trusted identity doubles, never real sign-in."""
import pytest
from playwright.sync_api import expect, sync_playwright

from tests.commerce.test_platform_routes import platform  # noqa: F401
from tests.e2e.test_platform_journeys import platform_server, signed_context  # noqa: F401


@pytest.mark.parametrize('width', [320, 1280])
def test_owner_operations_navigation_and_private_counts(platform_server, width):
    app, url = platform_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        owner = signed_context(browser, app, 'owner')
        page = owner.new_page()
        page.set_viewport_size({'width': width, 'height': 844})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + '/owner')
        page.get_by_role('link', name='Operations and payment review').focus()
        page.keyboard.press('Enter')
        expect(page.get_by_role('heading', name='Operations', exact=True)).to_be_visible()
        expect(page.get_by_text('1 approved stores', exact=False)).to_be_visible()
        expect(page.get_by_text('No goods orders recorded.')).to_be_visible()
        expect(page.get_by_text('Never release uncertain payment inventory by age.', exact=False)).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        response = page.request.get(url + '/api/owner/operations')
        assert response.status == 200 and response.headers['cache-control'] == 'no-store'
        assert response.json()['production_readiness_certified'] is False
        merchant = signed_context(browser, app, 'merchant')
        assert merchant.request.get(url + '/api/owner/operations').status == 403
        assert errors == []
        merchant.close()
        owner.close()
        browser.close()
