"""Validate unsigned QDay Aevum deployment plans. Never broadcasts."""

from __future__ import annotations

import json
import re
from pathlib import Path

from integrations.aevum.config import AEVUM_CHAIN_ID, DEFAULT_RPC, TUSD8, TUSD8_DECIMALS

_SHA256 = re.compile(r'^[0-9a-f]{64}$')
_ADDRESS = re.compile(r'^0x[0-9a-fA-F]{40}$')
_MAX_PLAN_BYTES = 65_536


class DeploymentPlanError(ValueError):
    """Closed validation failure; do not include plan secrets in messages."""


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DeploymentPlanError('Duplicate plan field')
        result[key] = value
    return result


def load_unsigned_plan(path: str | Path) -> dict:
    raw = Path(path).read_bytes()
    if not raw or len(raw) > _MAX_PLAN_BYTES:
        raise DeploymentPlanError('Bounded unsigned deployment plan required')
    try:
        value = json.loads(raw, object_pairs_hook=_pairs)
    except json.JSONDecodeError as exc:
        raise DeploymentPlanError('Deployment plan is not valid JSON') from exc
    return validate_unsigned_plan(value)


def validate_unsigned_plan(value: object) -> dict:
    if not isinstance(value, dict):
        raise DeploymentPlanError('Deployment plan must be an object')
    required = {'version', 'purpose', 'broadcast', 'network', 'contract', 'gas', 'operator_steps', 'refusals'}
    if set(value) != required:
        raise DeploymentPlanError('Unsupported deployment plan shape')
    if value['version'] != 1 or value['purpose'] != 'unsigned_aevum_router_deployment_plan':
        raise DeploymentPlanError('Unsupported deployment plan version')
    if value['broadcast'] is not False:
        raise DeploymentPlanError('Only unsigned non-broadcast plans are accepted')
    network = value['network']
    if (not isinstance(network, dict)
            or network.get('chain_id') != AEVUM_CHAIN_ID
            or network.get('rpc') != DEFAULT_RPC
            or not isinstance(network.get('token'), dict)
            or network['token'].get('address', '').lower() != TUSD8.lower()
            or network['token'].get('decimals') != TUSD8_DECIMALS):
        raise DeploymentPlanError('Plan must pin official Aevum network and tUSD8')
    contract = value['contract']
    if (not isinstance(contract, dict)
            or contract.get('name') != 'QDayInvoicePayments'
            or not _SHA256.fullmatch(str(contract.get('runtime_sha256', '')))
            or not _SHA256.fullmatch(str(contract.get('creation_sha256', '')))
            or type(contract.get('creation_bytecode_bytes')) is not int
            or type(contract.get('deployed_bytecode_bytes')) is not int
            or contract['creation_bytecode_bytes'] < 1
            or contract['deployed_bytecode_bytes'] < 1):
        raise DeploymentPlanError('Plan contract fingerprints are incomplete')
    gas = value['gas']
    if (not isinstance(gas, dict)
            or not str(gas.get('estimated_create_gas', '')).isdigit()
            or not str(gas.get('recommended_gas_limit', '')).isdigit()
            or int(gas['recommended_gas_limit']) < int(gas['estimated_create_gas'])
            or int(gas['recommended_gas_limit']) > 5_000_000):
        raise DeploymentPlanError('Plan gas bounds are invalid')
    if int(gas['recommended_gas_limit']) * int(gas.get('assumed_gas_price_wei', '0')) > 5 * 10**16:
        # Soft ceiling: 0.05 tQDAY at the assumed price. Operator may raise after review.
        raise DeploymentPlanError('Bounded test-gas cost exceeds 0.05 tQDAY review ceiling')
    steps = value['operator_steps']
    refusals = value['refusals']
    if (not isinstance(steps, list) or not steps or not all(isinstance(item, str) and item for item in steps)
            or not isinstance(refusals, list) or 'No automatic broadcast' not in refusals):
        raise DeploymentPlanError('Operator steps and broadcast refusal are required')
    return value


def require_distinct_merchant_recipient(*, buyer: str, merchant: str, router: str | None = None) -> str:
    if not isinstance(buyer, str) or not isinstance(merchant, str):
        raise DeploymentPlanError('Buyer and merchant public addresses required')
    if not _ADDRESS.fullmatch(buyer) or not _ADDRESS.fullmatch(merchant):
        raise DeploymentPlanError('Public addresses must be 0x-prefixed 20-byte hex')
    if buyer.lower() == merchant.lower():
        raise DeploymentPlanError('Merchant recipient must differ from the buyer')
    if router is not None:
        if not isinstance(router, str) or not _ADDRESS.fullmatch(router):
            raise DeploymentPlanError('Router public address invalid')
        if router.lower() in {buyer.lower(), merchant.lower()}:
            raise DeploymentPlanError('Router must differ from buyer and merchant')
    return merchant.lower()


def offering_path_gate(*, physical_item_confirmed: bool, digital_kit_selected: bool,
                       digital_payment_support_reviewed: bool) -> str:
    """Return the allowed engineering path; never invent inventory."""
    if physical_item_confirmed and digital_kit_selected:
        raise DeploymentPlanError('Choose exactly one authentic offering path')
    if physical_item_confirmed:
        return 'physical_goods_qday_adapter'
    if digital_kit_selected:
        if not digital_payment_support_reviewed:
            raise DeploymentPlanError(
                'Website/source kit requires reviewed digital-offering payment support first')
        return 'digital_offering_extension_required'
    raise DeploymentPlanError('Operator must select an authentic offering path')
