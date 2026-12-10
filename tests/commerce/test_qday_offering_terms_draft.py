"""Reviewable QDay offering draft must match catalog SKU; router stays undeployed."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from integrations.aevum.config import AEVUM_CHAIN_ID, TUSD8, TUSD8_DECIMALS
from integrations.aevum.deployment_plan import offering_path_gate, require_distinct_merchant_recipient
from integrations.aevum.checkout_config import read_checkout_manifest

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / 'docs/hackathon-mania/submissions/qday/checkout_manifest.draft.json'
CATALOG = ROOT / 'config/merchant_catalog.json'
BUYER = '0x8C885F09623149d94771F79a9bc3E316a8b5889C'
MERCHANT = '0xacA92E438df0B2401fF60dA7E4337B687a2435DA'


@pytest.fixture(scope='module')
def draft():
    return json.loads(DRAFT.read_text())


def test_draft_selects_existing_physical_catalog_sku_with_stock(draft):
    products = {item['sku']: item for item in json.loads(CATALOG.read_text())['products']}
    sku = draft['offering']['sku']
    assert sku == 'DP-PLANT-008'
    item = products[sku]
    assert item['active'] is True
    assert item['source'] == 'MERCHANT'
    assert item['stock'] == draft['offering']['catalog_stock'] == 100
    assert item['version'] == draft['offering']['product_version'] == 1
    assert draft['offering']['offering_type'] == 'physical'
    assert float(item['price']) == pytest.approx(float(draft['offering']['catalog_usd_price']))


def test_draft_token_price_is_one_tusd8_atomic_and_fits_buyer_balance(draft):
    assert draft['token_price']['human_tusd8'] == '1'
    assert draft['token_price']['unit_amount_atomic'] == 1_000_000
    assert draft['token_price']['decimals'] == TUSD8_DECIMALS == 6
    assert draft['token_price']['asset_contract_address'].lower() == TUSD8.lower()
    assert draft['token_price']['test_tokens_only'] is True
    assert draft['token_price']['unit_amount_atomic'] < 5_000_000


def test_draft_merchant_is_explicit_demo_and_path_is_physical(draft):
    assert 'TESTNET DEMO' in draft['demo_merchant']['display_name']
    assert 'not a real registered company' in draft['demo_merchant']['claim'].lower()
    assert draft['demo_merchant']['organization_id'] == '940d95b3-8234-4d68-a907-5eafb5148975'
    assert offering_path_gate(physical_item_confirmed=True, digital_kit_selected=False,
                              digital_payment_support_reviewed=False) == 'physical_goods_qday_adapter'


def test_draft_has_operator_recipient_but_router_still_placeholder(draft):
    assert draft['status'] == 'REVIEWABLE_DRAFT_NOT_ACTIVATABLE'
    assert draft['broadcast'] is False
    assert draft['public_checkout_enabled'] is False
    recipient = draft['parties']['merchant_recipient_public_address']
    router = draft['parties']['router_contract_address']
    assert recipient.lower() == MERCHANT.lower()
    assert router == 'ROUTER_CONTRACT_ADDRESS_AFTER_DEPLOY'
    assert draft['parties']['buyer_public_address'].lower() == BUYER.lower()
    assert require_distinct_merchant_recipient(buyer=BUYER, merchant=recipient) == MERCHANT.lower()
    assert draft['activation_manifest_shape_when_complete']['merchant_terms'][
        '940d95b3-8234-4d68-a907-5eafb5148975']['DP-PLANT-008']['recipient'].lower() == MERCHANT.lower()


def test_draft_activation_shape_is_not_loadable_until_router_filled(draft, tmp_path):
    shape = draft['activation_manifest_shape_when_complete']
    assert shape['chain_id'] == AEVUM_CHAIN_ID
    assert shape['policy']['min_confirmations'] >= 12
    assert shape['policy']['runtime_sha256'] == 'd3bcfebeeb9925c263cb4b24da742513113bc0caa10e3cfe84c92599a5efa864'
    assert shape['policy']['token_runtime_sha256'] == '631d41fff4e5478a8f19ecdbbb60bd8bf3ed344ba21c85a1f1ee539cfcb8b3b8'
    path = tmp_path / 'manifest.json'
    path.write_text(json.dumps(shape))
    with pytest.raises(RuntimeError, match='activation refused'):
        read_checkout_manifest(path)


def test_recipient_must_differ_from_buyer_and_must_not_be_router():
    router = '0x' + 'cd' * 20
    assert require_distinct_merchant_recipient(buyer=BUYER, merchant=MERCHANT, router=router) == MERCHANT.lower()
    with pytest.raises(Exception):
        require_distinct_merchant_recipient(buyer=BUYER, merchant=BUYER)
    with pytest.raises(Exception):
        require_distinct_merchant_recipient(buyer=BUYER, merchant=MERCHANT, router=MERCHANT)
