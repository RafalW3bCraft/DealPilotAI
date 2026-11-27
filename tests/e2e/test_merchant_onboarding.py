"""Merchant publishing journeys use synthetic offerings and identity doubles."""
import pytest
from playwright.sync_api import expect, sync_playwright

from tests.commerce.test_platform_routes import platform  # noqa: F401
from tests.e2e.test_platform_journeys import platform_server, signed_context  # noqa: F401


@pytest.mark.parametrize('width', [320,390])
def test_merchant_service_fields_and_publication_are_clear_on_mobile(platform_server, width):
    app, url = platform_server
    directory = app.extensions['merchant_directory']
    org = directory.memberships('merchant')[0]['organization_id']
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = signed_context(browser, app, 'merchant')
        context.set_default_timeout(10000)
        page = context.new_page()
        page.set_viewport_size({'width':width,'height':844})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(url + '/workspace/' + org)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.get_by_text('Edit Test consultation', exact=True).click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        form = page.locator('#platform-product-form')
        expect(form.get_by_label('Service scope')).not_to_be_visible()
        expect(form.get_by_label('Physical stock')).to_be_visible()
        form.get_by_label('Offering type').select_option('service')
        expect(form.get_by_label('Physical stock')).not_to_be_visible()
        expect(form.get_by_label('Service scope')).to_be_visible()
        assert form.get_by_label('Service scope').evaluate('(e) => e.required')
        form.get_by_label('SKU', exact=True).fill('BROWSER-SERVICE')
        form.get_by_label('Title', exact=True).fill('Synthetic planning session')
        form.get_by_label('Description', exact=True).fill('A synthetic service for this automated test')
        form.get_by_label('Category', exact=True).fill('Planning')
        form.get_by_label('Price', exact=True).fill('15.00')
        form.get_by_label('Your right to sell this offering').fill('Synthetic fixture owner')
        form.get_by_label('Service scope').fill('One planning consultation')
        form.get_by_label('Service delivery terms').fill('Delivered within five days')
        form.get_by_label('Publish now').check()
        form.get_by_role('button', name='Save offering').click()
        expect(form.get_by_role('status')).to_contain_text('Saved')
        page.goto(url + '/stores/real-store')
        expect(page.get_by_role('heading', name='Synthetic planning session')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors
        context.close()
        browser.close()
