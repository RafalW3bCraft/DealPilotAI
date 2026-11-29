"""Versioned invoice router plans and read-only RPC observations.

This module never signs, broadcasts, changes invoice status or authorizes
fulfillment. Runtime code pins must come from an independently reviewed build,
never from the same RPC observation being checked. Local EVM tests are not
Aevum settlement evidence. See docs/hackathon-mania/QDAY_INVOICE_PROTOCOL.md before activation.
"""
from dataclasses import dataclass
import hashlib
import re
import time

from .bound_invoices import Invoice, RPC, _bytes, _quantity
from .config import AEVUM_CHAIN_ID, TRANSFER_TOPIC, TUSD8
from .errors import ChainMismatch, PaymentUnverified

DOMAIN = hashlib.sha256(b'DealPilotAI/QDay/invoice/v1').digest()
# Keccak signatures are cross-checked against solc/ethers in qday_contracts.cjs.
PAY_SELECTOR = '0x503b584b'
INVOICE_PAID_TOPIC = '0x5750acb766d3d301b91a38c8ae946360ee4b39eb7762323a03f9426c35a4a138'
APPROVE_SELECTOR = '0x095ea7b3'


@dataclass(frozen=True)
class RouterPolicy:
    router: str
    runtime_sha256: str
    token_runtime_sha256: str
    min_confirmations: int = 12

    def __post_init__(self):
        object.__setattr__(self, 'router', _address(self.router))
        for digest in (self.runtime_sha256, self.token_runtime_sha256):
            if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
                raise ValueError('Reviewed router and token runtime SHA256 are required')
        if type(self.min_confirmations) is not int or self.min_confirmations < 1:
            raise ValueError('Positive confirmation requirement is required')


def _address(value):
    result = _bytes(value, 20)
    if int(result, 16) == 0:
        raise ValueError('Nonzero address is required')
    return result


def _uint(value):
    if type(value) is not int or not 0 <= value < 2**256:
        raise ValueError('Expected uint256')
    return value.to_bytes(32, 'big')


def _word_address(value):
    return bytes.fromhex(_address(value)[2:]).rjust(32, b'\0')


def payment_plan(invoice: Invoice, policy: RouterPolicy, *, now: int | None = None) -> dict:
    """Prepare a currently unpaid invoice; callers still need a durable dispatch gate."""
    plan = _plan(invoice, policy)
    if invoice.status != 'pending' or invoice.historical_status is not None or invoice.tx_hash is not None:
        raise PaymentUnverified('Invoice already has a payment or review state')
    checked_at = int(time.time()) if now is None else now
    if type(checked_at) is not int or not invoice.created_at <= checked_at <= invoice.expires_at:
        raise PaymentUnverified('Invoice is not currently payable')
    return plan


def _plan(invoice: Invoice, policy: RouterPolicy) -> dict:
    """Canonical immutable commitment, also used for historical observations."""
    if invoice.chain != AEVUM_CHAIN_ID or type(invoice.chain) is not int:
        raise ValueError('Only Aevum Testnet invoices are supported')
    if (not isinstance(invoice.id, str) or not invoice.id or len(invoice.id) > 128
            or type(invoice.amount) is not int or invoice.amount <= 0
            or type(invoice.created_at) is not int or invoice.created_at < 0
            or type(invoice.expires_at) is not int
            or invoice.expires_at <= invoice.created_at):
        raise ValueError('Invalid immutable invoice terms')
    payer, merchant = _address(invoice.payer), _address(invoice.merchant)
    if merchant in (payer, policy.router) or payer == policy.router:
        raise ValueError('Recipient must differ from payer and router')
    nonce = hashlib.sha256(b'DealPilotAI/QDay/invoice-id/v1\0'
        + hashlib.sha256(invoice.id.encode('utf-8')).digest() + _uint(invoice.created_at)).digest()
    encoded = (DOMAIN + _uint(invoice.chain) + _word_address(policy.router)
        + _word_address(TUSD8) + nonce + _word_address(payer)
        + _word_address(merchant) + _uint(invoice.amount) + _uint(invoice.expires_at))
    commitment = '0x' + hashlib.sha256(encoded).hexdigest()
    return {
        'protocol': 'qday-invoice-router-v1', 'invoice_id': invoice.id,
        'chain_id': invoice.chain, 'token': TUSD8.lower(), 'decimals': 6,
        'payer': payer, 'merchant': merchant, 'amount_atomic': str(invoice.amount),
        'deadline': invoice.expires_at, 'nonce': '0x' + nonce.hex(),
        'commitment': commitment, 'requires_buyer_approval': True, 'broadcast': False,
        'approval': {'from': payer, 'to': TUSD8.lower(), 'value': '0x0',
            'data': APPROVE_SELECTOR + (_word_address(policy.router) + _uint(invoice.amount)).hex()},
        'payment': {'from': payer, 'to': policy.router, 'value': '0x0',
            'data': PAY_SELECTOR + (nonce + _word_address(merchant) + _uint(invoice.amount) + _uint(invoice.expires_at)).hex()},
    }


def verify_router_payment(invoice: Invoice, tx_hash: str, policy: RouterPolicy, rpc: RPC) -> dict:
    """Check an observation against persisted terms; caller still must journal it.

    The result intentionally cannot mark a database invoice paid. Atomic durable
    cross-store consumption and reviewed rollout are separate activation gates.
    """
    try:
        return _verify(invoice, _bytes(tx_hash, 32), policy, rpc)
    except (PaymentUnverified, ChainMismatch):
        raise
    except Exception as exc:
        raise PaymentUnverified('Invoice router evidence is unavailable or malformed') from exc


def _verify(invoice, tx_hash, policy, rpc):
    plan = _plan(invoice, policy)
    chain = rpc.call('eth_chainId', [])
    if _quantity(chain) != AEVUM_CHAIN_ID:
        raise ChainMismatch('RPC is not Aevum Testnet')
    receipt = rpc.call('eth_getTransactionReceipt', [tx_hash])
    tx = rpc.call('eth_getTransactionByHash', [tx_hash])
    number = _quantity(receipt['blockNumber'])
    index = _quantity(receipt['transactionIndex'])
    block_hash = _bytes(receipt['blockHash'], 32)
    if (_bytes(receipt['transactionHash'], 32) != tx_hash or _quantity(receipt['status']) != 1
            or _bytes(tx['hash'], 32) != tx_hash or _address(tx['from']) != plan['payer']
            or _address(tx['to']) != policy.router or _quantity(tx['value']) != 0
            or tx['input'].lower() != plan['payment']['data']
            or _bytes(tx['blockHash'], 32) != block_hash
            or _quantity(tx['blockNumber']) != number or _quantity(tx['transactionIndex']) != index):
        raise PaymentUnverified('Transaction does not match the immutable invoice')
    if 'chainId' in tx and _quantity(tx['chainId']) != AEVUM_CHAIN_ID:
        raise PaymentUnverified('Transaction chain differs from invoice chain')
    block = rpc.call('eth_getBlockByNumber', [hex(number), False])
    if (_bytes(block['hash'], 32) != block_hash or _quantity(block['number']) != number
            or not invoice.created_at <= _quantity(block['timestamp']) <= invoice.expires_at
            or not isinstance(block['transactions'], list) or index >= len(block['transactions'])
            or _bytes(block['transactions'][index], 32) != tx_hash):
        raise PaymentUnverified('Payment block is not canonical or outside invoice window')
    head = rpc.call('eth_blockNumber', [])
    confirmations = _quantity(head) - number + 1
    if confirmations < policy.min_confirmations:
        raise PaymentUnverified('Confirmation requirement is unmet')
    codes = {}
    for address, expected_hash in ((policy.router, policy.runtime_sha256), (TUSD8.lower(), policy.token_runtime_sha256)):
        codes[address] = []
        for tag in (hex(number), 'latest'):
            code = rpc.call('eth_getCode', [address, tag])
            if not isinstance(code, str) or not re.fullmatch('0x(?:[0-9a-fA-F]{2})+', code):
                raise PaymentUnverified('Pinned runtime code is unavailable')
            if hashlib.sha256(bytes.fromhex(code[2:])).hexdigest() != expected_hash:
                raise PaymentUnverified('Runtime differs from the reviewed build')
            codes[address].append(code)
    logs = receipt['logs']
    if not isinstance(logs, list):
        raise PaymentUnverified('Payment logs are unavailable')
    seen, transfers, events = set(), [], []
    expected_data = '0x' + (_word_address(plan['merchant']) + _uint(invoice.amount) + _uint(invoice.expires_at)).hex()
    for log in logs:
        log_index = _quantity(log['logIndex'])
        if (log_index in seen or log.get('removed') is not False
                or _bytes(log['blockHash'], 32) != block_hash
                or _quantity(log['blockNumber']) != number
                or _bytes(log['transactionHash'], 32) != tx_hash
                or _quantity(log['transactionIndex']) != index):
            raise PaymentUnverified('Log provenance is invalid')
        seen.add(log_index)
        emitter = _bytes(log['address'], 20)
        topics = log['topics']
        if not isinstance(topics, list) or not topics:
            raise PaymentUnverified('Log topics are malformed')
        topics = [_bytes(item, 32) for item in topics]
        if emitter == TUSD8.lower() and topics[0] == TRANSFER_TOPIC:
            if topics != [TRANSFER_TOPIC, '0x'+_word_address(plan['payer']).hex(), '0x'+_word_address(plan['merchant']).hex()] or _bytes(log['data'], 32) != '0x'+_uint(invoice.amount).hex():
                raise PaymentUnverified('Token transfer differs from invoice')
            transfers.append(log_index)
        if emitter == policy.router and topics[0] == INVOICE_PAID_TOPIC:
            if topics != [INVOICE_PAID_TOPIC, plan['commitment'], plan['nonce'], '0x'+_word_address(plan['payer']).hex()] or not isinstance(log['data'], str) or log['data'].lower() != expected_data:
                raise PaymentUnverified('Invoice payment event differs from invoice')
            events.append(log_index)
    if len(transfers) != 1 or len(events) != 1 or transfers[0] >= events[0]:
        raise PaymentUnverified('Exactly one correlated transfer and invoice event are required')
    final_block = rpc.call('eth_getBlockByNumber', [hex(number), False])
    if _bytes(final_block['hash'], 32) != block_hash:
        raise PaymentUnverified('Payment block changed during verification')
    return {'protocol': plan['protocol'], 'invoice_id': invoice.id, 'transaction_hash': tx_hash,
        'commitment': plan['commitment'], 'amount_atomic': plan['amount_atomic'],
        'block_hash': block_hash, 'block_number': number, 'observed_confirmations': confirmations,
        'status': 'verified_observation', 'settlement_journaled': False,
        'rpc_results': {'chain': chain, 'receipt': receipt, 'transaction': tx,
            'block': block, 'head': head, 'router_code': codes, 'final_block': final_block}}
