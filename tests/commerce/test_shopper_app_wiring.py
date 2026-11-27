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
