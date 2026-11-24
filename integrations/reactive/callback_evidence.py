"""Check a destination callback receipt against a caller-selected trusted RPC.

This proves neither deployment identity, origin-event correlation nor Reactive
execution. Contract addresses and RPC must be trusted independently. L2 block
confirmations do not establish L1 finality. No RPC transport is included.
"""
from dataclasses import dataclass
import re

HANDLED_TOPIC = '0xbf700e8aecbb18ffe62b520c3fb5a3f03e0b2e55131f8b0606c93974a0d957e7'
TEST_CHAINS = {84532, 1301}


class CallbackEvidenceError(ValueError):
    """Evidence is absent, malformed or inconsistent with the configured chain."""


@dataclass(frozen=True)
class CallbackEvidence:
    tx_hash: str
    block_hash: str
    log_index: int
    event_id: str
    sku_hash: str
    reference_cents: int
    observed_cents: int
    confirmations: int


def _hex(value, size):
    if not isinstance(value, str) or not re.fullmatch(rf'0x[0-9a-fA-F]{{{size * 2}}}', value):
        raise CallbackEvidenceError('Invalid hexadecimal evidence')
    return value.lower()


def _number(value):
    if not isinstance(value, str) or not re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)', value):
        raise CallbackEvidenceError('Invalid RPC quantity')
    return int(value, 16)


def verify_callback(rpc, *, tx_hash, log_index, chain_id, contract, reactive_sender, confirmations=12):
    """Verify one Handled event; callers are responsible for RPC trust and policy."""
    if type(chain_id) is not int or chain_id not in TEST_CHAINS:
        raise CallbackEvidenceError('Unsupported destination chain')
    if type(log_index) is not int or log_index < 0 or type(confirmations) is not int or confirmations < 1:
        raise CallbackEvidenceError('Invalid log index or confirmation policy')
    tx_hash, contract, reactive_sender = _hex(tx_hash, 32), _hex(contract, 20), _hex(reactive_sender, 20)
    if contract == '0x' + '00' * 20 or reactive_sender == '0x' + '00' * 20:
        raise CallbackEvidenceError('Callback contract and reactive sender must be nonzero')
    try:
        if _number(rpc.call('eth_chainId', [])) != chain_id:
            raise CallbackEvidenceError('Wrong destination chain')
        receipt = rpc.call('eth_getTransactionReceipt', [tx_hash])
        if not isinstance(receipt, dict) or _hex(receipt['transactionHash'], 32) != tx_hash:
            raise CallbackEvidenceError('Receipt not found or mismatched')
        if _number(receipt['status']) != 1:
            raise CallbackEvidenceError('Callback transaction did not succeed')
        block_hash = _hex(receipt['blockHash'], 32)
        block_number = _number(receipt['blockNumber'])
        tx_index = _number(receipt['transactionIndex'])
        block = rpc.call('eth_getBlockByNumber', [hex(block_number), False])
        transactions = block['transactions']
        if (_hex(block['hash'], 32) != block_hash or _number(block['number']) != block_number
                or not isinstance(transactions, list) or tx_index >= len(transactions)
                or _hex(transactions[tx_index], 32) != tx_hash):
            raise CallbackEvidenceError('Callback block is not canonical')
        observed_confirmations = _number(rpc.call('eth_blockNumber', [])) - block_number + 1
        if observed_confirmations < confirmations:
            raise CallbackEvidenceError('Callback needs more confirmations')
        latest_block = rpc.call('eth_getBlockByNumber', [hex(block_number), False])
        if (_hex(latest_block['hash'], 32) != block_hash
                or _number(latest_block['number']) != block_number):
            raise CallbackEvidenceError('Callback block changed during verification')
        logs = receipt['logs']
        if not isinstance(logs, list):
            raise CallbackEvidenceError('Receipt logs are malformed')
        matching = [log for log in logs if isinstance(log, dict) and _number(log['logIndex']) == log_index]
        if len(matching) != 1:
            raise CallbackEvidenceError('Callback log is missing or duplicated')
        log = matching[0]
        if (_hex(log['address'], 20) != contract or log['removed'] is not False
                or _hex(log['transactionHash'], 32) != tx_hash or _hex(log['blockHash'], 32) != block_hash
                or _number(log['blockNumber']) != block_number or _number(log['transactionIndex']) != tx_index):
            raise CallbackEvidenceError('Callback log provenance is invalid')
        topics = log['topics']
        if not isinstance(topics, list) or len(topics) != 4 or _hex(topics[0], 32) != HANDLED_TOPIC:
            raise CallbackEvidenceError('Unexpected callback event')
        event_id, sender, sku = (_hex(item, 32) for item in topics[1:])
        if sender != '0x' + '00' * 12 + reactive_sender[2:]:
            raise CallbackEvidenceError('Unexpected reactive sender')
        data = _hex(log['data'], 64)
        reference, observed = int(data[2:66], 16), int(data[66:], 16)
        if observed <= reference:
            raise CallbackEvidenceError('Price guard did not trigger')
        return CallbackEvidence(tx_hash, block_hash, log_index, event_id, sku, reference, observed,
                                observed_confirmations)
    except CallbackEvidenceError:
        raise
    except Exception:
        raise CallbackEvidenceError('Callback evidence is unavailable or malformed') from None
