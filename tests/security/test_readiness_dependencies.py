"""Readiness must reflect enabled account and payment dependencies, never spend."""
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


def checks(**changes):
    defaults = dict(ENABLE_MERCHANT_CHECKOUT=False, ENABLE_PLATFORM=False, ENABLE_MERCHANT_ACCOUNTS=False,
                    ENABLE_SHOPPER_ACCOUNTS=False, ENABLE_TENANT_PAYPAL_SANDBOX=False,
                    ENABLE_QDAY_TESTNET_CHECKOUT=False, paypal_configured=False)
    return SimpleNamespace(**(defaults | changes))


def evaluate(config, storage=None, *, qday=None, paypal=None):
    return import_module('web.readiness').commerce_readiness(config, storage, qday=qday, paypal=paypal)


@pytest.mark.parametrize('feature', ['ENABLE_PLATFORM', 'ENABLE_SHOPPER_ACCOUNTS', 'ENABLE_MERCHANT_ACCOUNTS', 'ENABLE_MERCHANT_CHECKOUT'])
@pytest.mark.parametrize('failure', ['missing', 'false', 'exception'])
def test_required_database_failure_is_not_ready(feature, failure):
    storage = None if failure == 'missing' else Mock()
    if storage is not None:
        if failure == 'exception': storage.ready.side_effect = RuntimeError('secret connection details')
        else: storage.ready.return_value = False
    ready, report = evaluate(checks(**{feature: True}), storage)
    assert not ready and report['commerce_storage'] is False
    assert 'secret' not in str(report)


def test_accounts_without_payments_recover_when_storage_recovers():
    storage = Mock();storage.ready.side_effect = [False, True]
    config = checks(ENABLE_PLATFORM=True, ENABLE_SHOPPER_ACCOUNTS=True)
    assert evaluate(config, storage)[0] is False
    ready, report = evaluate(config, storage)
    assert ready and report['commerce_storage'] is True
    assert report['paypal_credentials_present'] is False


def test_offline_no_accounts_no_checkout_does_not_initialize_storage():
    storage = Mock()
    assert evaluate(checks(), storage)[0] is True
    storage.ready.assert_not_called()


def test_qday_only_does_not_require_or_call_paypal():
    storage = Mock();storage.ready.return_value = True
    qday = Mock()
    config = checks(ENABLE_PLATFORM=True, ENABLE_SHOPPER_ACCOUNTS=True,
                    ENABLE_MERCHANT_CHECKOUT=True, ENABLE_QDAY_TESTNET_CHECKOUT=True)
    ready, report = evaluate(config, storage, qday=qday)
    assert ready and report['qday_checkout'] is True
    assert report['paypal_credentials_present'] is False
    assert not qday.mock_calls


@pytest.mark.parametrize('change', [{}, {'ENABLE_QDAY_TESTNET_CHECKOUT': True},
                                   {'ENABLE_TENANT_PAYPAL_SANDBOX': True, 'paypal_configured': True}])
def test_enabled_platform_checkout_without_installed_rail_is_not_ready(change):
    storage = Mock();storage.ready.return_value = True
    config = checks(ENABLE_PLATFORM=True, ENABLE_MERCHANT_CHECKOUT=True, **change)
    ready, report = evaluate(config, storage)
    assert not ready and report['payment_rail_configured'] is False


@pytest.mark.parametrize('credential,gateway,expected', [(False, True, False), (True, False, False), (True, True, True)])
def test_tenant_paypal_needs_its_own_credentials_and_gateway(credential, gateway, expected):
    storage = Mock();storage.ready.return_value = True
    paypal = SimpleNamespace(gateway=Mock() if gateway else None)
    config = checks(ENABLE_PLATFORM=True, ENABLE_MERCHANT_CHECKOUT=True,
                    ENABLE_TENANT_PAYPAL_SANDBOX=True, paypal_configured=credential)
    assert evaluate(config, storage, paypal=paypal)[0] is expected
    if paypal.gateway is not None: assert not paypal.gateway.mock_calls


def test_one_healthy_rail_cannot_mask_an_enabled_broken_rail():
    storage = Mock();storage.ready.return_value = True
    config = checks(ENABLE_PLATFORM=True, ENABLE_MERCHANT_CHECKOUT=True,
                    ENABLE_QDAY_TESTNET_CHECKOUT=True, ENABLE_TENANT_PAYPAL_SANDBOX=True)
    assert evaluate(config, storage, qday=Mock())[0] is False


@pytest.mark.parametrize('credential', [False, True])
def test_legacy_checkout_keeps_its_paypal_requirement(credential):
    storage = Mock();storage.ready.return_value = True
    config = checks(ENABLE_MERCHANT_CHECKOUT=True, paypal_configured=credential)
    assert evaluate(config, storage)[0] is credential


def test_http_account_database_outage_and_recovery_without_payments(monkeypatch, tmp_path):
    from tests.commerce.test_web_routes import _make_app
    app = _make_app(monkeypatch, tmp_path, ENABLE_MERCHANT_CHECKOUT='false')
    config = app.extensions['dealpilot']['config']
    config.ENABLE_SHOPPER_ACCOUNTS = True
    storage = Mock();storage.ready.side_effect = [False, True]
    app.commerce_storage = storage
    with app.test_client() as client:
        failed = client.get('/api/ready')
        assert failed.status_code == 503 and failed.json['ready'] is False
        assert failed.json['checks']['commerce_storage'] is False
        recovered = client.get('/api/ready')
        assert recovered.status_code == 200 and recovered.json['ready'] is True


def test_http_qday_only_profile_is_ready_without_paypal(monkeypatch, tmp_path):
    from tests.commerce.test_web_routes import _make_app
    app = _make_app(monkeypatch, tmp_path)
    config = app.extensions['dealpilot']['config']
    config.ENABLE_PLATFORM = True
    config.ENABLE_QDAY_TESTNET_CHECKOUT = True
    app.extensions['qday_orders'] = Mock()
    with app.test_client() as client:
        result = client.get('/api/ready')
        assert result.status_code == 200 and result.json['ready'] is True
        assert result.json['checks']['qday_checkout'] is True
        assert result.json['checks']['paypal_credentials_present'] is False
