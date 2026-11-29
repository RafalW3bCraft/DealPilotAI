"""Bounded operator manifest for opt-in Testnet checkout; no automatic migration.

This file is server configuration, not a merchant self-approval endpoint. A
deployment operator must obtain actual merchant approval of recipients/prices.
"""
import json
from pathlib import Path
import re
from uuid import UUID

from commerce.qday_orders import MerchantTokenTerms, QDayOrders
from integrations.aevum.config import AEVUM_CHAIN_ID, DEFAULT_RPC, TUSD8, rpc_url
from integrations.aevum.invoice_protocol import RouterPolicy
from integrations.aevum.wallet_proofs import WalletProofs
from commerce.quote_wallet_proofs import QuoteWalletProofs


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate configuration field')
        result[key] = value
    return result


def read_checkout_manifest(path):
    try:
        with Path(path).open('rb') as handle:
            raw = handle.read(65_537)
        if not raw or len(raw) > 65_536:
            raise ValueError('Bounded manifest required')
        value = json.loads(raw, object_pairs_hook=_unique_pairs)
        if (not isinstance(value, dict) or set(value) != {'version', 'chain_id', 'asset_contract_address', 'policy', 'merchant_terms'}
                or type(value['version']) is not int or value['version'] != 1
                or type(value['chain_id']) is not int or value['chain_id'] != AEVUM_CHAIN_ID
                or not isinstance(value['asset_contract_address'], str)
                or value['asset_contract_address'].lower() != TUSD8.lower()
                or not isinstance(value['policy'], dict)
                or set(value['policy']) != {'router', 'runtime_sha256', 'token_runtime_sha256', 'min_confirmations'}):
            raise ValueError('Unsupported manifest')
        policy = RouterPolicy(**value['policy'])
        if policy.min_confirmations < 12:
            raise ValueError('Application confirmation floor is twelve')
        terms = value['merchant_terms']
        if not isinstance(terms, dict) or not 1 <= len(terms) <= 100:
            raise ValueError('Explicit bounded merchant terms required')
        approved = {}
        count = 0
        for organization, items in terms.items():
            if str(UUID(organization)) != organization or not isinstance(items, dict) or not items:
                raise ValueError('Canonical organization and products required')
            approved[organization] = {}
            for sku, fields in items.items():
                count += 1
                if (count > 100 or re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,63}', sku) is None
                        or not isinstance(fields, dict) or set(fields) != {'recipient', 'unit_amount', 'product_version'}):
                    raise ValueError('Bounded explicit product token terms required')
                approved[organization][sku] = MerchantTokenTerms(**fields)
        return policy, approved
    except (OSError, TypeError, ValueError, AttributeError, RecursionError):
        # Do not include manifest values or filesystem details in startup logs.
        raise RuntimeError('QDay checkout manifest is unavailable or invalid; activation refused') from None


def configure_qday_checkout(app, reservations, config):
    """Fail closed before registration; never creates a schema or publishes policy."""
    if rpc_url().rstrip('/') != DEFAULT_RPC:
        raise RuntimeError('Public QDay checkout requires the official allowlisted Aevum RPC')
    policy, terms = read_checkout_manifest(config.QDAY_CHECKOUT_MANIFEST)
    proofs = WalletProofs(reservations.engine, origin=config.APP_BASE_URL)
    service = QDayOrders(reservations, QuoteWalletProofs(reservations, proofs), policy=policy, merchant_terms=terms)
    with reservations.engine.begin() as conn:
        service._policy(conn)
    from integrations.aevum.rpc import JsonRpc
    from web.qday_checkout import register_qday_checkout
    register_qday_checkout(app, service, JsonRpc(DEFAULT_RPC, timeout=5, max_response_bytes=1_048_576))
