"""Exact-intent/debt RPC allowlist with synthetic HTTP; no public requests."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from integrations.reactive.plan_preflight import PlanReadRPC
from integrations.reactive.wallet_journal import wallet_transaction, _word, SYSTEM
from integrations.reactive.verified_loop import LoopUnverified, _keccak
from tests.commerce.test_reactive_wallet import plan
from tests.security.test_reactive_runtime import Reply


def reader(chain=84532, step=0):
    p = plan(); rpc = PlanReadRPC(chain, p, step); calls = []
    def opened(request,timeout):
        calls.append((request, timeout))
        return Reply(b'{"jsonrpc":"2.0","id":1,"result":"0x7530"}')
    rpc.opener = SimpleNamespace(open=opened)
    return p, rpc, calls


def test_only_exact_next_intent_estimate_is_permitted():
    p, rpc, calls = reader()
    tx = wallet_transaction(p['intents'][0])
    assert rpc.call('eth_estimateGas', [tx]) == '0x7530'
    assert calls[0][0].full_url == 'https://sepolia.base.org' and calls[0][1] == 5
    for field in tx:
        changed = deepcopy(tx)
        changed[field] = ('0x'+'22'*20 if field == 'from' else '0x6001' if field == 'data'
            else hex(int(tx[field], 16) + 1))
        with pytest.raises(LoopUnverified):rpc.call('eth_estimateGas', [changed])
    with pytest.raises(LoopUnverified):rpc.call('eth_estimateGas', [tx, 'latest', {'stateDiff':{}}])
    with pytest.raises(LoopUnverified):rpc.call('eth_sendTransaction', [tx])
    assert len(calls) == 1


@pytest.mark.parametrize('chain,step', [(1301,0), (5318007,0), (84532,6)])
def test_wrong_chain_or_finished_plan_cannot_estimate(chain, step):
    p, rpc, calls = reader(chain, step)
    with pytest.raises(LoopUnverified):rpc.call('eth_estimateGas', [wallet_transaction(p['intents'][0])])
    assert not calls


def test_only_plan_bound_official_debt_query_can_extend_eth_call():
    p, rpc, calls = reader(5318007)
    query = {'to':SYSTEM, 'data':_keccak(b'debt(address)')[:10] + _word(p['addresses']['reactive'])}
    assert rpc.call('eth_call', [query, '0x80']) == '0x7530'
    for changed in [{'to':p['actor'], 'data':query['data']},
        {'to':SYSTEM, 'data':_keccak(b'debt(address)')[:10] + _word(p['actor'])},
        {**query, 'value':'0x1'}]:
        with pytest.raises(LoopUnverified):rpc.call('eth_call', [changed, '0x80'])
    with pytest.raises(LoopUnverified):rpc.call('eth_call', [query, 'latest'])
    assert len(calls) == 1


@pytest.mark.parametrize('signature', ['_gasPriceCoeffPer1000()', '_extraGas()', '_maxChargeGas()', 'reserves(address)'])
def test_fixed_service_pricing_and_reserves_getters_remain_read_only(signature):
    p, rpc, calls = reader(5318007)
    data = _keccak(signature.encode())[:10]
    if signature == 'reserves(address)':data += _word(p['addresses']['reactive'])
    query = {'to':SYSTEM, 'data':data}
    assert rpc.call('eth_call', [query, '0x80']) == '0x7530'
    for changed in [{**query, 'to':p['actor']}, {**query, 'data':data+'00'}, {**query, 'from':p['actor']}]:
        with pytest.raises(LoopUnverified):rpc.call('eth_call', [changed, '0x80'])
    assert len(calls) == 1


@pytest.mark.parametrize('index', [True, -1, 7, '0'])
def test_invalid_next_step_rejected(index):
    with pytest.raises(ValueError):PlanReadRPC(84532, plan(), index)
