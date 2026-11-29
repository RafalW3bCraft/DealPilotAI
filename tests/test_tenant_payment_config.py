"""Payment enablement requires an explicit safe tenant sandbox configuration."""
import pytest

from config import Config


def settings(monkeypatch, **changes):
    defaults = dict(DEMO_MODE='false', FLASK_SECRET_KEY='isolated-config-secret-for-tests',
        ENABLE_PLATFORM='true', ENABLE_SHOPPER_ACCOUNTS='true', ENABLE_MERCHANT_ACCOUNTS='false',
        ENABLE_PUBLIC_ACCOUNTS='true', PLATFORM_SCHEMA_MANAGED='true',
        APP_BASE_URL='https://store.example.test', PREFERRED_URL_SCHEME='https',
        AI_PROVIDER='featherless', FEATHERLESS_API_KEY='nonsecret-test-value',
        FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-config-value',
        FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app',
        COMMERCE_DATABASE_URL='postgresql://example.invalid/unopened-test-db',
        PAYPAL_ENVIRONMENT='sandbox', PAYPAL_CLIENT_ID='nonsecret-client-id',
        PAYPAL_CLIENT_SECRET='nonsecret-client-value', ENABLE_TENANT_PAYPAL_SANDBOX='true',
        ENABLE_MERCHANT_CHECKOUT='true',
        TENANT_PAYPAL_ORGANIZATION_ID='8a92959a-4761-49ed-a106-327ac7b5b161',
        TENANT_PAYPAL_MERCHANT_ID='MERCHANT12345')
    defaults.update(changes)
    for name, value in defaults.items():
        monkeypatch.setenv(name, value)


def test_sandbox_credentials_do_not_implicitly_enable_tenant_payments(monkeypatch):
    settings(monkeypatch, ENABLE_TENANT_PAYPAL_SANDBOX='false')
    assert Config().ENABLE_TENANT_PAYPAL_SANDBOX is False


def test_explicit_sandbox_binding_can_be_validated_without_network_access(monkeypatch):
    settings(monkeypatch)
    config = Config()
    assert config.ENABLE_TENANT_PAYPAL_SANDBOX
    assert config.TENANT_PAYPAL_MERCHANT_ID == 'MERCHANT12345'


@pytest.mark.parametrize('change', [dict(DEMO_MODE='true'), dict(ENABLE_PLATFORM='false'),
    dict(ENABLE_MERCHANT_CHECKOUT='false'),
    dict(PAYPAL_CLIENT_ID=''), dict(PAYPAL_CLIENT_SECRET=''),
    dict(TENANT_PAYPAL_ORGANIZATION_ID='other'), dict(TENANT_PAYPAL_MERCHANT_ID=''),
    dict(TENANT_PAYPAL_MERCHANT_ID='https://attacker.test')])
def test_unsafe_sandbox_enablement_fails_closed(monkeypatch, change):
    settings(monkeypatch, **change)
    with pytest.raises(RuntimeError, match='Tenant sandbox checkout'):
        Config()
