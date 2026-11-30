"""Real private PG history and browser sessions; synthetic model/chain identities."""
from types import SimpleNamespace

import pytest
from sqlalchemy import text

from tests.commerce.test_platform_routes import platform, actor_client  # noqa: F401
from tests.integration.test_reactive_operating_advice import operating, dispatch  # noqa: F401
from tests.integration.test_reactive_advice_postgres import workflow  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def workspace(platform, operating):
    from web.reactive_workspace import register_reactive_workspace
    app, _ = platform
    operations = operating[6]
    app.extensions['merchant_directory'] = operations.directory
    register_reactive_workspace(app, operations, SimpleNamespace(REACTIVE_SAMPLE_PROFILE=True))
    return app, operating


def test_private_workspace_requires_existing_verified_identity(workspace):
    app, state = workspace
    org = state[7]['organization_id']
    public = app.test_client()
    assert public.get('/workspace/reactive').status_code == 302
    assert public.get('/api/workspace/reactive/' + org).status_code == 401
    assert actor_client(app, 'shopper').get('/api/workspace/reactive/' + org).status_code == 403


def test_queued_discovery_is_visible_without_claiming_a_model_attempt(workspace):
    app, state = workspace
    body = actor_client(app, 'merchant').get('/api/workspace/reactive/' + state[7]['organization_id']).json
    assert len(body['events']) == 1
    item = body['events'][0]
    assert item['state'] == 'PENDING' and item['recorded_state'] == 'LEASED'
    assert item['recommendation'] is None and item['inference_attempt_recorded'] is False
    assert len(body['deployments']) == 1 and body['deployments'][0]['fresh_deployment_check'] is False
    assert not state[3]


@pytest.mark.parametrize('kind,state_name',[('INVALIDATED','INVALIDATED'),('UNAVAILABLE','UNAVAILABLE'),('REVIEW','REVIEW')])
def test_preclaim_observations_are_visible_without_a_model_claim(workspace,kind,state_name):
    app,state=workspace
    state[6].append_observation(state[7]['id'],state[8]['id'],kind,{'source':'foreground','reason':'read-only-test'})
    body=actor_client(app,'merchant').get('/api/workspace/reactive/'+state[7]['organization_id']).json
    assert body['events'][0]['state']==state_name
    assert body['events'][0]['inference_attempt_recorded'] is False
    page=actor_client(app,'merchant').get('/workspace/reactive')
    assert state_name in page.text and 'no model attempt is recorded' in page.text
    assert not state[3]


@pytest.mark.parametrize('status,state_name',[('review','REVIEW'),('unavailable','UNAVAILABLE'),('pending','PENDING')])
def test_latest017_progress_derives_preclaim_state_and_can_supersede_old_outage(workspace,status,state_name):
    from commerce.reactive_foreground_store import ForegroundStore,migrate_foreground
    from commerce.reactive_foreground import ForegroundWorker
    app,state=workspace
    operations,grant,queue=state[6],state[7],state[8]
    migrate_foreground(operations.engine)
    store=ForegroundStore(operations)
    worker=ForegroundWorker(state[0],store,start_blocks={'origin':0,'reactive':0,'destination':0})
    progress=worker._initial(queue)
    progress['status']=status
    operations.append_observation(grant['id'],queue['id'],'UNAVAILABLE',{'source':'foreground','reason':'earlier-outage'})
    with store.session(grant['id']) as fence:
        store.save_progress(grant['id'],queue['id'],queue['lease_token'],fence,
                            expected_revision=0,progress=progress)
    response=actor_client(app,'merchant').get('/api/workspace/reactive/'+grant['organization_id'])
    assert response.status_code==200 and response.json['events'][0]['state']==state_name
    assert 'progress_json' not in response.text and not state[3]


@pytest.mark.parametrize('kind',['REVIEW','INVALIDATED'])
def test_retained_safety_observation_dominates_pending_progress(workspace,kind):
    from commerce.reactive_foreground_store import ForegroundStore,migrate_foreground
    from commerce.reactive_foreground import ForegroundWorker
    app,state=workspace
    operations,grant,queue=state[6],state[7],state[8]
    migrate_foreground(operations.engine)
    store=ForegroundStore(operations)
    worker=ForegroundWorker(state[0],store,start_blocks={'origin':0,'reactive':0,'destination':0})
    with store.session(grant['id']) as fence:
        store.save_progress(grant['id'],queue['id'],queue['lease_token'],fence,
            expected_revision=0,progress=worker._initial(queue))
    operations.append_observation(grant['id'],queue['id'],kind,{'reason':'manual-safety-review'})
    response=actor_client(app,'merchant').get('/api/workspace/reactive/'+grant['organization_id'])
    assert response.status_code==200 and response.json['events'][0]['state']==kind
    assert response.json['events'][0]['recommendation'] is None and not state[3]


def test_workspace_history_is_private_bounded_and_honest_about_freshness(workspace):
    app, state = workspace
    result = dispatch(state)
    client = actor_client(app, 'merchant')
    org = state[7]['organization_id']
    response = client.get('/api/workspace/reactive/' + org)
    assert response.status_code == 200
    body = response.get_json()
    assert len(body['events']) == 1 and body['events'][0]['id'] == result['id']
    item = body['events'][0]
    assert item['state'] == 'COMPLETED' and item['fresh_chain_check'] is False
    assert item['evidence_kind'] == 'synthetic-model'
    assert len(item['transactions']) == 3
    assert 'grant_json' not in response.text and 'grant_digest' not in response.text
    assert 'firebase_session' not in response.text and 'sku_versions' not in response.text
    assert response.headers['Cache-Control'] == 'no-store'
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
    assert client.post('/api/workspace/reactive/' + org, json={}).status_code == 405
    detail = client.get('/api/workspace/reactive/' + org + '/runs/' + result['id'])
    assert detail.status_code == 200 and detail.json['id'] == result['id']


def test_revoked_grant_history_read_does_not_grant_new_dispatch(workspace):
    app, state = workspace
    result = dispatch(state)
    state[6].revoke_grant('merchant', state[7]['id'])
    state[4][0] += 7200
    client = actor_client(app, 'merchant')
    detail = client.get('/api/workspace/reactive/' + state[7]['organization_id'] + '/runs/' + result['id'])
    assert detail.status_code == 200 and detail.json['state'] == 'COMPLETED'
    assert len(state[3]) == 1


def test_current_membership_and_role_required_even_for_retained_history(workspace):
    app, state = workspace
    dispatch(state)
    client = actor_client(app, 'merchant')
    org = state[7]['organization_id']
    with state[0].engine.begin() as conn:
        conn.execute(text("UPDATE platform_memberships SET role='viewer' WHERE actor_id='merchant'"))
    assert client.get('/api/workspace/reactive/' + org).status_code == 403


def test_cross_tenant_or_unowned_run_id_is_denied(workspace):
    app, state = workspace
    result = dispatch(state)
    client = actor_client(app, 'merchant')
    org = state[7]['organization_id']
    assert client.get('/api/workspace/reactive/' + 'a' * 36).status_code == 403
    assert client.get('/api/workspace/reactive/' + org + '/runs/' + 'a' * 32).status_code == 403
    assert actor_client(app, 'owner').get('/api/workspace/reactive/' + org + '/runs/' + result['id']).status_code == 403


def test_invalidation_is_derived_without_rewriting_completed_result(workspace):
    app, state = workspace
    result = dispatch(state)
    operations, grant, queue = state[6], state[7], state[8]
    operations.append_observation(grant['id'], queue['id'], 'INVALIDATED', {'reason': 'reorg'})
    detail = actor_client(app, 'merchant').get('/api/workspace/reactive/' + grant['organization_id'] + '/runs/' + result['id'])
    assert detail.status_code == 200 and detail.json['state'] == 'INVALIDATED'
    assert detail.json['recorded_state'] == 'COMPLETED' and detail.json['recommendation'] is None
    assert state[0].get(result['id'])['state'] == 'COMPLETED' and len(state[3]) == 1


def test_sample_workspace_page_labels_context_and_escapes_untrusted_names(workspace):
    app, state = workspace
    dispatch(state)
    page = actor_client(app, 'merchant').get('/workspace/reactive?organization=' + state[7]['organization_id'])
    assert page.status_code == 200
    assert 'Reactive PriceGuard' in page.text and 'Isolated sample' in page.text
    assert 'Historical observation' in page.text and 'synthetic-model' in page.text
    assert 'Run inference' not in page.text and 'Connect wallet' not in page.text
    assert 'No purchase or payment is authorized' in page.text


def test_registration_rejects_different_directory_and_missing_account_runtime(platform, operating):
    from web.reactive_workspace import register_reactive_workspace
    app, _ = platform
    with pytest.raises(ValueError):
        register_reactive_workspace(app, operating[6], SimpleNamespace())


def test_history_read_limits_are_bound_to_verified_account(workspace):
    app,state=workspace
    app.extensions['shared_request_limits'].clock=lambda:1200
    path='/api/workspace/reactive/'+state[7]['organization_id']
    client=actor_client(app,'merchant')
    for _ in range(30):
        assert client.get(path).status_code==200
    denied=actor_client(app,'merchant').get(path)
    assert denied.status_code==429 and denied.headers['Retry-After']=='60'


def test_private_page_has_honest_empty_state_for_verified_nonmerchant(workspace):
    app,_=workspace
    response=actor_client(app,'shopper').get('/workspace/reactive')
    assert response.status_code==200 and 'No approved merchant access' in response.text


def test_bounded_provenance_is_projected_without_private_provider_fields(workspace,monkeypatch):
    from dataclasses import replace
    app,state=workspace
    original=state[0]._infer
    def infer(*args):
        return replace(original(*args),model_observation={'provider':'featherless',
            'reported_model':'reviewed-model','response_id':'response-test','api_key':'private-marker',
            'usage':{'prompt_tokens':5,'completion_tokens':True,'total_tokens':8,'secret':'private-marker'}})
    monkeypatch.setattr(state[0],'_infer',infer)
    result=dispatch(state)
    response=actor_client(app,'merchant').get('/api/workspace/reactive/'+state[7]['organization_id']+'/runs/'+result['id'])
    assert response.status_code==200 and 'private-marker' not in response.text
    assert response.json['provenance']['reported_model']=='reviewed-model'
    assert response.json['provenance']['usage']=={'prompt_tokens':5,'total_tokens':8}


def test_storage_failure_is_generic_and_does_not_expose_connection_details(workspace,monkeypatch):
    app,state=workspace
    def fail():raise RuntimeError('private-db-password')
    monkeypatch.setattr(state[6],'_transaction',fail)
    response=actor_client(app,'merchant').get('/api/workspace/reactive/'+state[7]['organization_id'])
    assert response.status_code==503 and 'private-db-password' not in response.text


def test_wallet_link_requires_current_platform_owner_and_owned_plan(workspace,monkeypatch):
    app,state=workspace
    with state[0].engine.begin() as conn:
        conn.execute(text("UPDATE platform_roles SET actor_id='merchant'"))
    calls=[]
    app.extensions['reactive_wallet_journal']=SimpleNamespace(get=lambda actor,identifier:calls.append((actor,identifier)) or {})
    app.config['REACTIVE_WALLET_PLAN_ID']='a'*32
    monkeypatch.setattr('web.reactive_workspace.url_for',lambda endpoint,identifier:'/workspace/reactive/wallet/'+identifier)
    page=actor_client(app,'merchant').get('/workspace/reactive')
    assert page.status_code==200 and 'Review wallet plan' in page.text
    assert calls==[('merchant','a'*32)]
    def denied(*_):raise PermissionError('not owned')
    app.extensions['reactive_wallet_journal'].get=denied
    page=actor_client(app,'merchant').get('/workspace/reactive')
    assert page.status_code==200 and 'Review wallet plan' not in page.text


def test_corrupt_observation_withholds_history_instead_of_exposing_it(workspace):
    app,state=workspace
    result=dispatch(state)
    with state[0].engine.begin() as conn:
        conn.execute(text('''INSERT INTO reactive_operating_observations
          (id,queue_id,actor_id,kind,detail_json,detail_digest,created_at)
          VALUES(:id,:queue,'merchant','INVALIDATED','{}',:digest,:now)'''),
          {'id':'b'*32,'queue':state[8]['id'],'digest':'c'*64,'now':state[4][0]})
    response=actor_client(app,'merchant').get('/api/workspace/reactive/'+state[7]['organization_id']+'/runs/'+result['id'])
    assert response.status_code==400 and result['result']['recommendation']['intent_summary'] not in response.text
