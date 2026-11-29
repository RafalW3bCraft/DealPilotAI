"""Staging must never activate the offline demo's open dashboard routes."""
import runpy
import sys
import types

import pytest
from flask import Flask, session


@pytest.mark.parametrize("value", ["true", "TRUE", "1", "yes"])
def test_staging_rejects_demo_mode(monkeypatch, value):
    config_module = types.ModuleType("config")
    config_module.Config = lambda: object()
    dashboard_module = types.ModuleType("web_dashboard_clean")
    dashboard_module.create_app = lambda config: object()
    monkeypatch.setitem(sys.modules, "config", config_module)
    monkeypatch.setitem(sys.modules, "web_dashboard_clean", dashboard_module)
    monkeypatch.setenv("DEMO_MODE", value)
    monkeypatch.setenv("COMMERCE_DATABASE_URL", "postgresql://example.invalid/staging")
    monkeypatch.setenv("PAYPAL_ENV", "sandbox")
    monkeypatch.setenv("ENABLE_TELEGRAPH", "false")
    monkeypatch.setenv("ENABLE_CMC", "false")
    with pytest.raises(RuntimeError, match="Staging forbids DEMO_MODE"):
        runpy.run_module("deployment.staging_wsgi")


def test_staging_accepts_non_demo_with_postgres(monkeypatch):
    marker = Flask(__name__)
    config_module = types.ModuleType("config")
    config_module.Config = lambda: object()
    dashboard_module = types.ModuleType("web_dashboard_clean")
    dashboard_module.create_app = lambda config: marker
    monkeypatch.setitem(sys.modules, "config", config_module)
    monkeypatch.setitem(sys.modules, "web_dashboard_clean", dashboard_module)
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("COMMERCE_DATABASE_URL", "postgresql://example.invalid/staging")
    monkeypatch.setenv("PAYPAL_ENV", "sandbox")
    monkeypatch.setenv("ENABLE_TELEGRAPH", "false")
    monkeypatch.setenv("ENABLE_CMC", "false")
    assert runpy.run_module("deployment.staging_wsgi")["app"] is marker


def test_staging_session_survives_firebase_hosting_cookie_filter(monkeypatch):
    app = Flask(__name__)
    app.secret_key = 'test-only-secret'

    @app.get('/counter')
    def counter():
        session['count'] = session.get('count', 0) + 1
        return str(session['count'])

    config_module = types.ModuleType('config')
    config_module.Config = lambda: object()
    dashboard_module = types.ModuleType('web_dashboard_clean')
    dashboard_module.create_app = lambda config: app
    monkeypatch.setitem(sys.modules, 'config', config_module)
    monkeypatch.setitem(sys.modules, 'web_dashboard_clean', dashboard_module)
    monkeypatch.setenv('DEMO_MODE', 'false')
    monkeypatch.setenv('COMMERCE_DATABASE_URL', 'postgresql://example.invalid/staging')
    monkeypatch.setenv('PAYPAL_ENV', 'sandbox')
    monkeypatch.setenv('ENABLE_TELEGRAPH', 'false')
    monkeypatch.setenv('ENABLE_CMC', 'false')
    runpy.run_module('deployment.staging_wsgi')
    with app.test_client() as client:
        assert client.get('/counter').text == '1'
        # Firebase Hosting forwards only this specially named cookie.
        cookie = client.get_cookie('__session')
        assert cookie is not None
        assert client.get('/counter').text == '2'
