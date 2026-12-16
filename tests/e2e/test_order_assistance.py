"""Account tools browser contract: synthetic data, trusted identity, no providers."""
import threading

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from commerce.merchant_catalog import MerchantCatalog
from tests.commerce.test_merchant_catalog import product
from tests.commerce.test_platform_routes import actor_client, platform  # noqa: F401


ORDER_ID = 'a' * 32


@pytest.fixture
def assistant_server(platform):
    app, _ = platform
    server = make_server('127.0.0.1', 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield app, f'http://127.0.0.1:{server.server_port}'
    server.shutdown()
    thread.join(timeout=5)


def account_page(browser, app):
    client = actor_client(app, 'shopper')
    context = browser.new_context(viewport={'width': 390, 'height': 844})
    context.add_cookies([{'name': '__session', 'value': client.get_cookie('__session').value,
                         'domain': '127.0.0.1', 'path': '/', 'httpOnly': True,
                         'secure': True, 'sameSite': 'Lax'}])
    return context, context.new_page()


def facts(**changes):
    result = {'id': ORDER_ID, 'kind': 'goods', 'title': '<img src=x onerror="window.__xss=1">',
              'state': 'DRAFT', 'payment_status': 'UNPAID', 'fulfillment_state': 'UNFULFILLED',
              'version': 1, 'currency': 'USD', 'total': '12.50', 'url': '/goods-orders/' + ORDER_ID}
    result.update(changes)
    return result


def status(**changes):
    result = {'mode': 'verified_account_tools', 'ai_provider_used': False,
              'message': 'Verified account status.', 'facts': facts(),
              'url': '/goods-orders/' + ORDER_ID,
              'can_cancel': True, 'can_refund_request': True, 'can_return_request': True}
    result.update(changes)
    return result


def install_help(page, *, unsafe_url=False):
    requests = []

    def respond(route):
        body = route.request.post_data_json
        requests.append(body)
        if body['topic'] == 'overview':
            route.fulfill(json={'mode': 'verified_account_tools', 'ai_provider_used': False,
                                'message': 'Your private records.', 'records': [facts()]})
        else:
            route.fulfill(json=status(url='https://evil.example/private' if unsafe_url else '/goods-orders/' + ORDER_ID))
    page.route('**/api/assistant/help', respond)
    return requests


def test_mobile_keyboard_safe_text_and_no_automatic_mutation(assistant_server):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        errors, mutations = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.route('**/api/assistant/orders/**', lambda route: (mutations.append(route.request.url), route.abort()))
        reads = install_help(page, unsafe_url=True)
        page.goto(url + '/assistant')
        expect(page.get_by_label('Order or request')).to_be_enabled()
        page.get_by_label('Order or request').select_option('goods:' + ORDER_ID)
        expect(page.locator('#oa-facts')).to_contain_text('<img src=x')
        assert page.locator('#oa-facts img').count() == 0
        assert page.evaluate('window.__xss') is None
        expect(page.locator('#oa-record-link')).to_be_hidden()
        expect(page.get_by_role('button', name='Confirm cancellation')).to_be_disabled()
        expect(page.get_by_role('button', name='Send merchant request')).to_be_disabled()
        assert mutations == []
        assert reads[-1] == {'topic': 'payment', 'kind': 'goods', 'id': ORDER_ID}
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.evaluate('localStorage.length + sessionStorage.length') == 0
        page.goto(url + '/goods-orders')
        page.get_by_role('button', name='Account & order help', exact=True).focus()
        page.keyboard.press('Enter')
        expect(page.get_by_role('dialog', name='Private account assistance')).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.get_by_role('button', name='Account & order help', exact=True)).to_be_focused()
        page.goto(url + '/shop')
        assert page.locator('#oa-widget-open').count() == 0
        page.locator('#dp-assistant-open').click()
        expect(page.get_by_role('link', name='Account & order help', exact=True)).to_have_attribute('href', '/assistant')
        assert errors == []
        context.close()
        browser.close()


def test_support_failure_retries_same_key_and_requires_fresh_consent(assistant_server):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        install_help(page)
        submissions = []

        def support(route):
            submissions.append(route.request.post_data_json)
            if len(submissions) == 1:
                route.fulfill(status=503, json={'error': 'Temporary failure'})
            else:
                route.fulfill(json={'request_status': 'REQUESTED', 'payment_changed': False,
                                    'refund_executed': False, 'conversation_url': '/messenger?conversation=test',
                                    'message_id': 'test'})
        page.route('**/api/assistant/orders/*/*/support', support)
        page.goto(url + '/assistant')
        page.get_by_label('Order or request').select_option('goods:' + ORDER_ID)
        page.get_by_label('Request type').select_option('refund')
        page.get_by_label('Reason for the merchant').fill('The item arrived damaged.')
        expect(page.get_by_role('button', name='Send merchant request')).to_be_disabled()
        page.get_by_label('I want to send this request to the merchant.').check()
        page.get_by_role('button', name='Send merchant request').click()
        expect(page.locator('#oa-feedback')).to_contain_text('Temporary failure')
        page.get_by_role('button', name='Send merchant request').click()
        expect(page.locator('#oa-feedback')).to_contain_text('No payment was changed')
        assert len(submissions) == 2
        assert submissions[0] == submissions[1]
        assert submissions[0]['consent'] is True
        expect(page.get_by_label('I want to send this request to the merchant.')).not_to_be_checked()
        expect(page.get_by_role('button', name='Send merchant request')).to_be_disabled()
        expect(page.locator('#oa-conversation-link')).to_have_attribute('href', '/messenger?conversation=test')
        context.close()
        browser.close()


@pytest.mark.parametrize('conflict_status', [400, 409])
def test_cancellation_conflict_refreshes_status_without_retrying(assistant_server, conflict_status):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        reads = install_help(page)
        cancellations = []

        def cancel(route):
            cancellations.append(route.request.post_data_json)
            route.fulfill(status=conflict_status, json={'error': 'Order changed. Refresh status.'})
        page.route('**/api/assistant/orders/*/*/cancel', cancel)
        page.goto(url + '/assistant')
        page.get_by_label('Order or request').select_option('goods:' + ORDER_ID)
        page.get_by_label('I want to cancel this order or release this hold.').check()
        page.get_by_role('button', name='Confirm cancellation').click()
        expect(page.locator('#oa-feedback')).to_contain_text('Review the refreshed status')
        assert len(cancellations) == 1
        assert cancellations[0] == {'consent': True, 'expected_state': 'DRAFT', 'version': 1}
        assert len(reads) == 3
        expect(page.get_by_label('I want to cancel this order or release this hold.')).not_to_be_checked()
        expect(page.get_by_role('button', name='Confirm cancellation')).to_be_disabled()
        context.close()
        browser.close()


def test_failed_overview_can_be_reloaded_without_stale_actions(assistant_server):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        page.route('**/api/assistant/help', lambda route: route.fulfill(status=503, json={'error': 'Account service unavailable'}))
        page.goto(url + '/assistant')
        expect(page.locator('#oa-feedback')).to_contain_text('Account service unavailable')
        expect(page.get_by_label('Order or request')).to_be_disabled()
        expect(page.locator('#oa-details')).to_be_hidden()
        expect(page.locator('#oa-app')).to_have_attribute('aria-busy', 'false')
        page.unroute('**/api/assistant/help')
        install_help(page)
        page.get_by_role('button', name='Reload records').click()
        expect(page.get_by_label('Order or request')).to_be_enabled()
        context.close()
        browser.close()


def test_qday_status_preserves_exact_atomic_amount_and_catalog_reference_labels(assistant_server):
    app, url = assistant_server
    atomic_amount = '123456789012345678901234567890'
    qday_facts = facts(kind='qday', title='Synthetic test-network invoice',
                       payment_status='PREPARED', amount_atomic=atomic_amount,
                       asset_decimals=18, chain_id=44005, url='/qday/orders/' + ORDER_ID)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)

        def respond(route):
            if route.request.post_data_json['topic'] == 'overview':
                route.fulfill(json={'mode': 'verified_account_tools', 'ai_provider_used': False,
                                    'records': [qday_facts], 'message': 'Stored account records.'})
            else:
                route.fulfill(json=status(facts=qday_facts, url=qday_facts['url'],
                                          can_cancel=False, can_refund_request=False,
                                          can_return_request=False))
        page.route('**/api/assistant/help', respond)
        page.goto(url + '/assistant')
        page.get_by_label('Order or request').select_option('qday:' + ORDER_ID)
        expect(page.locator('#oa-facts').get_by_text(atomic_amount, exact=True)).to_be_visible()
        labels = page.locator('#oa-facts dt').all_text_contents()
        assert 'Catalog reference currency' in labels
        assert 'Catalog reference total' in labels
        assert 'Currency' not in labels and 'Total' not in labels
        expected = {'Invoice amount (atomic units)': atomic_amount,
                    'Asset decimals': '18', 'Test network chain ID': '44005',
                    'Catalog reference currency': 'USD', 'Catalog reference total': '12.50'}
        for label, value in expected.items():
            term = page.locator('#oa-facts dt').filter(has_text=label)
            expect(term.locator('xpath=following-sibling::dd[1]')).to_have_text(value)
        expect(page.locator('#oa-facts').get_by_text('PREPARED', exact=True)).to_be_visible()
        expect(page.locator('#oa-record-link')).to_have_attribute('href', qday_facts['url'])
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        context.close()
        browser.close()


def test_registered_account_routes_read_and_cancel_only_owned_service(assistant_server):
    app, url = assistant_server
    directory = app.extensions['merchant_directory']
    org = directory.apply('merchant', 'Synthetic services', 'real-store')
    directory.decide('owner', org, 'approved', 'Synthetic browser fixture')
    MerchantCatalog(directory.catalog_accounts('merchant', org)).create('merchant',
        product(offering_type='service', stock=0, title='Private synthetic service',
                service_scope='A test consultation', delivery_terms='Within five days'))
    services = app.extensions['service_requests']
    own = services.create('shopper', 'real-store', 'SKU-1', 'own-browser-service', 'Synthetic requirements')
    other = services.create('owner', 'real-store', 'SKU-1', 'other-browser-service', 'Other private requirements')
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        mutations = []
        page.on('request', lambda request: mutations.append(request.url)
                if '/api/assistant/orders/' in request.url else None)
        page.goto(url + '/assistant')
        expect(page.get_by_label('Order or request')).to_be_enabled()
        assert page.locator('#oa-record option').count() == 2
        page.get_by_label('Order or request').select_option('service:' + own['id'])
        expect(page.locator('#oa-facts')).to_contain_text('requested')
        expect(page.locator('#oa-facts')).to_contain_text('UNPAID')
        assert mutations == []
        page.get_by_label('I want to cancel this order or release this hold.').check()
        page.get_by_role('button', name='Confirm cancellation').click()
        expect(page.locator('#oa-feedback')).to_contain_text('Cancellation recorded')
        expect(page.locator('#oa-facts')).to_contain_text('canceled')
        expect(page.locator('#oa-cancel-form')).to_be_hidden()
        assert len(mutations) == 1
        assert services.get('shopper', own['id'])['state'] == 'canceled'
        assert services.get('shopper', own['id'])['payment_status'] == 'UNPAID'
        assert services.get('owner', other['id'])['state'] == 'requested'
        context.close()
        browser.close()


def test_timeout_covers_csrf_and_post_and_preserves_uncertain_support_key(assistant_server):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        page.clock.install()
        install_help(page)
        pending_csrf, pending_support, submissions = [], [], []

        def support(route):
            submissions.append(route.request.post_data_json)
            if len(submissions) == 1:
                pending_support.append(route)
            else:
                route.fulfill(json={'request_status': 'REQUESTED', 'payment_changed': False,
                                    'refund_executed': False, 'conversation_url': '/messenger?conversation=retry',
                                    'message_id': 'retry'})

        page.route('**/api/assistant/orders/*/*/support', support)
        page.goto(url + '/assistant')
        page.get_by_label('Order or request').select_option('goods:' + ORDER_ID)
        page.get_by_label('Reason for the merchant').fill('Synthetic damaged item.')
        page.get_by_label('I want to send this request to the merchant.').check()
        page.route('**/api/csrf', lambda route: pending_csrf.append(route))
        with page.expect_request('**/api/csrf'):
            page.get_by_role('button', name='Send merchant request').click()
        expect(page.get_by_role('button', name='Send merchant request')).to_be_disabled()
        page.clock.fast_forward(10000)
        with page.expect_request('**/api/assistant/orders/*/*/support'):
            pending_csrf[0].fulfill(json={'csrf_token': 'synthetic-token'})
        page.clock.fast_forward(5001)
        expect(page.locator('#oa-feedback')).to_contain_text('outcome is unknown')
        expect(page.locator('#oa-feedback')).to_contain_text('same request key')
        expect(page.locator('#oa-app')).to_have_attribute('aria-busy', 'false')
        assert len(submissions) == 1
        # A late successful response cannot assert success after the deadline.
        pending_support[0].fulfill(json={'request_status': 'REQUESTED', 'payment_changed': False,
                                        'refund_executed': False, 'conversation_url': '/messenger?conversation=late',
                                        'message_id': 'late'})
        expect(page.locator('#oa-feedback')).to_contain_text('outcome is unknown')
        expect(page.locator('#oa-conversation-link')).to_be_hidden()
        page.unroute('**/api/csrf')
        page.get_by_role('button', name='Send merchant request').click()
        expect(page.locator('#oa-feedback')).to_contain_text('No payment was changed')
        assert len(submissions) == 2
        assert submissions[0] == submissions[1]
        context.close()
        browser.close()


def test_deadline_remains_active_while_reading_response_json(assistant_server):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        page.clock.install()
        # Model a response whose headers arrived but whose body reader is slow.
        # Like a native fetch body reader, this reader rejects on signal abort.
        page.add_init_script('''(() => {
          const original = window.fetch;
          let first = true;
          window.fetch = async function (url, options) {
            const response = await original(url, options);
            if (url === '/api/assistant/help' && first) {
              first = false;
              const read = response.json.bind(response);
              response.json = async function () {
                window.__waitingForJson = true;
                await new Promise((resolve, reject) => {
                  window.__deliverJson = resolve;
                  options.signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), {once: true});
                });
                return read();
              };
            }
            return response;
          };
        })();''')
        install_help(page)
        page.goto(url + '/assistant')
        # A function predicate works under the application's strict CSP.
        # A bare expression makes Playwright invoke eval in the page.
        page.wait_for_function('() => window.__waitingForJson === true')
        page.clock.fast_forward(15001)
        expect(page.locator('#oa-feedback')).to_contain_text('status request timed out')
        expect(page.locator('#oa-app')).to_have_attribute('aria-busy', 'false')
        expect(page.get_by_label('Order or request')).to_be_disabled()
        page.evaluate('window.__deliverJson()')
        expect(page.locator('#oa-record option')).to_have_count(1)
        page.get_by_role('button', name='Reload records').click()
        expect(page.get_by_label('Order or request')).to_be_enabled()
        context.close()
        browser.close()


@pytest.mark.parametrize('delayed_stage', ['csrf', 'overview'])
def test_persisted_restore_ignores_old_overview_and_never_posts_after_late_csrf(assistant_server, delayed_stage):
    app, url = assistant_server
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context, page = account_page(browser, app)
        # Deliberately let the first old response ignore cancellation, proving
        # the lifecycle epoch also protects against already-delivered responses.
        target = '/api/csrf' if delayed_stage == 'csrf' else '/api/assistant/help'
        page.add_init_script('''(target => {
          const original = window.fetch;
          let delayed = false;
          window.fetch = function (url, options) {
            if (url === target && !delayed) {
              delayed = true;
              const detached = {...options};
              delete detached.signal;
              return original(url, detached).then(async response => {
                await response.clone().json();
                window.__oldResponseDelivered = true;
                return response;
              });
            }
            return original(url, options);
          };
        })(''' + repr(target) + ');')
        held, help_requests = [], []

        def respond(route):
            path = route.request.url.split(url)[1]
            if path == '/api/assistant/help':
                help_requests.append(route.request.post_data_json)
            if path == target and not held:
                held.append(route)
                return
            route.fulfill(json={'csrf_token': 'fresh-token'} if path == '/api/csrf' else {
                'mode': 'verified_account_tools', 'ai_provider_used': False, 'records': [],
                'message': 'New session has no records.'})

        page.route('**/api/csrf', respond)
        page.route('**/api/assistant/help', respond)
        with page.expect_request('**' + target):
            page.goto(url + '/assistant')
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide', {persisted: true}))")
        expect(page.locator('#oa-facts')).to_be_empty()
        expect(page.locator('#oa-details')).to_be_hidden()
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}))")
        expect(page.locator('#oa-feedback')).to_contain_text('No account orders or requests were found')
        held[0].fulfill(json={'csrf_token': 'old-token'} if delayed_stage == 'csrf' else {
            'mode': 'verified_account_tools', 'ai_provider_used': False,
            'records': [facts(title='OLD PRIVATE SESSION FACT')], 'message': 'Old session.'})
        page.wait_for_function('() => window.__oldResponseDelivered === true')
        expect(page.locator('#oa-record option')).to_have_count(1)
        expect(page.locator('#oa-record')).not_to_contain_text('OLD PRIVATE SESSION FACT')
        expect(page.locator('#oa-feedback')).to_contain_text('No account orders or requests were found')
        expect(page.locator('#oa-app')).to_have_attribute('aria-busy', 'false')
        assert len(help_requests) == (1 if delayed_stage == 'csrf' else 2)
        context.close()
        browser.close()
