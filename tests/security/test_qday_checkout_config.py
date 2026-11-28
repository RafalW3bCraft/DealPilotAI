"""Operator manifest parsing never authorizes or sends a transaction."""
from copy import deepcopy
import json

import pytest

from integrations.aevum.checkout_config import read_checkout_manifest
from integrations.aevum.config import TUSD8
from config import Config
from tests.test_tenant_payment_config import settings


def manifest():
    return dict(version=1, chain_id=44005, asset_contract_address=TUSD8,
        policy=dict(router='0x'+'44'*20, runtime_sha256='ab'*32,
                    token_runtime_sha256='cd'*32, min_confirmations=12),
        merchant_terms={'11111111-2222-3333-4444-555555555555': {
            'SKU-1': dict(recipient='0x'+'22'*20, unit_amount=1_000_000, product_version=1)}})


def test_valid_manifest_preserves_integer_token_prices_and_explicit_merchant(tmp_path):
    path = tmp_path/'manifest.json'
    path.write_text(json.dumps(manifest()))
    policy, terms = read_checkout_manifest(path)
    assert policy.min_confirmations == 12
    assert terms['11111111-2222-3333-4444-555555555555']['SKU-1'].unit_amount == 1_000_000


@pytest.mark.parametrize('change', ['extra', 'mainnet', 'boolean-chain', 'asset', 'floor', 'missing-policy',
    'empty-merchants', 'bad-org', 'bad-sku', 'boolean-price', 'float-price', 'negative-price', 'extra-term', 'bad-version'])
def test_invalid_manifest_fails_closed_without_exposing_its_values(tmp_path, change):
    value = deepcopy(manifest())
    terms = value['merchant_terms']['11111111-2222-3333-4444-555555555555']['SKU-1']
    if change == 'extra': value['secret'] = 'do-not-print-this'
    elif change == 'mainnet': value['chain_id'] = 1
    elif change == 'boolean-chain': value['chain_id'] = True
    elif change == 'asset': value['asset_contract_address'] = '0x'+'33'*20
    elif change == 'floor': value['policy']['min_confirmations'] = 1
    elif change == 'missing-policy': value['policy'].pop('router')
    elif change == 'empty-merchants': value['merchant_terms'] = {}
    elif change == 'bad-org': value['merchant_terms'] = {'not-a-merchant': {'SKU-1': terms}}
    elif change == 'bad-sku': value['merchant_terms'] = {'11111111-2222-3333-4444-555555555555': {'<script>': terms}}
    elif change == 'boolean-price': terms['unit_amount'] = True
    elif change == 'float-price': terms['unit_amount'] = 1.0
    elif change == 'negative-price': terms['unit_amount'] = -1
    elif change == 'extra-term': terms['private_key'] = 'do-not-print-this'
    else: terms['product_version'] = 0
    path = tmp_path/'manifest.json'
    path.write_text(json.dumps(value))
    with pytest.raises(RuntimeError, match='activation refused') as failure:
        read_checkout_manifest(path)
    assert failure.value.__cause__ is None
    assert 'do-not-print-this' not in str(failure.value)


@pytest.mark.parametrize('raw', ['{"version":1,"version":1}', 'x', '['*2000+']'*2000, ' '*65537])
def test_duplicate_malformed_nested_and_oversized_manifests_are_rejected(tmp_path, raw):
    path = tmp_path/'manifest.json'
    path.write_text(raw)
    with pytest.raises(RuntimeError): read_checkout_manifest(path)


def test_missing_manifest_is_not_a_default_activation(tmp_path):
    with pytest.raises(RuntimeError): read_checkout_manifest(tmp_path/'missing.json')


def test_explicit_qday_flag_does_not_enable_paypal_or_live_money(monkeypatch):
    settings(monkeypatch, ENABLE_TENANT_PAYPAL_SANDBOX='false', ENABLE_QDAY_TESTNET_CHECKOUT='true',
             QDAY_CHECKOUT_MANIFEST='/operator/approved.json', PAYPAL_CLIENT_ID='', PAYPAL_CLIENT_SECRET='')
    config = Config()
    assert config.ENABLE_QDAY_TESTNET_CHECKOUT and not config.ENABLE_TENANT_PAYPAL_SANDBOX
    assert not config.paypal_configured


@pytest.mark.parametrize('change', [dict(DEMO_MODE='true'), dict(ENABLE_MERCHANT_CHECKOUT='false'),
    dict(ENABLE_PLATFORM='false'), dict(ENABLE_SHOPPER_ACCOUNTS='false'),
    dict(PLATFORM_SCHEMA_MANAGED='false'), dict(APP_BASE_URL='http://127.0.0.1:5000'),
    dict(QDAY_CHECKOUT_MANIFEST='')])
def test_public_qday_activation_requires_each_explicit_boundary(monkeypatch, change):
    values = dict(ENABLE_TENANT_PAYPAL_SANDBOX='false', ENABLE_QDAY_TESTNET_CHECKOUT='true',
                  QDAY_CHECKOUT_MANIFEST='/operator/approved.json')
    values.update(change)
    settings(monkeypatch, **values)
    with pytest.raises(RuntimeError, match='QDay checkout requires'): Config()
