"""Real website, browser and database. No Terminal 3 network or protected invocation."""
import os
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from tests.e2e.test_platform_journeys import signed_context
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401
from tests.integration.test_terminal3_review_postgres import review_site  # noqa: F401


@pytest.mark.parametrize('width', [390, 1280])
def test_buyer_review_and_withdrawal_in_browser(review_site, width):
    app, quote = review_site
    server = make_server('127.0.0.1', 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            context = signed_context(browser, app, 'buyer')
            page = context.new_page()
            page.set_viewport_size({'width': width, 'height': 860})
            errors, external = [], []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.on('request', lambda req: external.append(req.url) if not req.url.startswith(url+'/') else None)
            page.goto(url+'/reservations')
            page.get_by_role('link', name='Review private budget consent').click()
            expect(page.get_by_role('heading', name='Private budget consent')).to_be_visible()
            expect(page.get_by_text('USD 12.50', exact=True)).to_be_visible()
            expect(page.get_by_text('Protected comparison unavailable')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            box = page.get_by_role('checkbox', name='I consent to one budget comparison', exact=False)
            expect(box).not_to_be_checked()
            save = page.get_by_role('button', name='Save consent')
            save.click()
            expect(box).not_to_be_checked()
            box.focus()
            page.keyboard.press('Space')
            page.keyboard.press('Tab')
            expect(save).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.get_by_role('heading', name='Consent recorded')).to_be_visible()
            page.reload()
            expect(page.get_by_role('heading', name='Consent recorded')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            if os.environ.get('T3_TEST_SCREENSHOT_DIR'):
                folder = Path(os.environ['T3_TEST_SCREENSHOT_DIR'])
                page.screenshot(path=folder / f'consent-{width}.png', full_page=True)
            if width == 390:
                page.route('**/private-budget/withdraw', lambda route: route.abort(), times=1)
                page.get_by_role('button', name='Withdraw consent').click()
                expect(page.locator('#t3-choice [role="status"]')).to_contain_text('could not confirm')
                page.reload()
            page.get_by_role('button', name='Withdraw consent').click()
            expect(page.get_by_role('heading', name='Consent withdrawn')).to_be_visible()
            expect(page.locator('#t3-choice')).to_have_count(0)
            assert not errors and not external
            assert app.extensions['tenant_reservations'].get('buyer', quote)['payment_status'] == 'UNPAID'
            context.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
