"""Local verified-account doubles and injected wallet, never real wallet traffic."""
import json
import threading

import pytest
from playwright.sync_api import expect,sync_playwright
from werkzeug.serving import make_server

from tests.commerce.test_platform_routes import platform  # noqa:F401
from tests.commerce.test_reactive_wallet_routes import wallet_app  # noqa:F401
from tests.commerce.test_reactive_wallet import ACTOR,HASH,report
from tests.e2e.test_platform_journeys import signed_context


@pytest.fixture
def wallet_server(wallet_app):
    app,journal,p,row,now=wallet_app
    server=make_server('127.0.0.1',0,app,threaded=True)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield app,journal,p,row,now,f'http://127.0.0.1:{server.server_port}'
    finally:server.shutdown();thread.join(timeout=5)


def wallet_script(reject=False):
    return '''window.walletRequests=[];window.walletHandlers={};window.ethereum={
      on:(name,handler)=>{window.walletHandlers[name]=handler},
      request:async request=>{window.walletRequests.push(request);
        const response={eth_requestAccounts:[ACTOR],eth_accounts:[ACTOR],eth_chainId:'0x14a34',
          eth_getTransactionCount:'0x7',eth_getBalance:'0xde0b6b3a7640000',eth_estimateGas:'0x10000'};
        if(request.method==='eth_sendTransaction'){
          if(REJECT){const e=new Error('private-wallet-diagnostic');e.code=4001;throw e}return HASH;
        }
        if(Object.hasOwn(response,request.method))return response[request.method];throw Error('Unexpected wallet request');
      }};'''.replace('ACTOR',json.dumps(ACTOR)).replace('HASH',json.dumps(HASH)).replace('REJECT',str(reject).lower())


@pytest.mark.parametrize('width',[320,1280])
def test_inactive_wallet_ui_is_private_presentable_and_never_requests_wallet(wallet_server,width):
    app,_,_,row,_,url=wallet_server
    with sync_playwright() as p:
        browser=p.chromium.launch();context=signed_context(browser,app,'owner');page=context.new_page()
        page.set_viewport_size({'width':width,'height':900});page.add_init_script(wallet_script())
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(url+'/workspace/reactive/wallet/'+row['id'])
        expect(page.get_by_role('heading',name='Review each wallet transaction')).to_be_visible()
        expect(page.get_by_role('button',name='Connect reviewed wallet')).to_be_disabled()
        expect(page.get_by_role('button',name='Review and approve in wallet')).to_be_disabled()
        assert page.evaluate('walletRequests.length')==0
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert errors==[]
        context.close();browser.close()


@pytest.mark.parametrize('reject',[False,True])
def test_explicit_keyboard_wallet_approval_sends_exact_intent_once_and_records_uncertainty(wallet_server,reject):
    app,journal,plan,row,now,url=wallet_server
    journal.approve_preflight('owner',row['id'],report(plan,now[0]),approved_plan_sha256=plan['plan_sha256'])
    with sync_playwright() as p:
        browser=p.chromium.launch();context=signed_context(browser,app,'owner');page=context.new_page()
        page.add_init_script(wallet_script(reject));page.goto(url+'/workspace/reactive/wallet/'+row['id'])
        connect=page.get_by_role('button',name='Connect reviewed wallet');expect(connect).to_be_enabled()
        connect.focus();page.keyboard.press('Enter')
        review=page.get_by_role('checkbox',name='I reviewed this exact transaction',exact=False)
        expect(review).to_be_enabled();review.check()
        send=page.get_by_role('button',name='Review and approve in wallet');expect(send).to_be_enabled()
        send.focus();page.keyboard.press('Enter')
        expect(page.locator('#wallet-status')).to_contain_text('wallet request was rejected' if reject else 'hash recorded as unverified')
        requests=page.evaluate('walletRequests.filter(x=>x.method==="eth_sendTransaction")')
        assert len(requests)==1
        tx=requests[0]['params'][0]
        assert tx['nonce']=='0x7' and tx['chainId']=='0x14a34' and 'to' not in tx
        assert set(tx)=={'chainId','nonce','from','data','value','gas','maxFeePerGas','maxPriorityFeePerGas'}
        saved=journal.get('owner',row['id'])
        assert saved['steps'][0]['state']==('REVIEW' if reject else 'SUBMITTED_UNVERIFIED')
        assert not saved['signing_enabled']
        page.reload();expect(page.get_by_role('button',name='Review and approve in wallet')).to_be_disabled()
        assert page.evaluate('walletRequests.filter(x=>x.method==="eth_sendTransaction").length')==0
        context.close();browser.close()


def test_account_change_after_connection_locks_without_requesting_a_transaction(wallet_server):
    app,journal,plan,row,now,url=wallet_server
    journal.approve_preflight('owner',row['id'],report(plan,now[0]),approved_plan_sha256=plan['plan_sha256'])
    with sync_playwright() as p:
        browser=p.chromium.launch();context=signed_context(browser,app,'owner');page=context.new_page()
        page.add_init_script(wallet_script());page.goto(url+'/workspace/reactive/wallet/'+row['id'])
        page.get_by_role('button',name='Connect reviewed wallet').click()
        expect(page.get_by_role('checkbox',name='I reviewed this exact transaction',exact=False)).to_be_enabled()
        page.evaluate('walletHandlers.accountsChanged(["0x2222222222222222222222222222222222222222"])')
        expect(page.locator('#wallet-status')).to_contain_text('connected wallet account changed')
        assert page.evaluate('walletRequests.filter(x=>x.method==="eth_sendTransaction").length')==0
        assert journal.get('owner',row['id'])['state']=='LOCKED'
        context.close();browser.close()


def test_dependent_step_accepts_exact_remaining_budget_without_refunding_prior_spend(wallet_server):
    from tests.commerce.test_reactive_wallet import STEPS,receipt_rpc
    from integrations.reactive.wallet_journal import verify_receipt
    app,journal,plan,row,now,url=wallet_server
    prefix=[]
    for index in range(3):
        journal.approve_preflight('owner',row['id'],report(plan,now[0],prefix,
            journal.get('owner',row['id'])['spent_wei']),approved_plan_sha256=plan['plan_sha256'])
        journal.begin('owner',row['id'],STEPS[index])
        journal.report_submission('owner',row['id'],STEPS[index],HASH)
        rpc,_,_=receipt_rpc(plan,index)
        journal.confirm_receipt('owner',row['id'],verify_receipt(plan,STEPS[index],HASH,rpc,wall_clock=lambda:now[0]))
        prefix.append({'step':STEPS[index],'tx_hash':HASH})
    state=journal.get('owner',row['id'])
    journal.approve_preflight('owner',row['id'],report(plan,now[0],prefix,state['spent_wei']),
        approved_plan_sha256=plan['plan_sha256'])
    intent=plan['intents'][3]
    remaining=int(plan['approvedMaximumCostWei']['5318007'])-int(state['spent_wei']['5318007'])
    script=wallet_script().replace("eth_chainId:'0x14a34'",'eth_chainId:'+json.dumps(hex(5318007)))
    script=script.replace("eth_getTransactionCount:'0x7'",'eth_getTransactionCount:'+json.dumps(hex(int(intent['nonce']))))
    script=script.replace("eth_getBalance:'0xde0b6b3a7640000'",'eth_getBalance:'+json.dumps(hex(remaining)))
    with sync_playwright() as p:
        browser=p.chromium.launch();context=signed_context(browser,app,'owner');page=context.new_page()
        page.add_init_script(script);page.goto(url+'/workspace/reactive/wallet/'+row['id'])
        page.get_by_role('button',name='Connect reviewed wallet').click()
        page.get_by_role('checkbox',name='I reviewed this exact transaction',exact=False).check()
        page.get_by_role('button',name='Review and approve in wallet').click()
        expect(page.locator('#wallet-status')).to_contain_text('hash recorded as unverified')
        assert page.evaluate('walletRequests.filter(x=>x.method==="eth_sendTransaction").length')==1
        assert journal.get('owner',row['id'])['steps'][3]['state']=='SUBMITTED_UNVERIFIED'
        context.close();browser.close()
