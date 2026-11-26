"""Staging must never activate the offline demo's open dashboard routes."""
import runpy
import sys
import types

import pytest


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
    marker = object()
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
