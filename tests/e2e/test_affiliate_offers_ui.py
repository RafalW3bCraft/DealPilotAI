"""A real browser removes an expired synthetic referral without new provider calls."""
import threading
import time

from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine
from werkzeug.serving import make_server

from commerce.affiliate_offers import AffiliateOffers, migrate_affiliate_schema
from tests.commerce.test_affiliate_offers import offer
from tests.test_affiliate_offer_routes import app


def test_open_offer_page_expires_and_has_no_internal_checkout(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path}/offers.db')
    migrate_affiliate_schema(engine)
    store = AffiliateOffers(engine)
    item = offer(int(time.time())); item['expires_at'] = int(time.time())+5
    store.complete(store.claim(), [item])
    http = make_server('127.0.0.1', 0, app(store), threaded=True)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={'width':390,'height':844})
            page.goto(f'http://127.0.0.1:{http.server_port}/offers')
            expect(page.get_by_role('link', name='View on Amazon')).to_be_visible()
            expect(page.get_by_role('link', name='View on Amazon')).to_have_attribute('href', item['url'])
            assert page.locator('[href*="/checkout"]').count() == 0
            assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth')
            expect(page.get_by_role('link', name='View on Amazon')).to_have_count(0, timeout=10000)
            expect(page.locator('#affiliate-expired-message')).to_be_visible()
            browser.close()
    finally:
        http.shutdown()
        thread.join(timeout=5)
        engine.dispose()
