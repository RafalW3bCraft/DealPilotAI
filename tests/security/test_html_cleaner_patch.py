"""Offline browser regression for the dependency's raw-text comment breakout.

Application templates escape merchant text; this test does not introduce the
upstream cleaner as an application HTML security boundary. No network requests.
"""
from lxml_html_clean import Cleaner
from playwright.sync_api import sync_playwright


def test_cleaner_patch_prevents_noscript_comment_from_becoming_executable_markup():
    payload = ('<noscript><!--</noscript><img src="data:image/png,broken" '
        'onerror="window.__dealpilot_cleaner_probe=true">--></noscript>')
    cleaned = Cleaner(comments=False).clean_html(payload)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page()
            page.route('**/*', lambda route:route.abort())
            # Positive control: this browser actually interprets the raw payload.
            page.set_content('<html><body>' + payload + '</body></html>', wait_until='load')
            assert page.evaluate('window.__dealpilot_cleaner_probe === true')
            page.goto('about:blank')
            page.set_content('<html><body>' + cleaned + '</body></html>', wait_until='load')
            assert page.locator('img[onerror]').count() == 0
            assert page.evaluate('window.__dealpilot_cleaner_probe !== true')
        finally:browser.close()


def test_reviewed_cleaner_update_preserves_benign_comments_when_requested():
    result = Cleaner(comments=False).clean_html('<div><!-- editorial note --><p>Source kit</p></div>')
    assert '<!-- editorial note -->' in result and '<p>Source kit</p>' in result
