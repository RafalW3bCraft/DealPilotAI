"""Read-only EVM transfer evidence for Telegraph test networks.

This module does not authenticate Telegraph consumption receipts and cannot be
used as the existing purchase verifier. The caller supplies a trusted JSON-RPC
callable; this module never creates a network connection or signs anything.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .errors import PaymentRejected

_TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
_TOKENS = {
    'eip155:11155111': '0xcc194e1a843b658526d0d5c431f670028582ae17',
    'eip155:84532': '0x036cbd53842c5426634e7929541ec2318f3dcf7e',
}
_HASH = re.compile(r'0x[0-9a-fA-F]{64}\Z')
_ADDRESS = re.compile(r'0x[0-9a-fA-F]{40}\Z')
_HEX = re.compile(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)\Z')


def _fail():
    raise PaymentRejected('Unable to verify on-chain transfer evidence')


def _quantity(value: Any) -> int:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        _fail()
    return int(value, 16)


def _data_amount(value: Any) -> int:
    return int(_hash(value), 16)


def _address(value: Any) -> str:
    if not isinstance(value, str) or not _ADDRESS.fullmatch(value):
        _fail()
    return value.lower()


def _hash(value: Any) -> str:
    if not isinstance(value, str) or not _HASH.fullmatch(value):
        _fail()
    return value.lower()


def _topic_address(value: Any) -> str:
    value = _hash(value)
    if value[2:26] != '0' * 24:
        _fail()
    return '0x' + value[26:]


class EvmTransferEvidence:
    """Inspect canonical receipt logs through a caller-configured RPC provider.

    `rpc(method, params)` returns the decoded JSON-RPC result or raises.
    The result identifies one transfer log, but does not authorize settlement,
    independently authenticate consumption, or allocate a log to a receipt.
    """

    def __init__(self, rpc: Callable[[str, list], Any], *, confirmations: int = 12):
        if not callable(rpc) or type(confirmations) is not int or not 1 <= confirmations <= 10000:
            raise ValueError('Explicit RPC callable and positive confirmation policy required')
        self.rpc = rpc
        self.confirmations = confirmations

    def inspect(self, *, settlement: Mapping[str, Any], consumption: Mapping[str, Any],
                network: str, asset: str, payer: str, recipient: str, amount: int) -> dict:
        if network not in _TOKENS or _address(asset) != _TOKENS[network]:
            _fail()
        payer, recipient = _address(payer), _address(recipient)
        if type(amount) is not int or not 0 < amount <= 50000:
            _fail()
        tx = _hash(settlement.get('transaction'))
        receipt_identity = _hash(consumption.get('receipt_hash'))
        receipt_amount = consumption.get('amount_uusdc')
        if isinstance(receipt_amount, str) and receipt_amount.isascii() and receipt_amount.isdigit():
            receipt_amount = int(receipt_amount)
        if (settlement.get('success') is not True or settlement.get('network') != network
                or _address(settlement.get('payer')) != payer
                or consumption.get('rail') != 'x402' or consumption.get('settlement') != 'onchain'
                or consumption.get('chain') != network or _hash(consumption.get('tx_hash')) != tx
                or _address(consumption.get('payer')) != payer
                or type(receipt_amount) is not int or receipt_amount != amount):
            _fail()
        try:
            chain = self.rpc('eth_chainId', [])
            receipt = self.rpc('eth_getTransactionReceipt', [tx])
            head = self.rpc('eth_blockNumber', [])
            if not isinstance(receipt, dict):
                _fail()
            block_num = _quantity(receipt.get('blockNumber'))
            block_hash = _hash(receipt.get('blockHash'))
            block = self.rpc('eth_getBlockByNumber', [receipt['blockNumber'], False])
        except PaymentRejected:
            raise
        except Exception:
            raise PaymentRejected('Chain evidence unavailable') from None
        if (_quantity(chain) != int(network.split(':')[1]) or _quantity(receipt.get('status')) != 1
                or _hash(receipt.get('transactionHash')) != tx or not isinstance(block, dict)
                or _hash(block.get('hash')) != block_hash or _quantity(block.get('number')) != block_num
                or _quantity(head) < block_num or _quantity(head) - block_num + 1 < self.confirmations):
            _fail()
        logs = receipt.get('logs')
        if not isinstance(logs, list):
            _fail()
        matches = []
        for log in logs:
            if not isinstance(log, dict) or str(log.get('address', '')).lower() != asset.lower():
                continue
            topics = log.get('topics')
            if not isinstance(topics, list) or len(topics) != 3 or str(topics[0]).lower() != _TRANSFER:
                continue
            if (_topic_address(topics[1]) != payer or _topic_address(topics[2]) != recipient
                    or _data_amount(log.get('data')) != amount):
                continue
            if (log.get('removed') is not False or _hash(log.get('transactionHash')) != tx
                    or _hash(log.get('blockHash')) != block_hash
                    or _quantity(log.get('blockNumber')) != block_num):
                _fail()
            matches.append(_quantity(log.get('logIndex')))
        if len(matches) != 1:
            _fail()
        return {
            'chain_transfer_verified': True,
            'consumption_verified': False,
            'receipt_identity': receipt_identity,
            'transaction_hash': tx,
            'log_index': matches[0],
            'block_hash': block_hash,
            'confirmations': _quantity(head) - block_num + 1,
            'limitations': 'RPC and confirmation policy are trusted; receipt authenticity, request binding and transfer allocation remain unverified.',
        }
