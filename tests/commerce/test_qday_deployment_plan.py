"""Unsigned Aevum deployment plans never authorize broadcast or invent offerings."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from integrations.aevum.config import AEVUM_CHAIN_ID, DEFAULT_RPC, TUSD8
from integrations.aevum.deployment_plan import (
    DeploymentPlanError,
    load_unsigned_plan,
    offering_path_gate,
    require_distinct_merchant_recipient,
    validate_unsigned_plan,
)

ROOT = Path(__file__).resolve().parents[2]
PLANNER = ROOT / 'scripts' / 'plan_qday_deploy.cjs'


def _minimal_plan(**changes):
    plan = {
        'version': 1,
        'purpose': 'unsigned_aevum_router_deployment_plan',
        'broadcast': False,
        'network': {
            'name': 'Aevum Testnet',
            'chain_id': AEVUM_CHAIN_ID,
            'chain_id_hex': '0xabe5',
            'rpc': DEFAULT_RPC,
            'explorer': 'https://explorer-test.qday.info',
            'token': {'address': TUSD8, 'symbol': 'tUSD8', 'decimals': 6},
        },
        'contract': {
            'name': 'QDayInvoicePayments',
            'source': 'integrations/aevum/contracts/QDayInvoicePayments.sol',
            'compiler': '0.8.39+commit.test',
            'optimizer': {'enabled': True, 'runs': 200},
            'evm_version': 'shanghai',
            'creation_bytecode_bytes': 4200,
            'deployed_bytecode_bytes': 3600,
            'creation_sha256': 'ab' * 32,
            'runtime_sha256': 'cd' * 32,
            'artifact': 'integrations/aevum/artifacts/QDayInvoicePayments.json',
        },
        'gas': {
            'estimated_create_gas': '500000',
            'recommended_gas_limit': '600000',
            'assumed_gas_price_wei': '1000000000',
            'assumed_gas_price_gwei': '1',
            'bounded_max_fee_wei': str(600000 * 1000000000),
            'bounded_max_fee_tqday': '0.00060000',
            'note': 'test',
        },
        'operator_steps': ['Review then manually deploy from a wallet you control.'],
        'refusals': ['No automatic broadcast', 'No server-held wallet secrets'],
    }
    plan.update(changes)
    return plan


def test_validate_unsigned_plan_accepts_complete_non_broadcast_shape():
    assert validate_unsigned_plan(_minimal_plan())['broadcast'] is False


@pytest.mark.parametrize('mutate', [
    lambda p: p.__setitem__('broadcast', True),
    lambda p: p.__setitem__('version', 2),
    lambda p: p['network'].__setitem__('chain_id', 1),
    lambda p: p['network']['token'].__setitem__('address', '0x' + '11' * 20),
    lambda p: p['gas'].__setitem__('recommended_gas_limit', '100'),
    lambda p: p.__setitem__('refusals', ['something else']),
    lambda p: p.__setitem__('extra', True),
])
def test_validate_unsigned_plan_fails_closed(mutate):
    plan = _minimal_plan()
    mutate(plan)
    with pytest.raises(DeploymentPlanError):
        validate_unsigned_plan(plan)


def test_gas_ceiling_rejects_unbounded_test_spend():
    plan = _minimal_plan()
    # Under the absolute gas-limit cap, but above the 0.05 tQDAY fee ceiling.
    plan['gas']['recommended_gas_limit'] = '4000000'
    plan['gas']['estimated_create_gas'] = '3500000'
    plan['gas']['assumed_gas_price_wei'] = '20000000000'
    with pytest.raises(DeploymentPlanError, match='0.05 tQDAY'):
        validate_unsigned_plan(plan)


def test_merchant_recipient_must_differ_from_buyer_and_router():
    buyer = '0x' + '8c' * 20
    merchant = '0x' + '22' * 20
    router = '0x' + '44' * 20
    assert require_distinct_merchant_recipient(buyer=buyer, merchant=merchant, router=router) == merchant.lower()
    with pytest.raises(DeploymentPlanError):
        require_distinct_merchant_recipient(buyer=buyer, merchant=buyer)
    with pytest.raises(DeploymentPlanError):
        require_distinct_merchant_recipient(buyer=buyer, merchant=merchant, router=merchant)


def test_offering_path_gate_requires_operator_choice_and_blocks_unreviewed_digital():
    assert offering_path_gate(physical_item_confirmed=True, digital_kit_selected=False,
                              digital_payment_support_reviewed=False) == 'physical_goods_qday_adapter'
    with pytest.raises(DeploymentPlanError, match='digital-offering'):
        offering_path_gate(physical_item_confirmed=False, digital_kit_selected=True,
                           digital_payment_support_reviewed=False)
    assert offering_path_gate(physical_item_confirmed=False, digital_kit_selected=True,
                              digital_payment_support_reviewed=True) == 'digital_offering_extension_required'
    with pytest.raises(DeploymentPlanError, match='authentic offering'):
        offering_path_gate(physical_item_confirmed=False, digital_kit_selected=False,
                           digital_payment_support_reviewed=False)
    with pytest.raises(DeploymentPlanError, match='exactly one'):
        offering_path_gate(physical_item_confirmed=True, digital_kit_selected=True,
                           digital_payment_support_reviewed=True)


def test_load_unsigned_plan_rejects_oversized_and_duplicate_keys(tmp_path):
    path = tmp_path / 'plan.json'
    path.write_text(json.dumps(_minimal_plan()))
    assert load_unsigned_plan(path)['contract']['name'] == 'QDayInvoicePayments'
    path.write_text('{"version":1,"version":1}')
    with pytest.raises(DeploymentPlanError):
        load_unsigned_plan(path)
    path.write_bytes(b'{' + b' ' * 70_000 + b'}')
    with pytest.raises(DeploymentPlanError):
        load_unsigned_plan(path)


def test_offline_planner_emits_valid_unsigned_plan_and_refuses_broadcast(tmp_path):
    import os
    env = {key: value for key, value in os.environ.items()
           if key not in {'AEVUM_PRIVATE_KEY', 'PRIVATE_KEY', 'MNEMONIC'}}
    result = subprocess.run(
        ['node', str(PLANNER)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    validated = validate_unsigned_plan(plan)
    assert validated['broadcast'] is False
    assert validated['network']['chain_id'] == 44005
    assert int(validated['gas']['recommended_gas_limit']) >= int(validated['gas']['estimated_create_gas'])
    artifact = ROOT / validated['contract']['artifact']
    assert artifact.is_file()
    body = json.loads(artifact.read_text())
    assert body['broadcast'] is False
    assert body['runtime_sha256'] == validated['contract']['runtime_sha256']

    denied = subprocess.run(
        ['node', str(PLANNER), '--broadcast'],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert denied.returncode != 0
    assert 'Broadcast/deploy flags are refused' in denied.stderr
