"""Main-app activation must not imply migrations, inference or wallet authority."""
from types import SimpleNamespace

from flask import Flask
import pytest

from config import Config


def test_reactive_workspace_is_disabled_by_default(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'true')
    monkeypatch.delenv('ENABLE_REACTIVE_WORKSPACE', raising=False)
    assert Config().ENABLE_REACTIVE_WORKSPACE is False


def test_reactive_activation_requires_verified_platform_before_database(monkeypatch):
    monkeypatch.setenv('DEMO_MODE', 'true')
    monkeypatch.setenv('ENABLE_REACTIVE_WORKSPACE', 'true')
    with pytest.raises(RuntimeError, match='Reactive workspace'):
        Config()


def test_disabled_registration_does_not_construct_any_store(monkeypatch):
    from web import reactive_workspace as module
    monkeypatch.setattr(module, 'ReactiveOperations', lambda *a, **k: pytest.fail('Unexpected DB access'))
    module.configure_reactive_workspace(Flask(__name__), SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=False))


@pytest.mark.parametrize('missing', ['merchant_directory', 'shopper_sessions'])
def test_activation_rejects_incomplete_app_before_storage(monkeypatch, missing):
    from web import reactive_workspace as module
    app = Flask(__name__)
    app.extensions.update(merchant_directory=object(), shopper_sessions=object())
    app.extensions.pop(missing)
    monkeypatch.setattr(module, 'ReactiveOperations', lambda *a, **k: pytest.fail('Unexpected DB access'))
    config = SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False)
    with pytest.raises(ValueError, match='Reactive workspace'):
        module.configure_reactive_workspace(app, config)
    assert 'reactive_workspace' not in app.blueprints


@pytest.mark.parametrize('field', ['ENABLE_PLATFORM', 'ENABLE_SHOPPER_ACCOUNTS', 'PLATFORM_SCHEMA_MANAGED'])
def test_activation_rechecks_configuration_even_for_injected_config(field):
    from web.reactive_workspace import configure_reactive_workspace
    app = Flask(__name__)
    app.extensions.update(merchant_directory=object(), shopper_sessions=object())
    config = SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False)
    setattr(config, field, False)
    with pytest.raises(ValueError, match='Reactive workspace'):
        configure_reactive_workspace(app, config)


def test_registration_uses_restricted_role_and_verifies_foreground_before_routes(monkeypatch):
    from web import reactive_workspace as module
    import commerce.reactive_foreground_store as foreground
    app = Flask(__name__)
    directory = object()
    history = SimpleNamespace(close=lambda: None)
    app.extensions.update(merchant_directory=directory, shopper_sessions=object())
    calls = []
    operations = object()
    def construct(value, *, require_restricted_role):
        assert value is history and require_restricted_role is True
        calls.append('restricted-store')
        return operations
    monkeypatch.setattr(module, 'ReactiveOperations', construct)
    monkeypatch.setattr(module, 'MerchantDirectory', lambda *a, **k: history)
    monkeypatch.setattr(module, '_database_scope', lambda value: ('same-db', 'same-schema'))
    monkeypatch.setattr(foreground, 'ForegroundStore', lambda value: calls.append('foreground-schema'))
    monkeypatch.setattr(module, 'register_reactive_workspace', lambda *args: calls.append('read-only-routes'))
    config = SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False,
        REACTIVE_HISTORY_DATABASE_URL='postgresql://scoped@127.0.0.1/dealpilot_test',
        REACTIVE_SAMPLE_PROFILE=True)
    module.configure_reactive_workspace(app, config)
    assert calls == ['restricted-store', 'foreground-schema', 'read-only-routes']


def test_schema_failure_never_registers_routes(monkeypatch):
    from web import reactive_workspace as module
    import commerce.reactive_foreground_store as foreground
    app = Flask(__name__)
    app.extensions.update(merchant_directory=object(), shopper_sessions=object())
    history = SimpleNamespace(close=lambda: None)
    monkeypatch.setattr(module, 'MerchantDirectory', lambda *a, **k: history)
    monkeypatch.setattr(module, '_database_scope', lambda value: ('same-db', 'same-schema'))
    monkeypatch.setattr(module, 'ReactiveOperations', lambda *a, **k: object())
    def unavailable(_):
        raise RuntimeError('Apply explicit migration first')
    monkeypatch.setattr(foreground, 'ForegroundStore', unavailable)
    monkeypatch.setattr(module, 'register_reactive_workspace', lambda *a: pytest.fail('Must fail before routes'))
    config = SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False,
        REACTIVE_HISTORY_DATABASE_URL='postgresql://scoped@127.0.0.1/dealpilot_test')
    with pytest.raises(RuntimeError, match='explicit migration'):
        module.configure_reactive_workspace(app, config)
    assert 'reactive_history_directory' not in app.extensions


def test_mismatched_history_database_is_rejected_and_closed(monkeypatch):
    from web import reactive_workspace as module
    app = Flask(__name__)
    platform_directory = object()
    closed = []
    history = SimpleNamespace(close=lambda: closed.append(True))
    app.extensions.update(merchant_directory=platform_directory, shopper_sessions=object())
    monkeypatch.setattr(module, 'MerchantDirectory', lambda *a, **k: history)
    monkeypatch.setattr(module, '_database_scope', lambda value: ('db', 'main' if value is platform_directory else 'other'))
    monkeypatch.setattr(module, 'ReactiveOperations', lambda *a, **k: pytest.fail('Must reject before operations'))
    config = SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False,
        REACTIVE_HISTORY_DATABASE_URL='postgresql://scoped@127.0.0.1/dealpilot_test')
    with pytest.raises(ValueError, match='same database'):
        module.configure_reactive_workspace(app, config)
    assert closed == [True] and 'reactive_workspace' not in app.blueprints


def test_sample_profile_overrides_ambient_hosted_activation():
    from commerce.reactive_sample import profile_environment
    from tests.security.test_reactive_sample_profile import configured
    values = configured()
    values['ENABLE_REACTIVE_WORKSPACE'] = 'true'
    assert profile_environment(values, port=5080)['ENABLE_REACTIVE_WORKSPACE'] == 'false'


@pytest.mark.parametrize('host', [None, '', 'host-a,host-b', ('host-a', 'host-b')])
def test_database_binding_rejects_implicit_or_multiple_hosts_before_connect(host):
    from web.reactive_workspace import _database_scope
    directory = SimpleNamespace(engine=SimpleNamespace(
        dialect=SimpleNamespace(name='postgresql'), url=SimpleNamespace(host=host, query={}),
        connect=lambda: pytest.fail('Must not connect to an unbound host')))
    with pytest.raises(ValueError, match='single PostgreSQL host'):
        _database_scope(directory)


def test_repeated_activation_never_replaces_retained_history_connection(monkeypatch):
    from web import reactive_workspace as module
    app = Flask(__name__)
    existing = object()
    app.extensions['reactive_history_directory'] = existing
    monkeypatch.setattr(module, 'MerchantDirectory', lambda *a, **k: pytest.fail('Must not open another connection'))
    with pytest.raises(ValueError, match='already registered'):
        module.configure_reactive_workspace(app, SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True))
    assert app.extensions['reactive_history_directory'] is existing


@pytest.mark.parametrize('url', ['', 'sqlite:///commerce.db', None])
def test_history_connection_has_no_implicit_platform_credential_fallback(url):
    from web.reactive_workspace import configure_reactive_workspace
    app = Flask(__name__)
    app.extensions.update(merchant_directory=object(), shopper_sessions=object())
    config = SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False,
        REACTIVE_HISTORY_DATABASE_URL=url)
    with pytest.raises(ValueError, match='explicit PostgreSQL history'):
        configure_reactive_workspace(app, config)
