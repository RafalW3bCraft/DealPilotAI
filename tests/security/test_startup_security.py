"""Failure to install required web security must prevent serving requests."""
from types import SimpleNamespace

import pytest

from web_dashboard_clean import create_app


def test_web_security_initialization_failure_stops_startup(monkeypatch):
    def broken_security(app):
        raise RuntimeError('Security initialization failed')
    monkeypatch.setattr('web.auth.apply_security', broken_security)
    config = SimpleNamespace(FLASK_SECRET_KEY='isolated-test-secret-for-startup',
                             PREFERRED_URL_SCHEME='https')
    with pytest.raises(RuntimeError, match='Security initialization failed'):
        create_app(config)
