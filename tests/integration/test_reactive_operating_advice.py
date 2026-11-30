"""Actual disposable PostgreSQL; synthetic chain and model, no paid requests."""
from dataclasses import asdict, replace
import json

import pytest
from sqlalchemy import select, text

from commerce.reactive_advice import ReactiveAdvice, runs, usage
from commerce.reactive_operations import ReactiveOperations, migrate_operations
from tests.integration.test_reactive_advice_postgres import workflow, run  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def operating(workflow):
    previous, rpcs, refs, calls, now, catalog = workflow
    migrate_operations(previous.engine)
    operations = ReactiveOperations(previous.directory, clock=previous.clock, require_restricted_role=False)
    deployment = operations.register_deployment('merchant', previous.grant.organization_id,
        {'loop': asdict(previous.policy), 'sku_bindings': dict(previous.grant.sku_bindings)})
    grant = operations.issue_grant('merchant', previous.grant.organization_id, deployment['id'],
        {'sku_versions': {'SKU-1': 1}, 'provider': 'featherless', 'model': 'reviewed-model',
         'expires_at': previous.grant.expires_at, 'max_daily_calls': 2})
    previous.config = replace(previous.config, AI_PROVIDER='featherless', AI_MODEL='reviewed-model')
    service = ReactiveAdvice(previous.directory, previous.policy, previous.grant,
        config=previous.config, provider=previous.provider, clock=previous.clock,
        operations=operations, operating_grant_id=grant['id'])
    verified = service._verify(rpcs, refs)
    origin = {'contract': previous.policy.origin.contract, 'tx_hash': verified.origin.tx_hash,
        'log_index': verified.origin.log_index, 'block_number': 100, 'block_hash': verified.origin_block_hash}
    operations.discover(grant['id'], previous.policy.origin.chain_id,
        expected_cursor=100, next_block=101, events=[origin])
    lease = operations.lease(grant['id'])
    return service, rpcs, refs, calls, now, catalog, operations, grant, lease


def dispatch(operating):
    service, rpcs, refs, *_, lease = operating
    return service.run(rpcs, refs, inference_authorized=True,
        discovery_lease={'id': lease['id'], 'lease_token': lease['lease_token']})


def test_operating_dispatch_links_single_claim_and_quota_atomically(operating):
    result = dispatch(operating)
    assert result['state'] == 'COMPLETED' and len(operating[3]) == 1
    assert dispatch(operating)['replayed']
    assert len(operating[3]) == 1
    with operating[0].engine.connect() as conn:
        row = conn.execute(text('SELECT * FROM reactive_operating_queue')).mappings().one()
        assert row['state'] == 'DISPATCHED' and row['advice_run_id'] == result['id']
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1


def test_operating_worker_cannot_skip_queue_lease(operating):
    service, rpcs, refs, calls, *_ = operating
    with pytest.raises(PermissionError):
        service.run(rpcs, refs, inference_authorized=True)
    assert not calls
    with service.engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None


def test_legacy_worker_cannot_bypass_new_operating_grant_epochs(operating):
    service, rpcs, refs, calls, *_ = operating
    legacy = ReactiveAdvice(service.directory, service.policy, service.grant,
        config=service.config, provider=service.provider, clock=service.clock)
    with pytest.raises(PermissionError, match='operating grant'):
        legacy.run(rpcs, refs, inference_authorized=True)
    assert not calls
    with service.engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
        assert conn.execute(select(usage)).first() is None


def test_operating_queue_link_failure_rolls_back_billing_claim(operating, monkeypatch):
    service, _, _, calls, *_, operations, _, _ = operating
    def fail(*args):
        raise PermissionError('Lease changed before claim commit')
    monkeypatch.setattr(operations, 'bind_dispatch', fail)
    with pytest.raises(PermissionError):
        dispatch(operating)
    assert not calls
    with service.engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
        assert conn.execute(select(usage)).first() is None


@pytest.mark.parametrize('change', ['revoke', 'epoch', 'catalog'])
def test_operating_authority_changes_during_model_withhold_publication(operating, change):
    service, _, _, calls, now, _, operations, grant, _ = operating
    original = service.provider
    def model(messages):
        answer = original(messages)
        if change == 'revoke':
            operations.revoke_grant('merchant', grant['id'])
        elif change == 'epoch':
            operations.issue_grant('merchant', grant['organization_id'], grant['deployment_id'],
                dict(json.loads(grant['grant_json']), expires_at=now[0] + 60))
        else:
            with service.engine.begin() as conn:
                conn.execute(text('UPDATE tenant_products SET version=version+1'))
        return answer
    service.provider = model
    with pytest.raises(PermissionError):
        dispatch(operating)
    assert len(calls) == 1
    with service.engine.connect() as conn:
        assert conn.execute(select(runs.c.state)).scalar_one() == 'REVIEW'
        assert conn.execute(select(runs.c.result_json)).scalar_one() is None
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1
        assert conn.execute(text('SELECT state FROM reactive_operating_queue')).scalar_one() == 'DISPATCHED'


@pytest.mark.parametrize('field,value', [('AI_MODEL', 'different-model'), ('AI_PROVIDER', 'openai')])
def test_operating_model_configuration_must_match_persisted_scope(operating, field, value):
    service = operating[0]
    service.config = replace(service.config, **{field: value})
    with pytest.raises(PermissionError):
        dispatch(operating)
    assert not operating[3]


def test_historical_read_reconstructs_retained_policy_after_rotation(operating):
    service, _, _, calls, _, _, operations, grant, _ = operating
    first = dispatch(operating)
    operations.revoke_grant('merchant', grant['id'])
    # Rebuild from retained records, without current inference authority.
    reader = ReactiveAdvice.from_operating_grant(operations, grant['id'], actor='merchant',
        organization_id=grant['organization_id'], config=service.config, clock=service.clock)
    assert reader.get(first['id'])['result'] == first['result']
    assert len(calls) == 1
    with pytest.raises(PermissionError):
        ReactiveAdvice.from_operating_grant(operations, grant['id'], actor='outsider',
            organization_id=grant['organization_id'], config=service.config)


def test_expired_lease_cannot_debit_attempt(operating):
    operating[4][0] += 61
    with pytest.raises(PermissionError):
        dispatch(operating)
    assert not operating[3]
    with operating[0].engine.connect() as conn:
        assert conn.execute(select(usage)).first() is None


def test_discovery_to_verified_dispatch_shares_read_budget_and_restart_claim(operating):
    """Actual PostgreSQL, synthetic three-chain logs/model; no live evidence."""
    from integrations.reactive.discovery import ReadBudget, discover_origins, correlate_candidate
    service, rpcs, _, calls, _, _, operations, grant, lease = operating
    origin = rpcs[0].responses
    origin['eth_blockNumber'] = '0x90'
    origin['eth_getTransactionReceipt']['blockNumber'] = '0x64'
    origin['eth_getTransactionReceipt']['logs'][0]['blockNumber'] = '0x64'
    origin['eth_getBlockByNumber']['number'] = '0x64'
    for rpc in rpcs:
        rpc.responses['eth_getLogs'] = rpc.responses['eth_getTransactionReceipt']['logs']
    budget = ReadBudget()
    readers = tuple(budget.wrap(rpc) for rpc in rpcs)
    queued = discover_origins(operations, grant['id'], service.policy, readers[0],
        start_block=100, sku_hashes=set(service.grant.sku_bindings))
    assert len(queued) == 1 and queued[0]['id'] == lease['id']
    refs = correlate_candidate(service.policy, json.loads(queued[0]['event_json']), readers,
                               {'reactive': (0, 99), 'destination': (0, 99)})
    result = service.run(readers, refs, inference_authorized=True,
        discovery_lease={'id': lease['id'], 'lease_token': lease['lease_token']})
    assert result['state'] == 'COMPLETED' and result['evidence_kind'] == 'synthetic-model'
    assert budget.calls == 43 and len(calls) == 1
    restarted = ReactiveAdvice.from_operating_grant(operations, grant['id'], actor='merchant',
        organization_id=grant['organization_id'], config=service.config, provider=service.provider,
        clock=service.clock)
    replay = restarted.run(readers, refs, inference_authorized=True,
        discovery_lease={'id': lease['id'], 'lease_token': lease['lease_token']})
    assert replay['replayed'] and replay['id'] == result['id'] and len(calls) == 1
    assert budget.calls == 61
