"""Synthetic discovery only: no network, wallet, inference or payment calls."""
from types import SimpleNamespace
import json

import pytest

from integrations.reactive.discovery import ReadBudget, DiscoveryRPC, correlate_candidate
from integrations.reactive.verified_loop import LoopUnverified
from tests.commerce.test_reactive_verified_loop import inputs, ORIGIN_TX, BLOCK
from tests.security.test_reactive_runtime import Reply


def candidate():
    return dict(contract=inputs()[0].origin.contract, tx_hash=ORIGIN_TX,
                log_index=0, block_number=7, block_hash=BLOCK)


def discovery_readers():
    policy, readers, refs = inputs()
    for reader in readers:
        reader.responses['eth_getLogs'] = reader.responses['eth_getTransactionReceipt']['logs']
    return policy, readers, refs


def test_budget_is_shared_by_discovery_verification_and_failed_reads():
    now = [0.0]
    budget = ReadBudget(limit=3, seconds=900, clock=lambda: now[0])
    _, readers, _ = discovery_readers()
    wrapped = [budget.wrap(reader) for reader in readers]
    assert wrapped[0].call('eth_blockNumber', []) == '0x20'
    wrapped[1].call('eth_getLogs', [{}])
    def fail(*_):
        raise RuntimeError('upstream failure')
    readers[2].call = fail
    with pytest.raises(RuntimeError):
        wrapped[2].call('eth_chainId', [])
    assert budget.calls == 3
    with pytest.raises(LoopUnverified):
        wrapped[0].call('eth_blockNumber', [])
    assert len(readers[0].calls) == 1


@pytest.mark.parametrize('method', ['eth_sendRawTransaction', 'eth_sign', 'personal_sign', 'debug_traceTransaction'])
def test_budget_never_permits_writes(method):
    _, readers, _ = discovery_readers()
    budget = ReadBudget()
    with pytest.raises(LoopUnverified):
        budget.wrap(readers[0]).call(method, [])
    assert budget.calls == 0 and readers[0].calls == []


@pytest.mark.parametrize('limit,seconds', [(501, 900), (True, 900), (500, 901), (0, 900), (500, float('nan'))])
def test_budget_cannot_expand_operator_limits(limit, seconds):
    with pytest.raises(ValueError):
        ReadBudget(limit=limit, seconds=seconds)


def test_deadline_checked_before_and_after_rpc():
    now = [0.0]
    budget = ReadBudget(seconds=10, clock=lambda: now[0])
    reader = SimpleNamespace(call=lambda *_: now.__setitem__(0, 10.0))
    with pytest.raises(LoopUnverified):
        budget.wrap(reader).call('eth_chainId', [])
    assert budget.calls == 1
    with pytest.raises(LoopUnverified):
        budget.wrap(reader).call('eth_chainId', [])
    assert budget.calls == 1


def test_discovery_transport_accepts_only_fixed_contract_topic_and_bounded_range():
    policy, readers, _ = discovery_readers()
    transport = DiscoveryRPC(policy.reactive, 'reactive')
    requests = []
    log = readers[1].responses['eth_getLogs'][0]
    def opened(request, timeout):
        requests.append((request, timeout))
        return Reply(json.dumps(dict(jsonrpc='2.0', id=1, result=[log])).encode())
    transport.opener = SimpleNamespace(open=opened)
    params = [dict(address=policy.reactive.contract, fromBlock='0x0', toBlock='0x63',
                   topics=log['topics'])]
    assert transport.call('eth_getLogs', params) == [log]
    assert requests[0][0].full_url == 'https://lasna-rpc.rnk.dev/' and requests[0][1] == 5
    for field, value in [('toBlock', '0x64'), ('fromBlock', 'latest'), ('address', policy.origin.contract),
                         ('topics', ['0x' + '00' * 32]), ('blockHash', BLOCK)]:
        bad = dict(params[0], **{field: value})
        with pytest.raises(LoopUnverified):
            transport.call('eth_getLogs', [bad])
    assert len(requests) == 1


@pytest.mark.parametrize('raw', [b'{}', b' ' * 1_048_577, b'\xff',
    b'{"jsonrpc":"2.0","id":1,"result":[],"result":[]}',
    b'{"jsonrpc":"2.0","id":true,"result":[]}',
    b'{"jsonrpc":"2.0","id":1,"result":[NaN]}'])
def test_log_transport_rejects_malformed_or_oversized_response_without_leaking(raw):
    policy, readers, _ = discovery_readers()
    transport = DiscoveryRPC(policy.reactive, 'reactive')
    transport.opener = SimpleNamespace(open=lambda *_args, **_kwargs: Reply(raw))
    with pytest.raises(LoopUnverified):
        transport.call('eth_getLogs', [dict(address=policy.reactive.contract,
            fromBlock='0x0', toBlock='0x63', topics=readers[1].responses['eth_getLogs'][0]['topics'])])


def test_correlates_one_candidate_using_indexed_topics_without_claiming_verification():
    policy, readers, refs = discovery_readers()
    budget = ReadBudget()
    wrapped = tuple(budget.wrap(reader) for reader in readers)
    windows = {'reactive': (0, 99), 'destination': (0, 99)}
    assert correlate_candidate(policy, candidate(), wrapped, windows) == refs
    assert budget.calls == 4  # chain identity + filtered logs for both remaining legs
    assert readers[1].calls[1][1][0]['topics'][2] == ORIGIN_TX
    assert not any(method == 'eth_getTransactionReceipt' for reader in readers for method, _ in reader.calls)


def test_missing_callback_remains_pending_and_duplicate_matches_require_review():
    policy, readers, _ = discovery_readers()
    readers[2].responses['eth_getLogs'] = []
    windows = {'reactive': (0, 99), 'destination': (0, 99)}
    assert correlate_candidate(policy, candidate(), readers, windows) is None
    readers[1].responses['eth_getLogs'] *= 2
    with pytest.raises(LoopUnverified):
        correlate_candidate(policy, candidate(), readers, windows)


@pytest.mark.parametrize('change', ['chain', 'address', 'removed', 'block', 'topics', 'range'])
def test_untrusted_discovery_cannot_substitute_correlation_candidates(change):
    policy, readers, _ = discovery_readers()
    log = readers[1].responses['eth_getLogs'][0]
    if change == 'chain': readers[1].responses['eth_chainId'] = '0x1'
    if change == 'address': log['address'] = policy.origin.contract
    if change == 'removed': log['removed'] = True
    if change == 'block': log['blockHash'] = 'bad'
    if change == 'topics': log['topics'][1] = '0x' + 'ff' * 32
    if change == 'range': log['blockNumber'] = '0x64'
    with pytest.raises(LoopUnverified):
        correlate_candidate(policy, candidate(), readers, {'reactive': (0, 99), 'destination': (0, 99)})


def test_origin_scan_advances_atomically_only_after_bounded_confirmed_logs():
    from integrations.reactive.discovery import discover_origins
    policy, readers, _ = discovery_readers()
    reader = readers[0]
    calls = []
    operations = SimpleNamespace(cursor=lambda *_: None,
        discover=lambda *args, **kwargs: calls.append((args, kwargs)) or ['queued'])
    sku = reader.responses['eth_getLogs'][0]['topics'][1]
    assert discover_origins(operations, 'a' * 32, policy, reader,
                            start_block=0, sku_hashes={sku}) == ['queued']
    params = calls[0][1]
    assert params['expected_cursor'] == 0 and params['next_block'] == 22
    assert params['events'][0]['tx_hash'] == ORIGIN_TX
    assert params['events'][0]['block_number'] == 7


def test_origin_scan_never_advances_cursor_after_failed_or_unconfirmed_rpc():
    from integrations.reactive.discovery import discover_origins
    policy, readers, _ = discovery_readers()
    calls = []
    operations = SimpleNamespace(cursor=lambda *_: 10,
        discover=lambda *args, **kwargs: calls.append(True))
    readers[0].responses['eth_blockNumber'] = '0x7'
    assert discover_origins(operations, 'a' * 32, policy, readers[0],
                            start_block=0, sku_hashes={'0x' + '55' * 32}) == []
    assert calls == []
    readers[0].responses['eth_blockNumber'] = '0x20'
    readers[0].responses['eth_getLogs'][0]['removed'] = True
    with pytest.raises(LoopUnverified):
        discover_origins(operations, 'a' * 32, policy, readers[0],
                         start_block=0, sku_hashes={'0x' + '55' * 32})
    assert calls == []
