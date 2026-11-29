"""Presentation contract with mocked recommendation responses, never live flag evidence."""

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.e2e.test_browser_checkout import storefront_server  # noqa: F401


def recommendation(variant='transparent_budget', enrolled=True):
    return {
        'items': [{'sku': 'DP-LAMP-001', 'price': '24.99', 'currency': 'USD',
                   'reason': 'A compact light for your desk.'}],
        'experiment': {'variant': variant, 'enrolled': enrolled, 'transparency': {
            'budget': '30.00', 'currency': 'USD', 'total': '24.99', 'remaining': '5.01',
        }},
    }


def ask(page, popup=False, budget=None):
    prefix = 'dp-popup' if popup else 'dp-ai'
    if popup:
        page.locator('#dp-assistant-open').click()
    page.locator(f'#{prefix}-query').fill('desk lamp')
    if budget is not None:
        page.locator(f'#{prefix}-budget').fill(budget)
    page.locator(f'#{prefix}-form button[type=submit]').click()
    output = page.locator(f'#{prefix}-results')
    expect(output.locator('.dp-ai-card')).to_be_visible()
    return output


@pytest.mark.parametrize('width', [375, 768, 1440])
@pytest.mark.parametrize('popup', [False, True])
def test_treatment_shows_server_budget_and_currency_in_both_assistants(storefront_server, width, popup):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width': width, 'height': 900})
        page.set_default_timeout(3000)
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=recommendation()))
        page.goto(storefront_server['url'] + '/shop')
        output = ask(page, popup)
        summary = output.get_by_role('region', name='Recommendation budget breakdown')
        expect(summary).to_contain_text('30.00 USD')
        expect(summary).to_contain_text('24.99 USD')
        expect(summary).to_contain_text('5.01 USD')
        expect(summary).to_contain_text('informational')
        expect(summary).to_contain_text('settlement')
        expect(output).to_contain_text('Why this fits')
        expect(output).to_contain_text('A compact light for your desk.')
        expect(output).to_contain_text('Current catalog price')
        output.get_by_role('button', name='Add to your cart').click()
        expect(output.get_by_role('button', name='Selected in your cart')).to_have_attribute('aria-pressed', 'true')
        if popup:
            page.keyboard.press('Escape')
            expect(page.locator('#dp-assistant-open')).to_be_focused()
        expect(page.locator('input[name="sel"][data-sku="DP-LAMP-001"]')).to_be_checked()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        browser.close()


@pytest.mark.parametrize('experiment', [None, {'variant': 'control', 'enrolled': True},
    {'variant': 'transparent_budget', 'enrolled': False}, {'variant': 'unknown', 'enrolled': True}])
def test_control_and_unknown_assignment_preserve_recommendation_cards(storefront_server, experiment):
    response = recommendation()
    response['experiment'] = experiment
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.goto(storefront_server['url'] + '/shop')
        output = ask(page)
        expect(output).to_contain_text('24.99 USD')
        expect(output).to_contain_text('A compact light for your desk.')
        expect(output.locator('.dp-budget-breakdown')).to_have_count(0)
        expect(output.locator('.dp-price-label')).to_have_count(0)
        browser.close()


@pytest.mark.parametrize('popup', [False, True])
def test_optional_budget_is_sent_as_decimal_text_without_client_arithmetic(storefront_server, popup):
    requests = []

    def respond(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json=recommendation())

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', respond)
        page.goto(storefront_server['url'] + '/shop')
        output = ask(page, popup, budget='999.99')
        assert requests == [{'query': 'desk lamp', 'budget': '999.99'}]
        expect(output.locator('.dp-budget-breakdown')).to_contain_text('30.00 USD')
        expect(output.locator('.dp-budget-breakdown')).not_to_contain_text('999.99')
        browser.close()


def test_missing_budget_and_mixed_currency_never_invent_total_or_remainder(storefront_server):
    response = recommendation()
    response['experiment']['transparency'] = {
        'budget': None, 'currency': None, 'total': None, 'remaining': None,
    }
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.goto(storefront_server['url'] + '/shop')
        output = ask(page)
        expect(output).to_contain_text('Budget remaining is unavailable')
        expect(output).not_to_contain_text('null')
        expect(output).not_to_contain_text('NaN')
        expect(output).not_to_contain_text('5.01')
        browser.close()


def test_treatment_provider_and_summary_text_cannot_create_html(storefront_server):
    response = recommendation()
    malicious = '<img src=x onerror="window.__injected=true">'
    response['items'][0]['reason'] = malicious
    response['experiment']['transparency']['remaining'] = malicious
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.goto(storefront_server['url'] + '/shop')
        output = ask(page)
        expect(output).to_contain_text(malicious)
        expect(output.locator('img')).to_have_count(0)
        assert page.evaluate('window.__injected || false') is False
        browser.close()


@pytest.mark.parametrize('variant', ['control', 'transparent_budget'])
@pytest.mark.parametrize('popup', [False, True])
def test_exposure_is_acknowledged_after_known_variation_renders(storefront_server, variant, popup):
    response = recommendation(variant)
    response['experiment']['exposure_token'] = 'opaque-test-exposure-token'
    acknowledgments = []

    def acknowledge(route):
        acknowledgments.append((route.request.post_data_json, route.request.headers))
        route.fulfill(json={'recorded': True})

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width': 375, 'height': 900})
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.route('**/api/shop/experiment/exposure', acknowledge)
        page.add_init_script('''
const originalFetch = window.fetch;
window.fetch = function(url, options) {
  if (url === '/api/shop/experiment/exposure') {
    const cards = Array.from(document.querySelectorAll('.dp-ai-card'));
    window.__exposureRender = {
      rendered: cards.some(card => card.isConnected && card.getClientRects().length > 0),
      credentials: options.credentials,
    };
  }
  return originalFetch.apply(this, arguments);
};
''')
        page.goto(storefront_server['url'] + '/shop')
        with page.expect_response('**/api/shop/experiment/exposure', timeout=3000):
            output = ask(page, popup)
        expect(output.get_by_role('button', name='Add to your cart')).to_be_enabled()
        assert acknowledgments[0][0] == {'token': 'opaque-test-exposure-token'}
        assert acknowledgments[0][1]['x-csrf-token']
        assert page.evaluate('window.__exposureRender') == {'rendered': True, 'credentials': 'same-origin'}
        # Opaque tokens are transport data, never customer-facing HTML attributes or text.
        assert 'opaque-test-exposure-token' not in page.locator('body').inner_html()
        browser.close()


def test_failed_exposure_is_not_retried_or_allowed_to_block_cart_selection(storefront_server):
    response = recommendation()
    response['experiment']['exposure_token'] = 'same-opaque-token'
    acknowledgments = []

    def acknowledge(route):
        acknowledgments.append(route.request.post_data_json)
        route.fulfill(status=503, json={'error': 'Unavailable'})

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.route('**/api/shop/experiment/exposure', acknowledge)
        page.goto(storefront_server['url'] + '/shop')
        with page.expect_response('**/api/shop/experiment/exposure', timeout=3000):
            output = ask(page)
        output.get_by_role('button', name='Add to your cart').click()
        expect(page.locator('input[name="sel"][data-sku="DP-LAMP-001"]')).to_be_checked()
        ask(page)
        # Allow the renderer's two animation frames to run without arbitrary sleep.
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        assert acknowledgments == [{'token': 'same-opaque-token'}]
        browser.close()


@pytest.mark.parametrize('experiment', [None,
    {'variant': 'unknown', 'enrolled': True, 'exposure_token': 'token'},
    {'variant': 'transparent_budget', 'enrolled': False, 'exposure_token': 'token'},
    {'variant': 'transparent_budget', 'enrolled': True},
    {'variant': 'control', 'enrolled': True, 'exposure_token': ''},
])
def test_unenrolled_unknown_or_missing_token_never_acknowledges_exposure(storefront_server, experiment):
    response = recommendation()
    response['experiment'] = experiment
    acknowledgments = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.route('**/api/shop/experiment/exposure', lambda route: (
            acknowledgments.append(route.request.post_data_json), route.fulfill(json={'recorded': True})))
        page.goto(storefront_server['url'] + '/shop')
        ask(page)
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        assert acknowledgments == []
        browser.close()


@pytest.mark.parametrize('status', [200, 503])
def test_empty_or_failed_recommendation_never_acknowledges_exposure(storefront_server, status):
    response = recommendation()
    response['items'] = []
    response['error'] = 'Recommendations are unavailable'
    response['experiment']['exposure_token'] = 'empty-result-token'
    acknowledgments = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(status=status, json=response))
        page.route('**/api/shop/experiment/exposure', lambda route: (
            acknowledgments.append(route.request.post_data_json), route.fulfill(json={'recorded': True})))
        page.goto(storefront_server['url'] + '/shop')
        page.locator('#dp-ai-query').fill('desk lamp')
        page.locator('#dp-ai-form button[type=submit]').click()
        expect(page.locator('#dp-ai-results')).to_contain_text(
            'No catalog matches yet' if status == 200 else 'Recommendations are unavailable')
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        assert acknowledgments == []
        browser.close()


def test_dialog_closed_before_paint_never_acknowledges_exposure(storefront_server):
    response = recommendation()
    response['experiment']['exposure_token'] = 'closed-dialog-token'
    acknowledgments = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', lambda route: route.fulfill(json=response))
        page.route('**/api/shop/experiment/exposure', lambda route: (
            acknowledgments.append(route.request.post_data_json), route.fulfill(json={'recorded': True})))
        page.goto(storefront_server['url'] + '/shop')
        page.locator('#dp-assistant-open').click()
        page.evaluate('''() => {
  const output = document.getElementById('dp-popup-results');
  const observer = new MutationObserver(() => {
    if (output.querySelector('.dp-ai-card')) {
      document.getElementById('dp-assistant-dialog').close();
      observer.disconnect();
    }
  });
  observer.observe(output, {childList: true});
}''')
        page.locator('#dp-popup-query').fill('desk lamp')
        page.locator('#dp-popup-form button[type=submit]').click()
        expect(page.locator('#dp-popup-results .dp-ai-card')).to_have_count(1)
        expect(page.locator('#dp-assistant-dialog')).to_be_hidden()
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        assert acknowledgments == []
        browser.close()


def test_exposure_attempts_are_capped_per_page(storefront_server):
    acknowledgments = []
    recommendation_count = 0

    def recommend(route):
        nonlocal recommendation_count
        recommendation_count += 1
        response = recommendation()
        response['experiment']['exposure_token'] = f'opaque-token-{recommendation_count}'
        route.fulfill(json=response)

    def acknowledge(route):
        acknowledgments.append(route.request.post_data_json)
        route.fulfill(json={'recorded': True})

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route('**/api/ai/recommend', recommend)
        page.route('**/api/shop/experiment/exposure', acknowledge)
        page.goto(storefront_server['url'] + '/shop')
        for _ in range(20):
            with page.expect_response('**/api/shop/experiment/exposure', timeout=3000):
                ask(page)
        output = ask(page)
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        assert recommendation_count == 21
        assert len(acknowledgments) == 20
        output.get_by_role('button', name='Add to your cart').click()
        expect(page.locator('input[name="sel"][data-sku="DP-LAMP-001"]')).to_be_checked()
        browser.close()
