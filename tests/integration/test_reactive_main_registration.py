"""Actual direct PostgreSQL role and shared-namespace checks; no RPC/model calls."""
from types import SimpleNamespace

import pytest

from commerce.reactive_foreground_store import migrate_foreground
from tests.commerce.test_platform_routes import platform, actor_client  # noqa: F401
from tests.integration.test_reactive_operations_postgres import operations, restricted_runtime  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


def config(url):
    return SimpleNamespace(ENABLE_REACTIVE_WORKSPACE=True, ENABLE_PLATFORM=True,
        ENABLE_SHOPPER_ACCOUNTS=True, PLATFORM_SCHEMA_MANAGED=True, DEMO_MODE=False,
        REACTIVE_HISTORY_DATABASE_URL=url)


def test_main_reader_uses_direct_restricted_connection_and_keeps_session_boundary(platform, operations, restricted_runtime):
    from web.reactive_workspace import configure_reactive_workspace
    app, _ = platform
    store = operations[0]
    runtime, role, _ = restricted_runtime
    migrate_foreground(store.engine)
    schema = restricted_runtime[2]
    assert schema.startswith('holds_test_') and schema.replace('_', '').isalnum()
    with store.engine.begin() as conn:
        # Only generated task-owned role; no hosted database or schema changes.
        conn.exec_driver_sql(f'GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO {role}')
    app.extensions['merchant_directory'] = store.directory
    configure_reactive_workspace(app, config(runtime.engine.url.render_as_string(hide_password=False)))
    history = app.extensions['reactive_history_directory']
    try:
        assert history is not store.directory and history.engine.url.username == role
        assert app.extensions['reactive_workspace'].require_restricted_role is True
        assert app.test_client().get('/workspace/reactive').status_code == 302
        assert app.test_client().get('/api/workspace/reactive/unknown').status_code == 401
        assert actor_client(app, 'shopper').get('/workspace/reactive').status_code == 200
        page = app.test_client().get('/integrations').text
        assert 'href="/workspace/reactive"' in page
        assert 'Read-only history available' in page
        assert 'reactive_wallet' not in app.blueprints
    finally:
        history.close()


def test_main_reader_never_uses_owner_database_role(platform, operations):
    from web.reactive_workspace import configure_reactive_workspace
    app, _ = platform
    directory = operations[0].directory
    app.extensions['merchant_directory'] = directory
    with pytest.raises(PermissionError, match='Restricted'):
        configure_reactive_workspace(app, config(directory.engine.url.render_as_string(hide_password=False)))
    assert 'reactive_workspace' not in app.blueprints
    assert 'reactive_history_directory' not in app.extensions
