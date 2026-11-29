"""Local HTTPS/Chromium, real PG/signatures; wallet and chain data are synthetic."""
import threading

import pytest

pytest.importorskip('eth_account', reason='Install requirements-qday.txt for wallet cryptography')
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from commerce.quote_wallet_proofs import QuoteWalletProofs
from integrations.aevum.wallet_proofs import WalletProofs
from tests.integration.test_qday_checkout_http import http_checkout, checkout, platform, binding, postgres_inventory  # noqa: F401
from tests.integration.test_qday_goods_orders_postgres import payment_rpc, TX
from tests.integration.test_aevum_wallet_proofs_postgres import signed
from tests.commerce.test_platform_routes import actor_client


def test_wallet_control_consent_submission_and_authoritative_settlement(http_checkout):
    app, service, quote, original = http_checkout
    server = make_server('127.0.0.1', 0, app, threaded=True, ssl_context='adhoc')
    origin = f'https://127.0.0.1:{server.server_port}'
    service.proofs = QuoteWalletProofs(service.reservations,
        WalletProofs(service.engine, origin=origin, clock=lambda: original[-1][0]))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(ignore_https_errors=True, viewport={'width': 390, 'height': 844})
            client = actor_client(app, 'buyer')
            context.add_cookies([dict(name='__session', value=client.get_cookie('__session').value,
                domain='127.0.0.1', path='/', httpOnly=True, secure=True, sameSite='Lax')])
            context.expose_function('signControl', lambda message: signed(original[-2], bytes.fromhex(message[2:]).decode()))
            # Fixture quotes use this deterministic clock; preserve it across navigation.
            context.add_init_script('Date.now = () => '+str(original[-1][0] * 1000)+';')
            context.add_init_script("""(() => {
              const address = 'ADDRESS', listeners = {};
              window.walletCalls = [];
              window.ethereum = {on: (event, handler) => {listeners[event] = handler;},
                request: async ({method, params}) => {
                  window.walletCalls.push({method, params});
                  if (method === 'eth_chainId') return '0xabe5';
                  if (method === 'eth_requestAccounts') {listeners.accountsChanged?.([address]); return [address];}
                  if (method === 'eth_accounts') return [address];
                  if (method === 'personal_sign') return window.signControl(params[0]);
                  if (method === 'eth_call') return '0x' + (2000000).toString(16).padStart(64, '0');
                  if (method === 'eth_sendTransaction') return '0x' + 'ab'.repeat(32);
                  throw new Error('Unexpected wallet method');
                }};
            })();""".replace('ADDRESS', original[-2].address.lower()))
            page = context.new_page()
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(origin+'/qday/quotes/'+quote['id'])
            assert page.evaluate('walletCalls.length') == 0
            page.get_by_role('button', name='Connect wallet and verify control').click()
            page.wait_for_url('**/qday/orders/*')
            identifier = page.url.rsplit('/', 1)[-1]
            expect(page.locator('#qday-state')).to_have_text('PREPARED')
            assert service.get('buyer', identifier)['payment_status'] == 'PREPARED'
            assert not page.evaluate("walletCalls.some(call => call.method === 'eth_sendTransaction')")
            page.get_by_role('checkbox').check()
            with page.expect_response('**/authorize') as response:
                page.get_by_role('button', name='Review wallet instructions').click()
            plan = response.value.json()
            expect(page.locator('#qday-state')).to_contain_text('CAPTURE_PENDING')
            assert not page.evaluate("walletCalls.some(call => call.method === 'eth_sendTransaction')")
            page.get_by_role('button', name='1. Approve exact tUSD8 allowance').click()
            expect(page.locator('#qday-submitted')).to_contain_text('not an invoice payment')
            page.get_by_role('button', name='2. Pay this test invoice').click()
            expect(page.locator('#qday-submitted')).to_contain_text('Not yet verified')
            sent = page.evaluate("walletCalls.filter(call => call.method === 'eth_sendTransaction').map(call => call.params[0])")
            assert sent == [dict(plan['approval'], chainId='0xabe5'), dict(plan['payment'], chainId='0xabe5')]
            assert service.get('buyer', identifier)['payment_status'] == 'CAPTURE_PENDING'
            app.extensions['test_qday_rpc'].delegate = payment_rpc(service.get('buyer', identifier), plan)
            page.get_by_label('Payment transaction hash').fill(TX)
            page.get_by_role('button', name='Verify payment on the server').click()
            expect(page.locator('#qday-state')).to_have_text('PAID')
            assert service.get('buyer', identifier)['transaction_hash'] == TX
            assert original[1].products('merchant')[0].stock == 0
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors
            context.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
