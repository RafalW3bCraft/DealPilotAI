"""Independent Chromium regressions using DOM/provider/fetch doubles only."""
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

PAYER='0x'+'11'*20
ROUTER='0x'+'44'*20
MERCHANT='0x'+'22'*20
ASSET='0x456569838f1d43009a91eba4263147afd7233483'
NOW=1700000000000
DEADLINE=1700000600
AMOUNT=2000000

def plan():
    word=lambda x:x[2:].rjust(64,'0')
    return dict(invoice_id='ab'*16,protocol='qday-invoice-router-v1',chain_id=44005,token=ASSET,decimals=6,payer=PAYER,merchant=MERCHANT,
        amount_atomic=str(AMOUNT),deadline=DEADLINE,nonce='0x'+'bb'*32,broadcast=False,requires_buyer_approval=True,
        approval=dict(from_=PAYER,to=ASSET,value='0x0',data='0x095ea7b3'+word(ROUTER)+format(AMOUNT,'064x')),
        payment=dict(from_=PAYER,to=ROUTER,value='0x0',data='0x503b584b'+'bb'*32+word(MERCHANT)+format(AMOUNT,'064x')+format(DEADLINE,'064x')))

@pytest.fixture
def page():
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page()
        html=f'''<main data-qday-checkout data-origin="https://checkout.test" data-order="{'ab'*16}" data-payer="{PAYER}" data-router="{ROUTER}" data-recipient="{MERCHANT}" data-amount="{AMOUNT}" data-deadline="{DEADLINE}"><form id="qday-consent" data-digest="test"><input name="consent" type="checkbox" checked><button type="submit">Instructions</button></form><div id="qday-wallet-actions" hidden><button id="qday-approve">Approve</button><button id="qday-pay">Pay</button><p id="qday-submitted"></p></div><form id="qday-reconcile" hidden><input id="qday-tx" name="tx_hash"></form><p id="qday-state"></p><p id="qday-status"></p></main>'''
        page.route('https://checkout.test/**',lambda route:route.fulfill(status=200,content_type='text/html',body=html))
        page.goto('https://checkout.test/')
        value=plan()
        for field in ['approval','payment']: value[field]['from']=value[field].pop('from_')
        page.evaluate('''({value,payer,amount,now,deadline})=>{
          window.sent=[];window.now=now;window.expireOnAccounts=0;window.accountReads=0;Date.now=()=>window.now;
          window.plan=value;const listeners={};
          window.emitWallet=(name,value)=>listeners[name]?.(value);window.chain='0xabe5';
          window.ethereum={on:(name,callback)=>listeners[name]=callback,request:async({method,params})=>{
            if(method==='eth_chainId')return window.chain;
            if(method==='eth_accounts'){window.accountReads++;if(window.expireOnAccounts===window.accountReads)window.now=deadline*1000;return[payer];}
            if(method==='eth_requestAccounts')return[payer];
            if(method==='eth_call')return '0x'+BigInt(amount).toString(16).padStart(64,'0');
            if(method==='eth_sendTransaction'){window.sent.push(params[0]);return new Promise(resolve=>window.resolveSend=()=>resolve('0x'+'aa'.repeat(32)));}
            throw new Error('Unexpected wallet method');
          }};
          window.fetch=async(url)=>({ok:true,json:async()=>url==='/api/csrf'?{csrf_token:'synthetic'}:window.plan});
        }''',dict(value=value,payer=PAYER,amount=AMOUNT,now=NOW,deadline=DEADLINE))
        page.add_script_tag(path=str(Path(__file__).resolve().parents[2]/'static/js/qday_checkout.js'))
        page.locator('#qday-consent').dispatch_event('submit')
        page.wait_for_function("document.querySelector('#qday-wallet-actions').hidden===false")
        yield page
        browser.close()

@pytest.mark.parametrize('action',['approve','pay'])
def test_duplicate_and_ambiguous_attempts_do_not_send_twice(page,action):
    page.evaluate('''action=>{const button=document.getElementById('qday-'+action);button.dispatchEvent(new Event('click'));button.dispatchEvent(new Event('click'));}''',action)
    page.wait_for_function('window.sent.length===1')
    page.evaluate('window.resolveSend()')
    page.wait_for_function("!document.querySelector('#qday-consent button').disabled")
    page.locator('#qday-'+action).dispatch_event('click')
    assert page.evaluate('window.sent.length')==1

@pytest.mark.parametrize('action,account_read',[('approve',1),('pay',2)])
def test_expiry_while_awaiting_wallet_is_checked_before_send(page,action,account_read):
    page.evaluate('n=>window.expireOnAccounts=n',account_read)
    page.locator('#qday-'+action).dispatch_event('click')
    page.wait_for_function("document.querySelector('#qday-status').textContent.includes('expired')")
    assert page.evaluate('window.sent.length')==0


@pytest.mark.parametrize('field,value', [('invoice_id', 'cd'*16), ('protocol', 'untrusted')])
def test_substituted_invoice_or_protocol_never_releases_wallet_actions(page, field, value):
    page.evaluate('''({field,value})=>{window.plan[field]=value;
      document.getElementById('qday-wallet-actions').hidden=true;}''', dict(field=field,value=value))
    page.locator('#qday-consent').dispatch_event('submit')
    page.wait_for_function("document.querySelector('#qday-status').textContent.includes('differ')")
    assert page.locator('#qday-wallet-actions').is_hidden()
    assert page.evaluate('window.sent.length') == 0


def test_wrong_network_never_opens_transaction_prompt(page):
    page.evaluate("window.chain='0x1'")
    page.locator('#qday-approve').click()
    expect_status = "document.querySelector('#qday-status').textContent.includes('Switch your wallet')"
    page.wait_for_function(expect_status)
    assert page.evaluate('window.sent.length') == 0


@pytest.mark.parametrize('event,value', [('accountsChanged', ['0x'+'33'*20]), ('accountsChanged', []),
                                       ('chainChanged', '0x1'), ('disconnect', {})])
def test_wallet_changes_invalidate_instructions(page, event, value):
    page.evaluate('({event,value})=>window.emitWallet(event,value)', dict(event=event,value=value))
    page.locator('#qday-pay').dispatch_event('click')
    assert page.locator('#qday-pay').is_disabled()
    assert page.evaluate('window.sent.length') == 0


def test_rejected_payment_has_honest_error_and_no_automatic_retry(page):
    page.evaluate('''() => {const request=ethereum.request; ethereum.request=async args=>{
      if(args.method==='eth_sendTransaction'){sent.push(args.params[0]);throw Object.assign(new Error('Declined'),{code:4001});}
      return request(args);};}''')
    page.locator('#qday-pay').click()
    page.wait_for_function("document.querySelector('#qday-status').textContent.includes('declined')")
    assert page.locator('#qday-pay').is_disabled()
    page.locator('#qday-pay').dispatch_event('click')
    assert page.evaluate('window.sent.length') == 1
