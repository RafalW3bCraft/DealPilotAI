"""Callback receipt tests use RPC doubles, not an actual Reactive transaction."""
from copy import deepcopy

import pytest

from integrations.reactive.callback_evidence import CallbackEvidenceError, verify_callback

TX = '0x' + 'aa' * 32
BLOCK = '0x' + 'bb' * 32
EVENT = '0x' + 'cc' * 32
SKU = '0x' + 'dd' * 32
CONTRACT = '0x' + '11' * 20
REACTIVE = '0x' + '22' * 20
TOPIC = '0xbf700e8aecbb18ffe62b520c3fb5a3f03e0b2e55131f8b0606c93974a0d957e7'


def fixtures():
    log = {'address': CONTRACT, 'topics': [TOPIC, EVENT, '0x' + '00' * 12 + REACTIVE[2:], SKU],
           'data': '0x' + f'{100:064x}{150:064x}', 'blockHash': BLOCK, 'blockNumber': '0x7',
           'transactionHash': TX, 'transactionIndex': '0x0', 'logIndex': '0x0', 'removed': False}
    receipt = {'transactionHash': TX, 'blockHash': BLOCK, 'blockNumber': '0x7',
               'transactionIndex': '0x0', 'status': '0x1', 'logs': [log]}
    return {'eth_chainId': '0x14a34', 'eth_getTransactionReceipt': receipt,
            'eth_getBlockByNumber': {'hash': BLOCK, 'number': '0x7', 'transactions': [TX]},
            'eth_blockNumber': '0x12'}


class RPC:
    def __init__(self, data=None):
        self.data = fixtures() if data is None else data

    def call(self, method, params):
        return deepcopy(self.data[method])


def run(rpc):
    return verify_callback(rpc, tx_hash=TX, log_index=0, chain_id=84532,
                           contract=CONTRACT, reactive_sender=REACTIVE, confirmations=12)


def test_verified_callback_is_not_a_claim_of_full_reactive_loop():
    event = run(RPC())
    assert (event.event_id, event.sku_hash, event.reference_cents, event.observed_cents) == (EVENT, SKU, 100, 150)
    assert event.confirmations == 12


@pytest.mark.parametrize('change', ['chain', 'reverted', 'reorg', 'sender', 'contract', 'removed',
                                    'confirmations', 'data', 'tx_index', 'duplicate'])
def test_malformed_or_untrusted_chain_evidence_fails_closed(change):
    data = fixtures()
    receipt = data['eth_getTransactionReceipt']
    if change == 'chain': data['eth_chainId'] = '0x1'
    if change == 'reverted': receipt['status'] = '0x0'
    if change == 'reorg': data['eth_getBlockByNumber']['hash'] = '0x' + '99' * 32
    if change == 'sender': receipt['logs'][0]['topics'][2] = '0x' + '00' * 32
    if change == 'contract': receipt['logs'][0]['address'] = '0x' + '33' * 20
    if change == 'removed': receipt['logs'][0]['removed'] = True
    if change == 'confirmations': data['eth_blockNumber'] = '0x10'
    if change == 'data': receipt['logs'][0]['data'] = '0x01'
    if change == 'tx_index': receipt['logs'][0]['transactionIndex'] = '0x1'
    if change == 'duplicate': receipt['logs'].append(deepcopy(receipt['logs'][0]))
    with pytest.raises(CallbackEvidenceError):
        run(RPC(data))


def test_reorganization_during_rpc_reads_fails_closed():
    class ChangingBlock(RPC):
        def __init__(self):
            super().__init__()
            self.block_reads = 0

        def call(self, method, params):
            result = super().call(method, params)
            if method == 'eth_getBlockByNumber':
                self.block_reads += 1
                if self.block_reads == 2:
                    result['hash'] = '0x' + '99' * 32
            return result

    with pytest.raises(CallbackEvidenceError, match='changed during verification'):
        run(ChangingBlock())


def test_zero_contract_or_sender_rejected_before_rpc():
    zero = '0x' + '00' * 20
    for contract, sender in ((zero, REACTIVE), (CONTRACT, zero)):
        with pytest.raises(CallbackEvidenceError, match='nonzero'):
            verify_callback(RPC({}), tx_hash=TX, log_index=0, chain_id=84532,
                            contract=contract, reactive_sender=sender)
