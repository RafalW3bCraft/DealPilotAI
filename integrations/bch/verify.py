"""Match a BCH transaction document to a merchant cashaddr and an amount.

The transaction id is only a lookup key. The document must name that same id
and include an output. This module has no signing path.
"""

from __future__ import annotations

from .errors import PaymentUnverified

CASHADDR_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
PREFIXES = {"mainnet": "bitcoincash:", "chipnet": "bchtest:"}


class BchObserver:
    def __init__(self, merchant: str, network: str = "mainnet", min_confirmations: int = 1):
        if network not in PREFIXES:
            raise ValueError("network must be mainnet or chipnet")
        if isinstance(min_confirmations, bool) or not isinstance(min_confirmations, int) or min_confirmations < 1:
            raise ValueError("min_confirmations must be a positive integer")
        self.merchant = _cashaddr(merchant, PREFIXES[network])
        self.network = network
        self.min_confirmations = min_confirmations

    def observe(self, txid: str, expected_sats: int, document: dict) -> dict:
        normalized = _txid(txid)
        if isinstance(expected_sats, bool) or not isinstance(expected_sats, int) or expected_sats <= 0:
            raise PaymentUnverified("expected amount must be a positive integer of satoshis")
        if not isinstance(document, dict) or str(document.get("txid", "")).lower() != normalized:
            raise PaymentUnverified("chain document is for a different transaction")
        confirmations = document.get("confirmations")
        if isinstance(confirmations, bool) or not isinstance(confirmations, int) or confirmations < 0:
            raise PaymentUnverified("chain document has no confirmation count")
        outputs = document.get("outputs")
        if not isinstance(outputs, list):
            raise PaymentUnverified("chain document has no outputs")
        paid_to_merchant = _merchant_total(outputs, self.merchant)
        status = "awaiting_payment"
        if confirmations >= self.min_confirmations and paid_to_merchant == expected_sats:
            status = "matched"
        elif confirmations >= self.min_confirmations and paid_to_merchant > expected_sats:
            status = "requires_review"
        return {
            "network": self.network,
            "txid": normalized,
            "merchant": self.merchant,
            "expected_sats": expected_sats,
            "observed_sats": paid_to_merchant,
            "confirmations": confirmations,
            "status": status,
            "checkout_complete": False,
            "funds_moved": False,
        }


def from_blockchair(payload: dict, txid: str) -> dict:
    """Normalize a Blockchair dashboard payload. A missing output stays unverified."""
    normalized = _txid(txid)
    if not isinstance(payload, dict):
        raise PaymentUnverified("chain document is for a different transaction")
    data = payload.get("data")
    entry = data.get(normalized) if isinstance(data, dict) else None
    if not isinstance(entry, dict):
        raise PaymentUnverified("chain document is for a different transaction")
    transaction = entry.get("transaction")
    if not isinstance(transaction, dict) or str(transaction.get("hash", "")).lower() != normalized:
        raise PaymentUnverified("chain document is for a different transaction")
    block_id = transaction.get("block_id")
    state = payload.get("context", {}).get("state") if isinstance(payload.get("context"), dict) else None
    if isinstance(block_id, bool) or not isinstance(block_id, int) or block_id <= 0:
        confirmations = 0
    elif isinstance(state, bool) or not isinstance(state, int) or state < block_id:
        raise PaymentUnverified("chain document has no confirmation count")
    else:
        confirmations = state - block_id + 1
    raw_outputs = entry.get("outputs")
    if not isinstance(raw_outputs, list):
        raise PaymentUnverified("chain document has no outputs")
    outputs = []
    for output in raw_outputs:
        if not isinstance(output, dict):
            continue
        value = output.get("value")
        if isinstance(value, bool) or not isinstance(value, int):
            raise PaymentUnverified("chain document has no outputs")
        outputs.append({"address": str(output.get("recipient", "")).lower(), "value_sats": value})
    return {"txid": normalized, "confirmations": confirmations, "outputs": outputs}


def _cashaddr(address: str, prefix: str) -> str:
    if not isinstance(address, str) or address != address.strip():
        raise ValueError("merchant must be a valid cashaddr")
    if address != address.lower() and address != address.upper():
        raise ValueError("mixed-case cashaddr is invalid")
    text = address.lower()
    if not text.startswith(prefix):
        raise ValueError("merchant must be a cashaddr for the selected network")
    body = text[len(prefix):]
    if not 9 <= len(body) <= 112 or any(char not in CASHADDR_CHARSET for char in body):
        raise ValueError("merchant must be a cashaddr for the selected network")
    values = [ord(c) & 31 for c in prefix[:-1]] + [0] + [CASHADDR_CHARSET.index(c) for c in body]
    checksum = 1
    generators = (0x98f2bc8e61, 0x79b76d99e2, 0xf33e5fb3c4, 0xae2eabe2a8, 0x1e4f43e470)
    for value in values:
        top = checksum >> 35
        checksum = ((checksum & 0x07ffffffff) << 5) ^ value
        for i, generator in enumerate(generators):
            if top & (1 << i):
                checksum ^= generator
    if checksum != 1:
        raise ValueError("invalid cashaddr checksum")
    # Decode the 5-bit payload, rejecting non-canonical trailing padding.
    accumulator = bits = 0
    decoded = []
    for char in body[:-8]:
        accumulator = (accumulator << 5) | CASHADDR_CHARSET.index(char)
        bits += 5
        if bits >= 8:
            bits -= 8
            decoded.append((accumulator >> bits) & 255)
            accumulator &= (1 << bits) - 1
    if bits >= 5 or accumulator or not decoded:
        raise ValueError("invalid cashaddr padding")
    # Only the documented conventional BCH destination types are supported.
    if decoded[0] not in (0, 8, 11) or len(decoded) != {0: 21, 8: 21, 11: 33}[decoded[0]]:
        raise ValueError("unsupported cashaddr type or payload length")
    return text


def _txid(txid: str) -> str:
    text = txid.strip().lower()
    if len(text) != 64 or any(char not in "0123456789abcdef" for char in text):
        raise PaymentUnverified("transaction id must be 32 bytes of hex")
    return text


def _merchant_total(outputs: list, merchant: str) -> int:
    total = 0
    for output in outputs:
        if not isinstance(output, dict):
            continue
        if str(output.get("address", "")).lower() != merchant:
            continue
        value = output.get("value_sats")
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise PaymentUnverified("chain document has no outputs")
        total += value
    return total
