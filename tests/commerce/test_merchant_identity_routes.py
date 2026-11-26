import pytest
from flask import Flask
from types import SimpleNamespace
from web.auth import csrf_token
from web.merchant_identity import register_identity


@pytest.fixture
def app(tmp_path):
    app=Flask(__name__);app.secret_key='test-only-strong-session-secret'
    config=SimpleNamespace(ENABLE_MERCHANT_ACCOUNTS=True,COMMERCE_DATABASE_URL=f'sqlite:///{tmp_path}/identity.db',TELEGRAPH_RECEIPT_DB=str(tmp_path/'grants.db'))
    register_identity(app,config)
    app.add_url_rule('/csrf',view_func=lambda:{'csrf_token':csrf_token()})
    yield app
    app.extensions['merchant_accounts'].close()


def login(app,role='owner'):
    service=app.extensions['merchant_accounts']
    owner=service.bootstrap_owner('owner@example.com','correct-long-password','Shop')
    client=app.test_client();csrf=client.get('/csrf').json['csrf_token']
    response=client.post('/api/merchant/accounts/login',json={'email':'owner@example.com','password':'correct-long-password','organization_id':owner['organization_id'],'csrf_token':csrf})
    assert response.status_code==200
    return client,owner


def test_csrf_session_revoke_and_forgery(app):
    client,owner=login(app)
    assert client.get('/api/merchant/accounts/me').json==owner
    assert client.post('/api/merchant/invitations',json={'email':'staff@example.com'}).status_code==403
    csrf=client.get('/csrf').json['csrf_token']
    response=client.post('/api/merchant/invitations',json={'email':'staff@example.com','csrf_token':csrf})
    assert response.status_code==201
    with client.session_transaction() as session:token=session['merchant_account_token']
    app.extensions['merchant_accounts'].revoke_session(token)
    assert client.get('/api/merchant/accounts/me').status_code==403
    with client.session_transaction() as session:session['merchant_account_token']='forged-token-of-adequate-length-12345'
    assert client.get('/api/merchant/accounts/me').status_code==403


def test_authorization_requires_real_account_and_is_actor_owned(app):
    import time
    client,owner=login(app)
    csrf=client.get('/csrf').json['csrf_token']
    data=dict(workflow_id='w',intent='CRYPTO_PRICE_USD',network='eip155:11155111',asset='0x'+'11'*20,recipient='0x'+'22'*20,payer='0x'+'33'*20,expires_at=int(time.time())+3600,aggregate_limit_usdc='0.03',csrf_token=csrf)
    response=client.post('/api/intelligence/telegraph/authorizations',json=data)
    assert response.status_code==201
    identifier=response.json['authorization_id']
    status=client.get('/api/intelligence/telegraph/authorizations/'+identifier)
    assert status.json['actor']==owner['user_id'] and status.json['limit_atomic']==30000
    assert app.test_client().get('/api/intelligence/telegraph/authorizations/'+identifier).status_code==403
    assert client.post('/api/intelligence/telegraph/authorizations/'+identifier+'/revoke',json={'csrf_token':csrf}).status_code==200
    assert client.get('/api/intelligence/telegraph/authorizations/'+identifier).json['revoked']==1


def test_catalog_api_roles_import_stock_export_and_logout(app):
    from tests.commerce.test_merchant_catalog import product
    client,owner=login(app)
    csrf=client.get('/csrf').json['csrf_token']
    assert client.post('/api/merchant/catalog/import',json={'products':[product().model_dump(mode='json')],'csrf_token':csrf}).status_code==200
    exported=client.get('/api/merchant/catalog').json
    assert exported['products'][0]['stock']==3
    adjusted=client.post('/api/merchant/catalog/SKU-1/stock',json={'delta':-1,'reason':'stock count','version':1,'csrf_token':csrf})
    assert adjusted.json['stock']==2
    assert len(client.get('/api/merchant/catalog/stock-events').json['events'])==2
    assert client.post('/api/merchant/catalog/missing/stock',json={'delta':1,'reason':'count','csrf_token':csrf}).status_code==404
    assert client.post('/api/merchant/catalog/SKU-1/stock',json={'delta':-3,'reason':'count','csrf_token':csrf}).status_code==400
    assert client.post('/api/merchant/accounts/logout',json={'csrf_token':csrf}).status_code==200
    assert client.get('/api/merchant/catalog').status_code==403


def test_accept_invitation_route_and_invalid_data(app):
    client,owner=login(app)
    csrf=client.get('/csrf').json['csrf_token']
    invitation=client.post('/api/merchant/invitations',json={'email':'viewer@example.com','csrf_token':csrf}).json['invitation_token']
    visitor=app.test_client();csrf2=visitor.get('/csrf').json['csrf_token']
    accepted=visitor.post('/api/merchant/invitations/accept',json={'token':invitation,'password':'a-strong-test-password','csrf_token':csrf2})
    assert accepted.status_code==201
    assert visitor.post('/api/merchant/invitations/accept',json={'token':invitation,'password':'a-strong-test-password','csrf_token':csrf2}).status_code==400
    assert visitor.post('/api/merchant/accounts/login',json={'email':'viewer@example.com','organization_id':owner['organization_id'],'password':'a-strong-test-password','csrf_token':csrf2}).status_code==200
    csrf3=visitor.get('/csrf').json['csrf_token']
    assert visitor.post('/api/merchant/invitations',json={'email':'blocked@example.com','csrf_token':csrf3}).status_code==403
    assert visitor.post('/api/merchant/catalog/import',json={'products':[],'csrf_token':csrf3}).status_code==403
    assert visitor.post('/api/merchant/accounts/logout',json=[],headers={'X-CSRF-Token':csrf3}).status_code==400


def test_owner_can_revoke_pending_invitation(app):
    client,_ = login(app)
    csrf = client.get('/csrf').json['csrf_token']
    token = client.post('/api/merchant/invitations',json={'email':'revoke@example.com',
        'csrf_token':csrf}).json['invitation_token']
    result=client.post('/api/merchant/invitations/revoke',json={'token':token,'csrf_token':csrf})
    assert result.status_code==200 and result.json['revoked'] is True
    visitor=app.test_client(); other_csrf=visitor.get('/csrf').json['csrf_token']
    assert visitor.post('/api/merchant/invitations/accept',json={'token':token,
        'password':'a-strong-test-password','csrf_token':other_csrf}).status_code==400


def test_individual_merchant_can_view_market_reference_outside_demo(app):
    from jinja2 import ChoiceLoader,DictLoader
    from pathlib import Path
    from web.market_references import register_market
    config=SimpleNamespace(ENABLE_CMC=True, DEMO_MODE=False, DASHBOARD_TOKEN='old-shared-token')
    app.extensions['dealpilot']={'config':config}
    app.template_folder=str(Path(__file__).resolve().parents[2]/'templates')
    app.jinja_loader=ChoiceLoader([DictLoader({'commerce_base.html':'{% block content %}{% endblock %}'}), app.jinja_loader])
    app.add_url_rule('/merchant',endpoint='commerce.merchant',view_func=lambda:'legacy')
    app.add_url_rule('/shop',endpoint='commerce.shop',view_func=lambda:'shop')
    register_market(app,config)
    class FakeMarket:
        def latest_usd_quote(self,symbol):
            return dict(id=1,symbol=symbol,price='70000.00',last_updated='2026-11-20T00:00:00Z')
    app.extensions['cmc_market']=FakeMarket()
    assert app.test_client().get('/merchant/market-references').status_code in (401,403,404)
    assert app.test_client().get('/merchant/market-references',headers={'Authorization':'Bearer old-shared-token'}).status_code in (401,403,404)
    client,_=login(app)
    result=client.get('/merchant/market-references?symbol=BTC')
    assert result.status_code==200
    assert b'70000.00' in result.data and b'CoinMarketCap' in result.data
    assert b'not a checkout exchange rate' in result.data
    with client.session_transaction() as session: token=session['merchant_account_token']
    app.extensions['merchant_accounts'].revoke_session(token)
    assert client.get('/merchant/market-references').status_code in (401,403,404)


def test_create_catalog_product_rejects_replay_and_requires_csrf(app):
    from tests.commerce.test_merchant_catalog import product
    client, _ = login(app)
    data = {'product': product().model_dump(mode='json')}
    assert client.post('/api/merchant/catalog', json=data).status_code == 403
    csrf = client.get('/csrf').json['csrf_token']
    assert client.post('/api/merchant/catalog', json=data, headers={'X-CSRF-Token': csrf}).status_code == 201
    assert client.post('/api/merchant/catalog', json=data, headers={'X-CSRF-Token': csrf}).status_code == 400
    assert len(client.get('/api/merchant/catalog').json['products']) == 1


def test_registration_security_headers_csrf_single_use_and_throttle(app):
    client, _ = login(app)
    csrf = client.get('/csrf').json['csrf_token']
    invitation = client.post('/api/merchant/invitations', json={
        'email': 'staff@example.com', 'csrf_token': csrf,
    })
    assert invitation.status_code == 201
    assert invitation.headers['Cache-Control'] == 'no-store'
    token = invitation.json['invitation_token']
    visitor = app.test_client()
    assert visitor.get('/merchant/account/register').headers['Referrer-Policy'] == 'no-referrer'
    assert visitor.post('/api/merchant/invitations/accept', json={
        'token': token, 'password': 'a-strong-test-password',
    }).status_code == 403
    visitor_csrf = visitor.get('/csrf').json['csrf_token']
    data = {'token': token, 'password': 'a-strong-test-password', 'csrf_token': visitor_csrf}
    assert visitor.post('/api/merchant/invitations/accept', json=data).status_code == 201
    assert visitor.get('/api/merchant/accounts/me').status_code == 403
    for _ in range(9):
        assert visitor.post('/api/merchant/invitations/accept', json=data).status_code == 400
    assert visitor.post('/api/merchant/invitations/accept', json=data).status_code == 429
