from concurrent.futures import ThreadPoolExecutor
import pytest
from integrations.telegraph.ledger import SpendingLedger
from integrations.telegraph.errors import AuthorizationDenied, BudgetExceeded, PaymentRejected


def grant(ledger, **kw):
    args=dict(actor='a', merchant='m', workflow='w', intent='CRYPTO_PRICE_USD',network='eip155:11155111',asset='0x'+'11'*20,recipient='0x'+'22'*20,payer='0x'+'33'*20,expires=2000,limit=20000)
    args.update(kw)
    return ledger.authorize(**args)


def reserve(l,g,key='k',digest='digest',amount=10000):
    return l.reserve(g,actor='a',merchant='m',workflow='w',key=key,digest=digest,amount=amount,
        payment_snapshot=dict(network='eip155:11155111',asset='0x'+'11'*20,recipient='0x'+'22'*20,
                              payer='0x'+'33'*20,amount=amount,deadline=2000))


def test_no_permission_from_boolean_or_unknown_grant(tmp_path):
    l=SpendingLedger(tmp_path/'l.db',clock=lambda:1000)
    with pytest.raises(AuthorizationDenied):reserve(l,'missing')


def test_atomic_cumulative_budget_and_replay(tmp_path):
    l=SpendingLedger(tmp_path/'l.db',clock=lambda:1000);g=grant(l,limit=10000)
    with ThreadPoolExecutor(max_workers=8) as p:
        results=list(p.map(lambda _:reserve(l,g),range(8)))
    assert sum(created for _,created in results)==1
    assert len({r['id'] for r,_ in results})==1
    assert l.authorization(g,'a','m')['held']==10000
    with pytest.raises(BudgetExceeded):reserve(l,g,key='other')
    with pytest.raises(PaymentRejected):reserve(l,g,digest='changed')
    with pytest.raises(AuthorizationDenied):l.status(results[0][0]['id'],'other','m')


def test_revocation_prevents_signing_and_ambiguity_retains_budget(tmp_path):
    l=SpendingLedger(tmp_path/'l.db',clock=lambda:1000);g=grant(l)
    a,_=reserve(l,g);l.revoke(g,'a','m')
    with pytest.raises(AuthorizationDenied):l.start_signing(a['id'])
    assert l.status(a['id'],'a','m')['state']=='reserved'
    g=grant(l);a,_=reserve(l,g,key='other');l.start_signing(a['id'])
    l.review(a['id'],'timeout')
    restarted=SpendingLedger(l.path,clock=lambda:3000)
    assert restarted.status(a['id'],'a','m')['state']=='requires_review'
    assert restarted.authorization(g,'a','m')['held']==10000
    with pytest.raises(PaymentRejected):restarted.start_signing(a['id'])


def test_completion_is_atomic_idempotent_and_receipt_identity_unique(tmp_path):
    l=SpendingLedger(tmp_path/'l.db',clock=lambda:1000);g=grant(l)
    a,_=reserve(l,g);l.start_signing(a['id'])
    evidence={'receipt_hash':'receipt1','tx_hash':'tx1'}
    l.settle(a['id'],evidence);l.settle(a['id'],evidence)
    assert l.authorization(g,'a','m')['spent']==10000
    assert l.authorization(g,'a','m')['held']==0
    assert l.status(a['id'],'a','m')['delivery']=='pending'
    l.deliver(a['id']);assert l.status(a['id'],'a','m')['delivery']=='delivered'
    b,_=reserve(l,g,key='second');l.start_signing(b['id'])
    with pytest.raises(PaymentRejected):l.settle(b['id'],evidence)
    # One transaction can cover distinct consumption receipts.
    l.settle(b['id'],dict(evidence,receipt_hash='receipt2'))
    assert l.authorization(g,'a','m')['spent']==20000


@pytest.mark.parametrize('changes',[{'limit':True},{'limit':0},{'expires':999},{'network':'eip155:1'},{'asset':'bad'},{'actor':''}])
def test_invalid_grant(tmp_path,changes):
    l=SpendingLedger(tmp_path/'l.db',clock=lambda:1000)
    with pytest.raises((ValueError,AuthorizationDenied)):grant(l,**changes)
