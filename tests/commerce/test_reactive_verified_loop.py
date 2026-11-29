"""Synthetic three-chain RPC evidence. No deployment or network transaction."""
from copy import deepcopy
from dataclasses import replace

import pytest

pytest.importorskip('eth_hash.auto', reason='Install requirements-reactive.txt')
from eth_hash.auto import keccak

from integrations.reactive.verified_loop import (
    Deployment, LogRef, LoopPolicy, LoopUnverified, verify_loop,
)

ORIGIN_TX, REACTIVE_TX, CALLBACK_TX = ['0x' + value * 32 for value in ('11', '22', '33')]
BLOCK = '0x' + '44' * 32
SKU = '0x' + '55' * 32
CODE = '0x60006000'
CODE_HASH = '0x' + keccak(bytes.fromhex(CODE[2:])).hex()
EVENT = '0x' + keccak(b''.join(number.to_bytes(32, 'big') for number in
    (84532, int(BLOCK, 16), int(ORIGIN_TX, 16), 0))).hex()


def topic(signature):
    return '0x' + keccak(signature.encode()).hex()


def policy():
    return LoopPolicy(
        Deployment(84532, '0x' + '66' * 20, CODE_HASH, 12),
        Deployment(5318007, '0x' + '77' * 20, CODE_HASH, 1),
        Deployment(1301, '0x' + '88' * 20, CODE_HASH, 12))


class RPC:
    def __init__(self, chain, address, tx, topics, data):
        log = dict(address=address, topics=topics, data=data, removed=False,
            transactionHash=tx, transactionIndex='0x0', blockHash=BLOCK,
            blockNumber='0x7', logIndex='0x0')
        self.responses = {
            'eth_chainId': hex(chain),
            'eth_getTransactionReceipt': dict(transactionHash=tx, transactionIndex='0x0',
                blockHash=BLOCK, blockNumber='0x7', status='0x1', logs=[log]),
            'eth_getBlockByNumber': dict(hash=BLOCK, number='0x7', transactions=[tx]),
            'eth_blockNumber': '0x20', 'eth_getCode': CODE,
        }
        self.calls = []

    def call(self, method, params):
        self.calls.append((method, params))
        return deepcopy(self.responses[method])


def inputs():
    p = policy()
    data = '0x' + f'{100:064x}{150:064x}'
    origin = RPC(84532, p.origin.contract, ORIGIN_TX,
        [topic('PriceGuardTripped(bytes32,uint256,uint256)'), SKU], data)
    reactive = RPC(5318007, p.reactive.contract, REACTIVE_TX,
        [topic('CallbackRequested(bytes32,uint256,uint256)'), EVENT, ORIGIN_TX], '0x' + '00' * 32)
    callback = RPC(1301, p.destination.contract, CALLBACK_TX,
        [topic('Handled(bytes32,address,bytes32,uint256,uint256)'), EVENT,
         '0x' + '00' * 12 + p.reactive.contract[2:], SKU], data)
    return p, (origin, reactive, callback), tuple(LogRef(tx, 0) for tx in
        (ORIGIN_TX, REACTIVE_TX, CALLBACK_TX))


def test_correlates_three_canonical_runtime_pinned_legs():
    p, rpcs, refs = inputs()
    result = verify_loop(p, rpcs, refs)
    assert result.callback.event_id == EVENT
    assert result.callback.sku_hash == SKU
    assert result.origin == refs[0] and result.reactive == refs[1]
    assert result.policy_digest == p.digest
    assert result.callback.observed_cents == 150
    assert all(len(rpc.calls) <= 8 for rpc in rpcs)
    assert all(sum(method == 'eth_getBlockByNumber' for method, _ in rpc.calls) >= 2 for rpc in rpcs)


@pytest.mark.parametrize('leg', range(3))
@pytest.mark.parametrize('failure', ['chain', 'revert', 'code', 'recipient', 'removed', 'duplicate',
    'block', 'confirmations', 'receipt_tx', 'transaction_index', 'malformed_quantity'])
def test_invalid_leg_is_not_a_verified_loop(leg, failure):
    p, rpcs, refs = inputs()
    responses = rpcs[leg].responses
    receipt = responses['eth_getTransactionReceipt']
    log = receipt['logs'][0]
    if failure == 'chain': responses['eth_chainId'] = '0x1'
    if failure == 'revert': receipt['status'] = '0x0'
    if failure == 'code': responses['eth_getCode'] = '0x6001'
    if failure == 'recipient': log['address'] = '0x' + '99' * 20
    if failure == 'removed': log['removed'] = True
    if failure == 'duplicate': receipt['logs'].append(deepcopy(log))
    if failure == 'block': responses['eth_getBlockByNumber']['hash'] = '0x' + '99' * 32
    if failure == 'confirmations': responses['eth_blockNumber'] = '0x5'
    if failure == 'receipt_tx': receipt['transactionHash'] = '0x' + '99' * 32
    if failure == 'transaction_index': log['transactionIndex'] = '0x1'
    if failure == 'malformed_quantity': log['logIndex'] = '0x00'
    with pytest.raises(LoopUnverified):
        verify_loop(p, rpcs, refs)


@pytest.mark.parametrize('change', ['event', 'origin_tx', 'origin_index', 'sku', 'price', 'sender', 'topic', 'data'])
def test_cross_chain_substitution_is_rejected(change):
    p, rpcs, refs = inputs()
    middle = rpcs[1].responses['eth_getTransactionReceipt']['logs'][0]
    last = rpcs[2].responses['eth_getTransactionReceipt']['logs'][0]
    if change == 'event': middle['topics'][1] = '0x' + '99' * 32
    if change == 'origin_tx': middle['topics'][2] = '0x' + '99' * 32
    if change == 'origin_index': middle['data'] = '0x' + f'{1:064x}'
    if change == 'sku': last['topics'][3] = '0x' + '99' * 32
    if change == 'price': last['data'] = '0x' + f'{100:064x}{151:064x}'
    if change == 'sender': last['topics'][2] = '0x' + '00' * 32
    if change == 'topic': middle['topics'][0] = '0x' + '00' * 32
    if change == 'data': middle['data'] += '00'
    with pytest.raises(LoopUnverified):
        verify_loop(p, rpcs, refs)


def test_late_origin_reorg_during_other_leg_checks_is_rejected():
    p, rpcs, refs = inputs()
    original_call = rpcs[2].call
    def changing(method, params):
        rpcs[0].responses['eth_getBlockByNumber']['hash'] = '0x' + '99' * 32
        return original_call(method, params)
    rpcs[2].call = changing
    with pytest.raises(LoopUnverified):
        verify_loop(p, rpcs, refs)


def test_no_transaction_methods_and_failures_do_not_expose_rpc_secrets():
    p, rpcs, refs = inputs()
    def fail(*args):
        raise RuntimeError('sensitive upstream diagnostic')
    rpcs[1].call = fail
    with pytest.raises(LoopUnverified, match='unavailable') as error:
        verify_loop(p, rpcs, refs)
    assert 'sensitive' not in str(error.value)


@pytest.mark.parametrize('changes', [dict(chain_id=1), dict(confirmations=0),
    dict(confirmations=True), dict(contract='0x' + '00' * 20), dict(runtime_hash='bad')])
def test_invalid_deployments_fail_before_network(changes):
    with pytest.raises(ValueError):
        replace(policy().origin, **changes)


def test_policy_requires_lasna_and_l2_confirmation_floor():
    p = policy()
    with pytest.raises(ValueError):
        replace(p, reactive=p.origin)
    with pytest.raises(ValueError):
        replace(p, origin=replace(p.origin, confirmations=1))
    with pytest.raises(ValueError):
        LogRef(ORIGIN_TX, True)
