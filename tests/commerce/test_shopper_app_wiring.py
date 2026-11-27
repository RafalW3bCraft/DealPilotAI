"""Shopper accounts are opt-in and unavailable in non-demo configurations."""
import pytest

from tests.commerce.test_web_routes import _make_app


def test_default_configuration_has_no_shopper_routes(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, ENABLE_SHOPPER_ACCOUNTS='false')
    assert app.test_client().get('/shopper/account').status_code == 404


def test_opt_in_demo_registers_shopper_page_and_session_routes(monkeypatch, tmp_path):
    app = _make_app(monkeypatch, tmp_path, ENABLE_SHOPPER_ACCOUNTS='true',
                    FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-test-key',
                    FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app')
    try:
        assert app.test_client().get('/shopper/account').status_code == 200
        assert app.test_client().get('/api/shopper/session').status_code == 401
    finally:
        app.extensions['shopper_runtime'].close()


def test_opt_in_rejects_incomplete_or_non_demo_configuration(monkeypatch, tmp_path):
    with pytest.raises(RuntimeError):
        _make_app(monkeypatch, tmp_path, ENABLE_SHOPPER_ACCOUNTS='true', FIREBASE_PROJECT_ID='')
    with pytest.raises(RuntimeError):
        _make_app(monkeypatch, tmp_path, ENABLE_SHOPPER_ACCOUNTS='true', DEMO_MODE='false',
                  FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-test-key',
                  FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app')


def test_hosted_accounts_require_explicit_activation_managed_schema_and_https(monkeypatch, tmp_path):
    from tests.commerce.test_web_routes import _env
    from config import Config
    settings = dict(ENABLE_SHOPPER_ACCOUNTS='true', ENABLE_PLATFORM='true',
        ENABLE_PUBLIC_ACCOUNTS='true', PLATFORM_SCHEMA_MANAGED='true', DEMO_MODE='false',
        COMMERCE_DATABASE_URL='postgresql://example.invalid/staging',
        FIREBASE_PROJECT_ID='test-project', FIREBASE_API_KEY='public-key',
        FIREBASE_AUTH_DOMAIN='test-project.firebaseapp.com', FIREBASE_APP_ID='test-app',
        PREFERRED_URL_SCHEME='https', APP_BASE_URL='https://example.org',
        AI_PROVIDER='featherless', FEATHERLESS_API_KEY='synthetic-test-key')
    _env(monkeypatch, tmp_path, **settings)
    assert Config().ENABLE_PLATFORM is True
    for key, bad in [('ENABLE_PUBLIC_ACCOUNTS', 'false'), ('PLATFORM_SCHEMA_MANAGED', 'false'),
                     ('PREFERRED_URL_SCHEME', 'http'), ('COMMERCE_DATABASE_URL', 'sqlite:///local.db')]:
        with monkeypatch.context() as changed:
            changed.setenv(key, bad)
            with pytest.raises(RuntimeError):
                Config()
