"""Private loopback HTTP only, verified identity/provider doubles, no wallet calls."""
import pytest

from integrations.reactive.wallet_journal import WalletJournal
from tests.commerce.test_platform_routes import platform,actor_client,post  # noqa:F401
from tests.commerce.test_reactive_wallet import plan,report,STEPS,HASH
from web.reactive_wallet import register_reactive_wallet


@pytest.fixture
def wallet_app(platform,tmp_path):
    app,directory=platform
    app.config['REACTIVE_PRIVATE_PROFILE']=True
    now=[2_000_000_000]
    journal=WalletJournal(tmp_path/'wallet.sqlite3',clock=lambda:now[0])
    p=plan();row=journal.prepare('owner',p,approved_plan_sha256=p['plan_sha256'])
    register_reactive_wallet(app,journal)
    return app,journal,p,row,now


def test_private_blueprint_requires_opt_in_and_verified_accounts(platform,tmp_path):
    app,_=platform
    journal=WalletJournal(tmp_path/'wallet.sqlite3')
    with pytest.raises(ValueError):register_reactive_wallet(app,journal)


def test_owner_only_no_store_and_no_activation_or_confirmation_http_routes(wallet_app):
    app,_,_,row,_=wallet_app
    path='/api/workspace/reactive/wallet/'+row['id']
    assert app.test_client().get(path).status_code==401
    assert actor_client(app,'merchant').get(path).status_code==403
    owner=actor_client(app,'owner')
    response=owner.get(path)
    assert response.status_code==200 and response.headers['Cache-Control']=='no-store'
    assert response.json['signing_enabled'] is False
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
    assert owner.get('/workspace/reactive/wallet/'+row['id']).status_code==200
    assert post(owner,path+'/approve',{'manually_approved':True}).status_code==404
    assert post(owner,path+'/confirm',{'success':True}).status_code==404
    assert post(owner,path+'/begin',{'step':STEPS[0]}).status_code==403
    assert owner.get(path,headers={'Host':'attacker.example'}).status_code==403
    assert owner.get(path,environ_overrides={'REMOTE_ADDR':'8.8.8.8'}).status_code==403


def test_csrf_and_actor_injection_cannot_create_an_attempt(wallet_app):
    app,journal,p,row,now=wallet_app
    journal.approve_preflight('owner',row['id'],report(p,now[0]),approved_plan_sha256=p['plan_sha256'])
    owner=actor_client(app,'owner');path='/api/workspace/reactive/wallet/'+row['id']
    assert owner.post(path+'/begin',json={'step':STEPS[0]}).status_code==403
    assert post(owner,path+'/begin',{'step':STEPS[0],'actor':'merchant'}).status_code==400
    first=post(owner,path+'/begin',{'step':STEPS[0]})
    assert first.status_code==200 and first.json['observation']=='UNKNOWN'
    assert post(owner,path+'/begin',{'step':STEPS[0]}).status_code==403
    reported=post(owner,path+'/submitted',{'step':STEPS[0],'tx_hash':HASH})
    assert reported.status_code==200 and reported.json['independently_verified'] is False
    assert post(owner,path+'/begin',{'step':STEPS[1]}).status_code==403


def test_live_owner_revocation_denies_existing_browser_session(wallet_app):
    app,_,_,row,_=wallet_app
    owner=actor_client(app,'owner');path='/api/workspace/reactive/wallet/'+row['id']
    assert owner.get(path).status_code==200
    app.extensions['merchant_directory'].is_platform_owner=lambda _:False
    assert owner.get(path).status_code==403


def test_private_proxy_origin_and_unknown_actor_values_are_rejected(wallet_app):
    app,_,_,row,_=wallet_app
    owner=actor_client(app,'owner');path='/api/workspace/reactive/wallet/'+row['id']
    assert owner.get(path,headers={'X-Forwarded-For':'127.0.0.1'}).status_code==403
    assert owner.get(path,environ_overrides={'REMOTE_ADDR':'not-an-address'}).status_code==403
    csrf=owner.get('/api/csrf').json['csrf_token']
    assert owner.post(path+'/begin',json={'step':STEPS[0]},
        headers={'Origin':'http://attacker.example','X-CSRF-Token':csrf}).status_code==403
    assert owner.get('/api/workspace/reactive/wallet/not-an-id').status_code==403


def test_lock_is_authenticated_csrf_protected_and_storage_errors_are_generic(wallet_app,monkeypatch):
    app,journal,p,row,now=wallet_app
    owner=actor_client(app,'owner');path='/api/workspace/reactive/wallet/'+row['id']
    journal.approve_preflight('owner',row['id'],report(p,now[0]),approved_plan_sha256=p['plan_sha256'])
    assert post(owner,path+'/lock',{'reason':'unknown-send','actor':'owner'}).status_code==400
    assert post(owner,path+'/lock',{'reason':'unknown-send'}).status_code==200
    assert post(owner,path+'/begin',{'step':STEPS[0]}).status_code==403
    def failed(*_):raise RuntimeError('private-secret-value')
    monkeypatch.setattr(journal,'get',failed)
    result=owner.get(path)
    assert result.status_code==503 and b'private-secret' not in result.data
