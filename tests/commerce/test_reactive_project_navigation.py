"""Availability comes from installed routes, never a query-string claim."""
from tests.commerce.test_platform_routes import platform  # noqa: F401


def test_inactive_priceguard_is_explained_without_dead_workspace_link(platform):
    app, _ = platform
    response = app.test_client().get('/integrations?reactive_workspace_available=true')
    assert response.status_code == 200
    assert 'Reactive PriceGuard' in response.text
    assert 'not activated' in response.text
    assert 'href="/workspace/reactive"' not in response.text
    assert response.headers['Cache-Control'] == 'no-store'


def test_main_factory_calls_explicit_registration_before_background_start(monkeypatch, tmp_path):
    from tests.commerce.test_web_routes import _env
    from config import Config
    from web_dashboard_clean import create_app, AsyncDataManager
    import web.reactive_workspace as workspace
    _env(monkeypatch, tmp_path)
    config = Config()
    # Injected configuration tests factory wiring only. The real registration
    # separately validates prerequisites and rejects this incomplete app.
    config.ENABLE_REACTIVE_WORKSPACE = True
    calls = []
    def reject(app, received):
        assert received is config
        calls.append('registration')
        raise ValueError('Reactive workspace prerequisites unavailable')
    monkeypatch.setattr(workspace, 'configure_reactive_workspace', reject)
    monkeypatch.setattr(AsyncDataManager, 'start', lambda self: calls.append('background'))
    try:
        create_app(config)
    except ValueError:
        pass
    assert calls == ['registration']
