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
