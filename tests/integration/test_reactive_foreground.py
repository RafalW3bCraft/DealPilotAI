"""Actual isolated PG orchestration, synthetic chain/model. Never signs or pays."""
from copy import deepcopy
import json

import pytest
from sqlalchemy import select, text

from commerce.reactive_foreground import ForegroundWorker
from commerce.reactive_foreground_store import ForegroundStore, migrate_foreground
from commerce.reactive_advice import runs, usage
from tests.integration.test_reactive_operating_advice import operating  # noqa: F401
from tests.integration.test_reactive_advice_postgres import workflow  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def foreground(operating):
    service, rpcs, refs, calls, now, catalog, operations, grant, lease = operating
    migrate_foreground(service.engine)
    store = ForegroundStore(operations)
    now[0] += 61  # expire the earlier fixture's unbilled discovery lease
    origin = rpcs[0].responses
    origin['eth_blockNumber'] = '0x90'
    origin['eth_getTransactionReceipt']['blockNumber'] = '0x64'
    origin['eth_getTransactionReceipt']['logs'][0]['blockNumber'] = '0x64'
    origin['eth_getBlockByNumber']['number'] = '0x64'
    for rpc in rpcs:
        rpc.responses['eth_getLogs'] = deepcopy(rpc.responses['eth_getTransactionReceipt']['logs'])
        original = rpc.call
        def call(method, params, reader=rpc, base=original):
            if method != 'eth_getLogs':
                return base(method, params)
            reader.calls.append((method, params))
            query = params[0]
            return deepcopy([log for log in reader.responses['eth_getLogs']
                if int(query['fromBlock'], 16) <= int(log['blockNumber'], 16) <= int(query['toBlock'], 16)
                and log['topics'][:len(query['topics'])] == query['topics']])
        rpc.call = call
    def sleep(seconds): now[0] += seconds
    def worker(**changes):
        return ForegroundWorker(service, store, start_blocks={'origin': 100, 'reactive': 0, 'destination': 0},
            readers=rpcs, monotonic=service.clock, sleep=sleep, **changes)
    return worker, operating, store


def test_foreground_runs_verified_synthetic_model_once_then_restarts_without_rebilling(foreground):
    factory, data, store = foreground
    first = factory().run(inference_authorized=True, max_ticks=1)
    assert first['results'][0]['state'] == 'COMPLETED'
    assert first['results'][0]['evidence_kind'] == 'synthetic-model'
    assert len(data[3]) == 1 and first['rpc_reads'] <= 500
    second = factory().run(inference_authorized=True, max_ticks=1)
    assert second['results'] == [] and len(data[3]) == 1
    with data[0].engine.connect() as conn:
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1
        assert conn.execute(select(runs.c.state)).scalar_one() == 'COMPLETED'


def test_partial_correlation_survives_restart_without_losing_reactive_ref(foreground):
    factory, data, store = foreground
    callback = deepcopy(data[1][2].responses['eth_getLogs'][0])
    data[1][2].responses['eth_getLogs'] = []
    first = factory().run(inference_authorized=True, max_ticks=1)
    assert first['results'] == [] and not data[3]
    middle_scans = sum(method == 'eth_getLogs' for method, _ in data[1][1].calls)
    data[4][0] += 61
    callback['blockNumber'] = '0x19'
    data[1][2].responses['eth_getLogs'] = [callback]
    data[1][2].responses['eth_getTransactionReceipt']['blockNumber'] = '0x19'
    data[1][2].responses['eth_getTransactionReceipt']['logs'][0]['blockNumber'] = '0x19'
    data[1][2].responses['eth_getBlockByNumber']['number'] = '0x19'
    data[1][2].responses['eth_blockNumber'] = '0x32'
    second = factory().run(inference_authorized=True, max_ticks=1)
    assert second['results'][0]['state'] == 'COMPLETED' and len(data[3]) == 1
    assert sum(method == 'eth_getLogs' for method, _ in data[1][1].calls) == middle_scans


def test_foreground_requires_explicit_inference_authorization_before_any_io(foreground):
    factory, data, _ = foreground
    before = sum(len(r.calls) for r in data[1])
    with pytest.raises(PermissionError): factory().run()
    assert sum(len(r.calls) for r in data[1]) == before and not data[3]


def test_foreground_does_not_start_model_without_read_and_time_reserves(foreground):
    factory, data, _ = foreground
    result = factory(seconds=90).run(inference_authorized=True, max_ticks=1)
    assert result['results'] == [] and result['reason'] == 'dispatch-reserve'
    assert not data[3]
    with data[0].engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
        assert conn.execute(select(usage)).first() is None


def test_origin_reorganization_is_retained_for_review_without_model(foreground):
    factory, data, _ = foreground
    data[1][0].responses['eth_getBlockByNumber']['hash'] = '0x' + 'ff' * 32
    report = factory().run(inference_authorized=True, max_ticks=1)
    assert report['reason'] == 'review-required' and not data[3]
    with data[0].engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
        assert conn.execute(text("SELECT count(*) FROM reactive_operating_observations WHERE kind='INVALIDATED'")).scalar_one() == 1


def test_ambiguous_provider_stops_further_scheduling_without_reset(foreground):
    factory, data, _ = foreground
    def failed(*_):
        data[3].append('attempted')
        raise RuntimeError('private upstream credentials')
    data[0].provider = failed
    result = factory().run(inference_authorized=True, max_ticks=4)
    assert result['reason'] == 'inference-review' and len(data[3]) == 1
    assert result['results'][0]['state'] == 'UNAVAILABLE'
    assert 'private' not in json.dumps(result)
    assert factory().run(inference_authorized=True, max_ticks=1)['results'] == []
    assert len(data[3]) == 1


def test_low_read_budget_stops_before_rpc(foreground):
    factory, data, _ = foreground
    before = sum(len(r.calls) for r in data[1])
    result = factory(read_limit=7).run(inference_authorized=True, max_ticks=2)
    assert result['reason'] == 'read-budget' and result['rpc_reads'] == 0
    assert sum(len(r.calls) for r in data[1]) == before


@pytest.mark.parametrize('changes', [
    {'seconds': 901}, {'seconds': True}, {'read_limit': 501}, {'read_limit': True},
    {'readers': []},
])
def test_constructor_rejects_expanding_or_ambiguous_configuration(foreground, changes):
    _, data, store = foreground
    kwargs = dict(start_blocks={'origin': 100, 'reactive': 0, 'destination': 0}, readers=data[1])
    kwargs.update(changes)
    with pytest.raises(ValueError): ForegroundWorker(data[0], store, **kwargs)


@pytest.mark.parametrize('starts', [{}, {'origin': 100, 'reactive': False, 'destination': 0},
    {'origin': -1, 'reactive': 0, 'destination': 0}])
def test_starting_blocks_require_exact_reviewed_scope(foreground, starts):
    _, data, store = foreground
    with pytest.raises(ValueError): ForegroundWorker(data[0], store, start_blocks=starts)


@pytest.mark.parametrize('ticks', [0, 91, True])
def test_run_cannot_expand_schedule(foreground, ticks):
    factory, data, _ = foreground
    with pytest.raises(ValueError): factory().run(inference_authorized=True, max_ticks=ticks)
    assert not data[3]


def test_restart_cannot_silently_change_search_start_scope(foreground):
    factory, data, store = foreground
    data[1][2].responses['eth_getLogs'] = []
    assert factory().run(inference_authorized=True, max_ticks=1)['results'] == []
    data[4][0] += 61
    changed = ForegroundWorker(data[0], store, start_blocks={'origin':100,'reactive':1,'destination':0},
        readers=data[1], monotonic=data[0].clock, sleep=lambda _:None)
    report = changed.run(inference_authorized=True, max_ticks=1)
    assert report['reason'] == 'review-required' and not data[3]


def test_pending_work_polls_at_ten_seconds_without_claiming_model(foreground):
    factory, data, _ = foreground
    data[1][2].responses['eth_getLogs'] = []
    started = data[4][0]
    report = factory().run(inference_authorized=True, max_ticks=3)
    assert report['ticks'] == 3 and data[4][0] - started == 20
    assert report['results'] == [] and not data[3]


def test_wrong_runtime_after_discovery_is_review_not_model_authority(foreground):
    factory, data, _ = foreground
    data[1][1].responses['eth_getCode'] = '0x6001'
    report = factory().run(inference_authorized=True, max_ticks=1)
    assert report['reason'] == 'review-required' and not data[3]
    with data[0].engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None


def test_low_remaining_reads_retains_ready_refs_without_billing(foreground):
    factory, data, _ = foreground
    result = factory(read_limit=50).run(inference_authorized=True, max_ticks=1)
    assert result['reason'] == 'dispatch-reserve' and not result['results'] and not data[3]


def test_near_expiry_grant_does_not_start_potentially_unpublishable_inference(foreground):
    factory, data, _ = foreground
    data[4][0] = data[0].grant.expires_at - 90
    result = factory().run(inference_authorized=True, max_ticks=1)
    assert result['reason'] == 'dispatch-reserve' and not data[3]


def test_revoked_grant_after_model_stops_scheduler_and_retains_review(foreground):
    factory, data, _ = foreground
    original = data[0].provider
    def revoke(messages):
        answer = original(messages)
        data[6].revoke_grant('merchant', data[7]['id'])
        return answer
    data[0].provider = revoke
    report = factory().run(inference_authorized=True, max_ticks=3)
    assert report['reason'] == 'authority-unavailable' and len(data[3]) == 1
    with data[0].engine.connect() as conn:
        assert conn.execute(select(runs.c.state)).scalar_one() == 'REVIEW'
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1


@pytest.mark.parametrize('trigger', ['origin-check', 'reactive-search'])
def test_budget_expiry_is_not_mislabeled_as_chain_invalidation(foreground, trigger):
    _, data, store = foreground
    monotonic = [0.0]
    index, method = (0, 'eth_getBlockByNumber') if trigger == 'origin-check' else (1, 'eth_getLogs')
    reader, original = data[1][index], data[1][index].call
    def delayed(name, params):
        result = original(name, params)
        if name == method: monotonic[0] = 900.0
        return result
    reader.call = delayed
    worker = ForegroundWorker(data[0], store, start_blocks={'origin':100,'reactive':0,'destination':0},
        readers=data[1], monotonic=lambda:monotonic[0], sleep=lambda _:None)
    report = worker.run(inference_authorized=True, max_ticks=1)
    assert report['reason'] == 'read-budget' and not data[3]
    with data[0].engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
        assert conn.execute(text("SELECT count(*) FROM reactive_operating_observations WHERE kind='INVALIDATED'")).scalar_one() == 0


def test_foreground_stops_scheduling_at_monotonic_deadline(foreground):
    _, data, store = foreground
    data[1][2].responses['eth_getLogs'] = []
    monotonic = [0.0]
    worker = ForegroundWorker(data[0], store, start_blocks={'origin':100,'reactive':0,'destination':0},
        readers=data[1], monotonic=lambda:monotonic[0], sleep=lambda _:monotonic.__setitem__(0, 900.0))
    report = worker.run(inference_authorized=True, max_ticks=2)
    assert report['reason'] == 'deadline' and report['ticks'] == 1 and not data[3]


def test_callback_arriving_on_second_poll_is_processed_before_lease_expiry(foreground):
    _, data, store = foreground
    reader = data[1][2]
    original_log = deepcopy(reader.responses['eth_getLogs'][0])
    reader.responses['eth_getLogs'] = []
    started = data[4][0]
    def sleep(seconds):
        data[4][0] += seconds
        row = deepcopy(original_log)
        row['blockNumber'] = '0x19'
        reader.responses['eth_getLogs'] = [row]
        reader.responses['eth_getTransactionReceipt']['blockNumber'] = '0x19'
        reader.responses['eth_getTransactionReceipt']['logs'][0]['blockNumber'] = '0x19'
        reader.responses['eth_getBlockByNumber']['number'] = '0x19'
        reader.responses['eth_blockNumber'] = '0x32'
    worker = ForegroundWorker(data[0], store, start_blocks={'origin':100,'reactive':0,'destination':0},
        readers=data[1], monotonic=data[0].clock, sleep=sleep)
    result = worker.run(inference_authorized=True, max_ticks=2)
    assert data[4][0] - started == 10
    assert result['results'][0]['state'] == 'COMPLETED' and len(data[3]) == 1


def test_origin_rpc_outage_is_unavailable_not_reorganization(foreground):
    factory, data, _ = foreground
    original = data[1][0].call
    def failed(method, params):
        if method == 'eth_getBlockByNumber':
            from integrations.reactive.verified_loop import LoopUnverified
            raise LoopUnverified('RPC unavailable')
        return original(method, params)
    data[1][0].call = failed
    result = factory().run(inference_authorized=True, max_ticks=3)
    assert result['reason'] == 'rpc-unavailable' and not data[3]
    with data[0].engine.connect() as conn:
        assert conn.execute(text("SELECT kind FROM reactive_operating_observations")).scalars().all() == ['UNAVAILABLE']
        assert conn.execute(select(runs)).first() is None


def test_pre_inference_receipt_budget_expiry_keeps_unbilled_ready_progress(foreground):
    _, data, store = foreground
    monotonic = [0.0]
    original = data[1][0].call
    def expired(method, params):
        result = original(method, params)
        if method == 'eth_getTransactionReceipt': monotonic[0] = 900.0
        return result
    data[1][0].call = expired
    worker = ForegroundWorker(data[0], store, start_blocks={'origin':100,'reactive':0,'destination':0},
        readers=data[1], monotonic=lambda:monotonic[0], sleep=lambda _:None)
    result = worker.run(inference_authorized=True, max_ticks=1)
    assert result['reason'] == 'read-budget' and not data[3]
    with data[0].engine.connect() as conn:
        assert conn.execute(select(runs)).first() is None
        progress = conn.execute(text('SELECT progress_json FROM reactive_foreground_progress ORDER BY revision DESC LIMIT 1')).scalar_one()
        assert json.loads(progress)['status'] == 'ready'
