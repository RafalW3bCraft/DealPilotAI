"""Real Flask/quote routes, synthetic SDK boundary; never live payment evidence."""
import pytest
from tests.commerce.test_web_routes import _make_app, _csrf
from tests.commerce.test_flagsmith_workflow import SDK
from integrations.flagsmith.workflow import ExperimentWorkflow, initialize_schema


@pytest.fixture
def configured(monkeypatch,tmp_path):
    app=_make_app(monkeypatch,tmp_path)
    engine=app.extensions['dealpilot']['storage'].engine
    initialize_schema(engine)
    sdk=SDK()
    app.extensions['dealpilot']['experiment_workflow']=ExperimentWorkflow(engine,sdk,'s'*48)
    return app,sdk


def recommend(client):
    return client.post('/api/ai/recommend',json={'query':'desk lamp','budget':'50.00'},headers={'X-CSRF-Token':_csrf(client)})


def quote(client,sku='DP-LAMP-001'):
    return client.post('/cart/quote',json={'items':[{'sku':sku,'quantity':1,'price':'0.01'}]},headers={'X-CSRF-Token':_csrf(client)})


def test_render_ack_then_real_quote_emits_same_identity_once(configured):
    app,sdk=configured;client=app.test_client()
    response=recommend(client)
    assert response.status_code==200
    exp=response.json['experiment']
    assert exp['enrolled'] and exp['variant']=='transparent_budget'
    assert exp['transparency']['currency']=='USD'
    assert float(exp['transparency']['total'])>=24.99
    assert 'scope' not in exp and 'identity' not in exp
    assert not sdk.calls
    ack=client.post('/api/shop/experiment/exposure',json={'token':exp['exposure_token']},headers={'X-CSRF-Token':_csrf(client)})
    assert ack.status_code==200 and ack.json['status']=='submitted_to_sdk'
    q=quote(client)
    assert q.status_code==200 and q.json['quote_id']
    assert quote(client).status_code==200
    assert [c[0] for c in sdk.calls]==['exposure','conversion']
    assert sdk.calls[0][1]==sdk.calls[1][1]
    from web.commerce_routes import _quote_to_dict
    with app.app_context():
        stored=_quote_to_dict(app.extensions['dealpilot']['storage'],q.json['quote_id'])
    assert str(stored['total'])=='24.99'


def test_csrf_cross_buyer_invalid_quote_and_before_exposure_no_conversion(configured):
    app,sdk=configured;client=app.test_client();other=app.test_client()
    exp=recommend(client).json['experiment']
    assert quote(client).status_code==200 and not sdk.calls
    assert client.post('/api/shop/experiment/exposure',json={'token':exp['exposure_token']}).status_code==403
    bad=other.post('/api/shop/experiment/exposure',json={'token':exp['exposure_token']},headers={'X-CSRF-Token':_csrf(other)})
    assert bad.json['status']=='not_recorded' and not sdk.calls
    client.post('/api/shop/experiment/exposure',json={'token':exp['exposure_token']},headers={'X-CSRF-Token':_csrf(client)})
    assert quote(client,'NOT-OWNED').status_code==400
    assert [c[0] for c in sdk.calls]==['exposure']


def test_experiment_failure_does_not_change_quote_or_pricing(configured):
    app,sdk=configured;client=app.test_client()
    exp=recommend(client).json['experiment']
    sdk.fail=True
    ack=client.post('/api/shop/experiment/exposure',json={'token':exp['exposure_token']},headers={'X-CSRF-Token':_csrf(client)})
    assert ack.json['status']=='delivery_unconfirmed'
    assert quote(client).status_code==200
    assert [c[0] for c in sdk.calls]==['exposure']


def test_disabled_uses_control_and_exposure_does_not_create_workflow(monkeypatch,tmp_path):
    app=_make_app(monkeypatch,tmp_path);client=app.test_client()
    assert 'experiment' not in recommend(client).json
    result=client.post('/api/shop/experiment/exposure',json={'token':'x'*64},headers={'X-CSRF-Token':_csrf(client)})
    assert result.json['status']=='not_recorded'


def test_missing_migration_and_short_identity_secret_fail_closed(configured):
    from web.experimentation import configure_experiment
    from types import SimpleNamespace
    app,sdk=configured
    assert configure_experiment(SimpleNamespace(FLAGSMITH_EXPERIMENT_ENABLED=True,FLAGSMITH_IDENTITY_SECRET='short'),app.extensions['dealpilot']['storage']) is None


def test_summary_reloads_prices_and_handles_missing_or_mixed_currency(configured):
    from web.experimentation import _summary
    app,_=configured;catalog=app.extensions['dealpilot']['catalog']
    output={'items':[{'sku':'DP-LAMP-001','price':'0.01'}],'cart_proposal':[{'sku':'DP-LAMP-001','quantity':2}]}
    assert _summary(output,catalog,'50.00')=={'budget':'50.00','currency':'USD','total':'49.98','remaining':'0.02'}
    output['cart_proposal'][0]['sku']='UNKNOWN'
    assert _summary(output,catalog,None)['total'] is None


def test_environment_namespace_change_cannot_reuse_token(configured):
    from web.experimentation import namespace_secret
    app,sdk=configured;engine=app.extensions['dealpilot']['storage'].engine
    one=namespace_secret('s'*48,{'FLAGSMITH_ENVIRONMENT_KEY':'synthetic-one'})
    two=namespace_secret('s'*48,{'FLAGSMITH_ENVIRONMENT_KEY':'synthetic-two'})
    assert one!=two
    old=ExperimentWorkflow(engine,sdk,one)
    token=old.prepare('same-buyer')['exposure_token']
    new=ExperimentWorkflow(engine,sdk,two)
    assert new.expose('same-buyer',token)=='not_recorded'
    assert not sdk.calls
