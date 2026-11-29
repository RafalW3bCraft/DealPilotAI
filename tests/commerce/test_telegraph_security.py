import base64
import copy
import json
from concurrent.futures import ThreadPoolExecutor
import pytest
from integrations.telegraph.errors import AuthorizationDenied, InvalidQuote, PaymentRejected, ProviderTimeout
from integrations.telegraph.receipts import ReceiptStore
from tests.commerce.test_telegraph import (_purchaser,_buy,_json_response,_miner,_paid_body,verified_headers,CHALLENGE,ScriptedTransport)


def setup(tmp_path,challenge=None,response=None):
    transport=ScriptedTransport([_json_response(200,[_miner()]),_json_response(402,challenge or CHALLENGE),response or _json_response(200,_paid_body())])
    signatures=[]
    buyer=_purchaser(transport,ReceiptStore(tmp_path/'r.db'),signer=lambda c:signatures.append(c) or 'sig')
    return buyer,transport,signatures


def test_boolean_never_creates_authority(tmp_path):
    p,t,s=setup(tmp_path)
    with pytest.raises(AuthorizationDenied):_buy(p,authorization_id=None)
    assert not t.calls and not s


@pytest.mark.parametrize('field,value',[('asset','0x'+'aa'*20),('payTo','0x'+'aa'*20),('network','eip155:1'),('maxTimeoutSeconds',9999)])
def test_option_binding_prevents_signing(tmp_path,field,value):
    challenge=copy.deepcopy(CHALLENGE);challenge['accepts'][0][field]=value
    p,_,s=setup(tmp_path,challenge)
    with pytest.raises(InvalidQuote):_buy(p)
    assert not s


def test_only_selected_option_reaches_signer(tmp_path):
    c=copy.deepcopy(CHALLENGE);other=dict(c['accepts'][0],network='eip155:1');c['accepts'].insert(0,other)
    p,_,s=setup(tmp_path,c);assert _buy(p).paid
    assert len(s[0]['accepts'])==1 and s[0]['accepts'][0]['network']=='eip155:11155111'


def test_expired_challenge_prevents_signing(tmp_path):
    c=copy.deepcopy(CHALLENGE);c['expiresAt']=1
    p,_,s=setup(tmp_path,c)
    with pytest.raises(InvalidQuote):_buy(p)
    assert not s


@pytest.mark.parametrize('response',[_json_response(200,_paid_body(),{}),TimeoutError('after signing'),_json_response(500,{})])
def test_ambiguous_attempt_survives_restart_and_never_repays(tmp_path,response):
    p,t,s=setup(tmp_path,response=response)
    with pytest.raises((PaymentRejected,ProviderTimeout)):_buy(p)
    assert len(s)==1
    with p.ledger.connect() as db:a=dict(db.execute('SELECT * FROM telegraph_attempts').fetchone())
    assert a['state']=='requires_review'
    assert p.ledger.authorization(p.test_grant,'buyer-1','shop-1')['held']==10000
    with pytest.raises(PaymentRejected):_buy(p)
    assert len(t.calls)==3 and len(s)==1


@pytest.mark.parametrize('field,value',[('payer','0x'+'55'*20),('intent','OTHER'),('amount_uusdc',9999),('chain','eip155:1'),('tx_hash','0x'+'99'*32),('settlement','pending'),('receipt_hash','')])
def test_forged_consumption_never_marks_paid(tmp_path,field,value):
    h=verified_headers();d=json.loads(base64.b64decode(h['x-telegraph-receipt']));d[field]=value
    h['x-telegraph-receipt']=base64.b64encode(json.dumps(d).encode()).decode()
    p,_,_=setup(tmp_path,response=_json_response(200,_paid_body(),h))
    with pytest.raises(PaymentRejected):_buy(p)
    with p.ledger.connect() as db:assert db.execute('SELECT state FROM telegraph_attempts').fetchone()[0]=='requires_review'


def test_missing_chain_verifier_prevents_spending(tmp_path):
    p,_,s=setup(tmp_path);p.chain_verifier=None
    with pytest.raises(PaymentRejected):_buy(p)
    assert not s


def test_legacy_paid_claim_is_preserved_but_unverified(tmp_path):
    p,_,_=setup(tmp_path);r=_buy(p)
    legacy=ReceiptStore(tmp_path/'legacy.db');legacy.save(r)
    assert not legacy.get(r.idempotency_key).paid
    with legacy._connect() as db:assert db.execute('SELECT paid FROM telegraph_receipts').fetchone()[0]==1


def test_redirect_not_followed(monkeypatch):
    from integrations.telegraph.client import RequestsTransport
    from integrations.telegraph.errors import TelegraphError
    from types import SimpleNamespace
    options={}
    def request(*args,**kwargs):
        options.update(kwargs);return SimpleNamespace(status_code=302,headers={'Location':'https://attacker.invalid'},content=b'',close=lambda: None)
    monkeypatch.setattr('requests.request',request)
    with pytest.raises(TelegraphError):RequestsTransport().request('POST','https://devnode.telegraphprotocol.com/engine/v1/ask',{'PAYMENT-SIGNATURE':'private'},b'',5)
    assert options['allow_redirects'] is False


@pytest.mark.parametrize('header',['not base64','e30=','W10=','eyJ4IjoxLCJ4IjoyfQ=='])
def test_unreadable_or_duplicate_settlement_headers_fail_closed(tmp_path,header):
    h=verified_headers();h['payment-response']=header
    p,_,_=setup(tmp_path,response=_json_response(200,_paid_body(),h))
    with pytest.raises(PaymentRejected):_buy(p)


def test_chain_verifier_negative_retains_hold(tmp_path):
    p,_,_=setup(tmp_path);p.chain_verifier=lambda *args:{'verified':False}
    with pytest.raises(PaymentRejected):_buy(p)
    assert p.ledger.authorization(p.test_grant,'buyer-1','shop-1')['held']==10000


def test_wrong_signer_payer_never_signs(tmp_path):
    p,_,_=setup(tmp_path)
    class WrongSigner:
        payer_address='0x'+'99'*20
        def __call__(self,c):raise AssertionError('must never sign')
    p.signer=WrongSigner()
    with pytest.raises(AuthorizationDenied):_buy(p)


@pytest.mark.parametrize('budget', ['0', '-1', 'NaN', 'Infinity', 'garbage', 1.0, True, '1e999999'])
def test_invalid_asset_budget_is_rejected_before_spend(tmp_path, budget):
    from integrations.telegraph.workflow import CommerceIntelligence
    p, transport, signatures = setup(tmp_path)
    class Catalog:
        def search_products(self, *args, **kwargs):
            return []
    with pytest.raises(ValueError):
        CommerceIntelligence(p, Catalog()).advise('bitcoin', actor_id='buyer-1',
            merchant_id='shop-1', authorization_id=p.test_grant, workflow_id='workflow-1',
            idempotency_key='request-1', budget_usdc='0.02', asset_budget=budget)
    assert not transport.calls
    assert not signatures


def test_post_sign_timeout_exposes_owned_review_attempt_without_retry(tmp_path):
    from integrations.telegraph.errors import AttemptRequiresReview
    p, transport, signatures = setup(tmp_path, response=TimeoutError('after signing'))
    with pytest.raises(AttemptRequiresReview) as caught:
        _buy(p)
    attempt = p.ledger.status(caught.value.attempt_id, 'buyer-1', 'shop-1')
    assert attempt['state'] == 'requires_review'
    assert caught.value.payment_status == 'requires_review'
    with pytest.raises(AttemptRequiresReview) as repeated:
        _buy(p)
    assert repeated.value.attempt_id == caught.value.attempt_id
    assert len(signatures) == 1 and len(transport.calls) == 3


def test_failed_delivery_after_settlement_preserves_payment_state(tmp_path):
    from integrations.telegraph.errors import AttemptRequiresReview
    p, _, signatures = setup(tmp_path, response=_json_response(200, {'price_usd':'invalid'}))
    with pytest.raises(AttemptRequiresReview) as caught:
        _buy(p)
    attempt = p.ledger.status(caught.value.attempt_id, 'buyer-1', 'shop-1')
    assert attempt['state'] == 'settled' and attempt['delivery'] == 'pending'
    assert caught.value.payment_status == 'settled'
    assert p.ledger.authorization(p.test_grant, 'buyer-1', 'shop-1')['spent'] == 10000
    assert len(signatures) == 1


def test_idempotency_key_binds_full_shopping_context(tmp_path):
    from integrations.telegraph.workflow import CommerceIntelligence
    p, _, signatures = setup(tmp_path)
    class Catalog:
        def search_products(self, *args, **kwargs):
            return []
    workflow = CommerceIntelligence(p, Catalog())
    args=dict(actor_id='buyer-1',merchant_id='shop-1',authorization_id=p.test_grant,
              workflow_id='workflow-1',idempotency_key='request-1',budget_usdc='0.02')
    workflow.advise('first bitcoin product',asset_budget='1',**args)
    with pytest.raises(PaymentRejected):
        workflow.advise('second bitcoin product',asset_budget='1',**args)
    with pytest.raises(PaymentRejected):
        workflow.advise('first bitcoin product',asset_budget='2',**args)
    assert len(signatures)==1


def test_documented_decimal_string_consumption_amount(tmp_path):
    headers=verified_headers()
    receipt=json.loads(base64.b64decode(headers['x-telegraph-receipt']))
    receipt['amount_uusdc']='10000'
    headers['x-telegraph-receipt']=base64.b64encode(json.dumps(receipt).encode()).decode()
    p,_,_=setup(tmp_path,response=_json_response(200,_paid_body(),headers))
    assert _buy(p).paid
