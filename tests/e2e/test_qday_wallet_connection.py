from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

@pytest.mark.parametrize('multiple', [False, True])
def test_expected_initial_accounts_event_allows_wallet_control_request(multiple):
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page()
        page.set_content('<main data-qday-checkout data-origin="null" data-quote="'+'ab'*16+'"><button id="qday-connect">Connect</button><p id="qday-status"></p></main>')
        page.evaluate("""multiple => {
          window.calls=[];window.fetchCalls=[];const listeners={};const account='0x'+'11'.repeat(20);
          window.ethereum={on:(name,callback)=>listeners[name]=callback,request:async({method})=>{
            calls.push(method);
            if(method==='eth_chainId')return'0xabe5';
            if(method==='eth_requestAccounts'){const exposed=multiple?[account,'0x'+'22'.repeat(20)]:[account];listeners.accountsChanged(exposed);return exposed;}
            if(method==='eth_accounts')return[account];
            if(method==='personal_sign')throw Object.assign(new Error('test stop'),{code:4001});
            throw new Error('Unexpected wallet method');
          }};
          window.fetch=async(url,options)=>{fetchCalls.push(url);return{ok:true,json:async()=>url==='/api/csrf'?{csrf_token:'synthetic'}:{id:'cd'.repeat(16),message:'Synthetic readable control message'}}};
        }""", multiple)
        page.add_script_tag(path=str(Path(__file__).resolve().parents[2]/'static/js/qday_checkout.js'))
        page.click('#qday-connect')
        page.wait_for_function("window.calls.includes('personal_sign')",timeout=3000)
        assert page.evaluate("window.fetchCalls.some(url=>url.endsWith('/wallet'))")
        browser.close()
