"""Correlate x402 settlement and Telegraph consumption before chain verification."""
import base64
import json
import re
from .errors import PaymentRejected


def _object(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError('Duplicate evidence field')
        result[key] = value
    return result


def _header(headers, name):
    raw = headers.get(name)
    if not isinstance(raw,str) or not 1 <= len(raw) <= 16384:
        raise PaymentRejected('Settlement and consumption receipts are required')
    try:
        decoded = json.loads(base64.b64decode(raw+'='*(-len(raw)%4),validate=True),object_pairs_hook=_object)
    except (ValueError,UnicodeError):
        raise PaymentRejected('Unreadable settlement evidence') from None
    if not isinstance(decoded,dict):
        raise PaymentRejected('Invalid settlement evidence')
    return decoded


def verify_settlement(headers, grant, option, intent, chain_verifier):
    settlement = _header(headers,'payment-response')
    consumption = _header(headers,'x-telegraph-receipt')
    tx = settlement.get('transaction')
    receipt_id = consumption.get('receipt_hash')
    amount = consumption.get('amount_uusdc')
    if isinstance(amount, str) and amount.isascii() and amount.isdigit() and len(amount) <= 20:
        amount = int(amount)
    if (settlement.get('success') is not True
        or settlement.get('network') != option.network
        or str(settlement.get('payer','')).lower() != grant['payer']
        or not isinstance(tx,str) or not re.fullmatch(r'0x[0-9a-fA-F]{64}',tx)
        or not isinstance(receipt_id,str) or not receipt_id
        or consumption.get('rail') != 'x402'
        or consumption.get('settlement') != 'onchain'
        or consumption.get('chain') != option.network
        or str(consumption.get('tx_hash','')).lower() != tx.lower()
        or str(consumption.get('payer','')).lower() != grant['payer']
        or consumption.get('intent') != intent
        or type(amount) is not int
        or amount != option.amount_atomic
        or not consumption.get('miner') or not consumption.get('timestamp')):
        raise PaymentRejected('Settlement and consumption evidence do not match')
    if chain_verifier is None:
        raise PaymentRejected('Independent settlement verification is not configured')
    proof = chain_verifier(settlement,consumption,grant,option)
    if not isinstance(proof,dict) or proof.get('verified') is not True:
        raise PaymentRejected('Independent settlement verification failed')
    return dict(receipt_hash=receipt_id,tx_hash=tx,settlement=settlement,
                consumption=consumption,chain_evidence=proof)
