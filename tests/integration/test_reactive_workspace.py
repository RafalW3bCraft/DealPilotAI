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
