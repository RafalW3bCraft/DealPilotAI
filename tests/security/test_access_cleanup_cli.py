"""Maintenance CLI is explicit, bounded and credential-safe; local DB only."""
import json
import sys

import pytest

from commerce.browser_sessions import browser_sessions
from commerce.platform_migrations import migrate_platform
from commerce.storage import CommerceStorage
from scripts.platform_admin import main
from tests.commerce.test_access_cleanup import seed, count


def test_cli_dry_run_then_apply_with_managed_local_database(tmp_path, monkeypatch, capsys):
    url = f'sqlite:///{tmp_path}/managed.sqlite'
    core = CommerceStorage(url)
    try:
        migrate_platform(url)
        seed(core.engine)
        monkeypatch.setenv('COMMERCE_DATABASE_URL', url)
        monkeypatch.setattr(sys, 'argv', ['platform_admin.py', 'cleanup-expired', '--batch-size', '2'])
        main()
        report = json.loads(capsys.readouterr().out)
        assert report['applied'] is False and report['browser_sessions'] == 2
        assert count(core.engine, browser_sessions) == 7
        monkeypatch.setattr(sys, 'argv', [*sys.argv, '--apply'])
        main()
        report = json.loads(capsys.readouterr().out)
        assert report['applied'] is True and report['browser_sessions'] == 2
        assert count(core.engine, browser_sessions) == 5
    finally:
        core.engine.dispose()


def test_cli_requires_explicit_database_and_does_not_auto_load_env(monkeypatch, capsys):
    monkeypatch.delenv('COMMERCE_DATABASE_URL', raising=False)
    monkeypatch.setattr(sys, 'argv', ['platform_admin.py', 'cleanup-expired', '--apply'])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert 'Set COMMERCE_DATABASE_URL explicitly' in capsys.readouterr().err


def test_schema_or_connection_failure_has_no_raw_credential_error(monkeypatch, capsys):
    monkeypatch.setenv('COMMERCE_DATABASE_URL', 'unsupported://user:not-a-credential@invalid/db')
    monkeypatch.setattr(sys, 'argv', ['platform_admin.py', 'cleanup-expired', '--apply'])
    with pytest.raises(SystemExit) as error:
        main()
    assert str(error.value) == 'Access cleanup did not complete; check private policy/database configuration.'
    assert 'not-a-credential' not in str(error.value) + capsys.readouterr().err
