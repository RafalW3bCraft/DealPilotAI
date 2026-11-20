import copy

import pytest

from integrations.telegraph.chain_evidence import EvmTransferEvidence
from integrations.telegraph.errors import PaymentRejected

NETWORK = 'eip155:11155111'
ASSET = '0xcc194e1a843b658526d0d5c431f670028582ae17'
PAYER = '0x' + '11' * 20
RECIPIENT = '0x' + '22' * 20
TX = '0x' + '33' * 32
BLOCK = '0x' + '44' * 32
RECEIPT = '0x' + '55' * 32
TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'


def fixture():
    settlement = {'transaction': TX, 'success': True, 'network': NETWORK, 'payer': PAYER}
    consumption = {'receipt_hash': RECEIPT, 'tx_hash': TX, 'payer': PAYER, 'rail': 'x402',
                   'settlement': 'onchain', 'chain': NETWORK, 'amount_uusdc': '10000'}
    log = {'address': ASSET, 'topics': [TRANSFER, '0x' + '0' * 24 + PAYER[2:],
                                      '0x' + '0' * 24 + RECIPIENT[2:]],
           'data': '0x' + format(10000, '064x'), 'removed': False,
           'transactionHash': TX, 'blockHash': BLOCK, 'blockNumber': '0x64', 'logIndex': '0x2'}
    receipt = {'transactionHash': TX, 'blockNumber': '0x64', 'blockHash': BLOCK,
               'status': '0x1', 'logs': [log]}
    results = {'eth_chainId': '0xaa36a7', 'eth_getTransactionReceipt': receipt,
               'eth_blockNumber': '0x6f', 'eth_getBlockByNumber': {'hash': BLOCK, 'number': '0x64'}}
    return settlement, consumption, results


def inspect(s, c, results):
    return EvmTransferEvidence(lambda method, params: results[method]).inspect(
        settlement=s, consumption=c, network=NETWORK, asset=ASSET, payer=PAYER,
        recipient=RECIPIENT, amount=10000)


def test_verifies_transfer_but_does_not_assert_consumption():
    s, c, results = fixture()
    result = inspect(s, c, results)
    assert result['chain_transfer_verified'] is True
    assert result['consumption_verified'] is False
    assert result['receipt_identity'] == RECEIPT
    assert result['log_index'] == 2
    assert result['confirmations'] == 12
    assert 'verified' not in result


@pytest.mark.parametrize('method,value', [('eth_chainId', '0x1'), ('eth_blockNumber', '0x6e'),
    ('eth_getBlockByNumber', {'hash': TX, 'number': '0x64'}), ('eth_getTransactionReceipt', None)])
def test_wrong_chain_unconfirmed_reorg_or_missing_receipt_fails(method, value):
    s, c, results = fixture(); results[method] = value
    with pytest.raises(PaymentRejected):
        inspect(s, c, results)


@pytest.mark.parametrize('field,value', [('status', '0x0'), ('transactionHash', BLOCK)])
def test_wrong_transaction_or_failed_receipt_fails(field, value):
    s, c, results = fixture(); results['eth_getTransactionReceipt'][field] = value
    with pytest.raises(PaymentRejected):
        inspect(s, c, results)


@pytest.mark.parametrize('field,value', [('address', PAYER), ('data', '0x' + format(9999, '064x')),
    ('removed', True), ('blockHash', TX), ('transactionHash', BLOCK)])
def test_wrong_token_amount_or_noncanonical_log_fails(field, value):
    s, c, results = fixture(); results['eth_getTransactionReceipt']['logs'][0][field] = value
    with pytest.raises(PaymentRejected):
        inspect(s, c, results)


@pytest.mark.parametrize('index', [1, 2])
def test_wrong_payer_or_recipient_fails(index):
    s, c, results = fixture(); results['eth_getTransactionReceipt']['logs'][0]['topics'][index] = '0x' + '0' * 24 + '66' * 20
    with pytest.raises(PaymentRejected):
        inspect(s, c, results)


def test_duplicate_matching_logs_are_ambiguous():
    s, c, results = fixture()
    logs = results['eth_getTransactionReceipt']['logs']
    logs.append(copy.deepcopy(logs[0])); logs[1]['logIndex'] = '0x3'
    with pytest.raises(PaymentRejected):
        inspect(s, c, results)


def test_distinct_receipt_identities_may_refer_to_same_transaction_but_are_unverified():
    s, c, results = fixture(); first = inspect(s, c, results)
    c['receipt_hash'] = '0x' + '66' * 32
    second = inspect(s, c, results)
    assert first['transaction_hash'] == second['transaction_hash']
    assert first['receipt_identity'] != second['receipt_identity']
    assert not first['consumption_verified'] and not second['consumption_verified']


def test_rpc_error_is_redacted():
    def failing(_method, _params):
        raise RuntimeError('sensitive endpoint')
    s, c, _ = fixture()
    with pytest.raises(PaymentRejected, match='Chain evidence unavailable'):
        EvmTransferEvidence(failing).inspect(settlement=s, consumption=c, network=NETWORK,
                                             asset=ASSET, payer=PAYER, recipient=RECIPIENT, amount=10000)
