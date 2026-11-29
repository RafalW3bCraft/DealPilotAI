"""Synthetic bootstrap regressions; never read real credentials or call an API."""
import importlib.util
import io
from pathlib import Path
from urllib.error import HTTPError

import pytest


@pytest.fixture
def helper(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        'flagsmith_bootstrap_synthetic_review', Path(__file__).with_name('bootstrap.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    private = tmp_path / 'private'
    private.mkdir(mode=0o700)
    for name, value in {'ROOT': tmp_path, 'PRIVATE': private,
                        'ADMIN': private / 'admin.json', 'HANDOFF': private / 'handoff.json',
                        'CLI': private / 'cli.json'}.items():
        monkeypatch.setattr(module, name, value)
    (tmp_path / '.env').write_text('# Synthetic only\n\ninvalid-line\nLOCAL_SECRET=synthetic-env-secret\n')
    module.write_private(module.ADMIN, {'email': 'admin@example.com',
        'password': 'synthetic-admin-password', 'first_name': 'Admin', 'last_name': 'User',
        'key': 'synthetic-admin-token'})
    module.write_private(module.HANDOFF, {'organization_id': 1, 'environments': [
        {'id': 1, 'name': 'Development', 'api_key': 'synthetic-environment-key', 'project': 1}]})
    records = []
    monkeypatch.setattr(module, 'evidence', lambda stage, **result: records.append((stage, result)))
    module.synthetic_records = records
    return module


def test_existing_stale_admin_token_never_records_verification(helper, monkeypatch):
    calls = []
    def api(method, path, *args, **kwargs):
        calls.append((method, path))
        if path == '/version/':
            return {'self_hosted_data': {'has_users': True}}
        assert path == '/api/v1/auth/users/me/'
        raise RuntimeError('Synthetic rejected token')
    monkeypatch.setattr(helper, 'api', api)
    with pytest.raises(RuntimeError, match='Synthetic rejected token'):
        helper.admin()
    assert calls == [('GET', '/version/'), ('GET', '/api/v1/auth/users/me/')]
    assert not helper.synthetic_records


@pytest.mark.parametrize('profile', [
    {'email': 'someone-else@example.com', 'is_superuser': True},
    {'email': 'admin@example.com', 'is_superuser': False},
    {'email': 'admin@example.com', 'is_superuser': 'true'},
])
def test_existing_account_requires_exact_administrator(helper, monkeypatch, profile):
    def api(method, path, *args, **kwargs):
        assert method == 'GET'
        return {'self_hosted_data': {'has_users': True}} if path == '/version/' else profile
    monkeypatch.setattr(helper, 'api', api)
    with pytest.raises(ValueError, match='expected administrator'):
        helper.admin()
    assert not helper.synthetic_records


@pytest.mark.parametrize('already_exists', [False, True])
def test_new_and_existing_admin_are_authenticated_before_evidence(helper, monkeypatch, already_exists):
    calls = []
    def api(method, path, body=None, token=None):
        calls.append((method, path))
        if path == '/version/':
            return {'self_hosted_data': {'has_users': already_exists}}
        if method == 'POST':
            assert path == '/api/v1/auth/users/'
            assert helper.read_private(helper.ADMIN)['password'] == body['password']
            assert body['superuser'] is True
            return {'key': 'synthetic-issued-token'}
        assert path == '/api/v1/auth/users/me/'
        assert token == ('synthetic-admin-token' if already_exists else 'synthetic-issued-token')
        return {'email': 'admin@example.com', 'is_superuser': True}
    monkeypatch.setattr(helper, 'api', api)
    helper.admin()
    assert calls[-1] == ('GET', '/api/v1/auth/users/me/')
    assert len(helper.synthetic_records) == 1
    assert helper.synthetic_records[0][0] == 'admin'
    assert helper.ADMIN.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize('warehouse', [
    {'status': 'connected', 'warehouse_type': 'snowflake', 'config': {'source': 'external'}},
    {'status': 'connected', 'warehouse_type': 'postgres', 'config': {'source': 'external'}},
    {'status': 'connected', 'warehouse_type': 'postgres', 'config': {}},
    {'status': 'disconnected', 'warehouse_type': 'postgres', 'config': {'source': 'flagsmith_database'}},
    {'status': 'connected', 'warehouse_type': 'postgres',
     'config': {'source': 'flagsmith_database', 'host': 'external.example.invalid'}},
])
def test_existing_warehouse_must_be_exact_connected_builtin_source(helper, monkeypatch, warehouse):
    def api(method, path, *args, **kwargs):
        assert method == 'GET'  # An unexpected connection must never be replaced.
        return {'experimentation_enabled': True} if path == '/version/' else [warehouse]
    monkeypatch.setattr(helper, 'api', api)
    with pytest.raises(ValueError, match='built-in PostgreSQL'):
        helper.warehouses()
    assert not helper.synthetic_records


def test_existing_builtin_warehouse_is_checked_without_recreation(helper, monkeypatch):
    def api(method, path, *args, **kwargs):
        assert method == 'GET'
        return {'experimentation_enabled': True} if path == '/version/' else [
            {'status': 'connected', 'warehouse_type': 'postgres', 'config': {'source': 'flagsmith_database'}}]
    monkeypatch.setattr(helper, 'api', api)
    helper.warehouses()
    assert helper.synthetic_records == [('warehouse', {'environment': 'Development', 'status': 'connected'})]


def test_http_failure_withholds_raw_body_and_redacts_private_path(helper, monkeypatch):
    class UnreadableBody(io.BytesIO):
        def read(self, *args, **kwargs):
            raise AssertionError('Error response bodies must not be read for logging')
    body = UnreadableBody(b'synthetic-newly-issued-secret-not-in-any-file')
    path = '/api/v1/environments/synthetic-environment-key/warehouse-connections/'
    calls = []
    class Opener:
        def open(self, request, timeout):
            calls.append(request)
            raise HTTPError(helper.BASE + path, 400, 'Synthetic failure', {}, body)
    def build(*handlers):
        assert handlers[0].proxies == {}
        assert isinstance(handlers[1], helper.NoRedirects)
        return Opener()
    monkeypatch.setattr(helper, 'build_opener', build)
    with pytest.raises(RuntimeError) as error:
        helper.api('GET', path, token='synthetic-admin-token')
    message = str(error.value)
    assert 'HTTP 400' in message
    assert 'synthetic-environment-key' not in message
    assert 'synthetic-newly-issued-secret' not in message
    assert len(calls) == 1
    assert body.closed


def test_private_file_mode_and_comment_tolerant_redaction(helper):
    assert helper.read_private(helper.ADMIN)['email'] == 'admin@example.com'
    assert helper.redact('synthetic-admin-token synthetic-env-secret') == '[REDACTED] [REDACTED]'
    helper.ADMIN.chmod(0o644)
    with pytest.raises(ValueError, match='mode0600'):
        helper.read_private(helper.ADMIN)


def test_redirect_handler_never_follows_a_new_origin(helper):
    assert helper.NoRedirects().redirect_request(None, None, 302, '', {}, 'https://external.invalid') is None


def test_export_saved_cli_key_is_private_without_remote_calls(helper, monkeypatch):
    helper.write_private(helper.CLI, {'key': "synthetic-cli-key-with'quote", 'organization_id': 1})
    monkeypatch.setattr(helper, 'api', lambda *a, **kw: pytest.fail('Export must not create remote keys'))
    helper.export_cli()
    target = helper.ROOT / 'flagsmith.env'
    assert target.stat().st_mode & 0o777 == 0o600
    import shlex
    lines = target.read_text().splitlines()
    assert lines[0] == 'export FLAGSMITH_API_URL=http://localhost:8000'
    assert shlex.split(lines[1])[1] == "FLAGSMITH_API_KEY_localhost_8000=synthetic-cli-key-with'quote"
    assert helper.read_private(helper.CLI)['key'] == "synthetic-cli-key-with'quote"
    with pytest.raises(ValueError, match='already exists'):
        helper.export_cli()
    assert target.read_text().splitlines() == lines


def test_export_refuses_wrong_organization_and_symlink(helper):
    helper.write_private(helper.CLI, {'key': 'synthetic-cli-token', 'organization_id': 2})
    with pytest.raises(ValueError, match='organization'):
        helper.export_cli()
    assert not (helper.ROOT / 'flagsmith.env').exists()
    helper.write_private(helper.CLI, {'key': 'synthetic-cli-token', 'organization_id': 1})
    target = helper.ROOT / 'flagsmith.env'
    destination = helper.ROOT / 'untouched'
    destination.write_text('preserve')
    target.symlink_to(destination)
    with pytest.raises(ValueError, match='already exists'):
        helper.export_cli()
    assert destination.read_text() == 'preserve'
