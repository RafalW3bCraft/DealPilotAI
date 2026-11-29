"""Synthetic CLI responses only; no credentials or provider requests."""
import pytest

from scripts import flagsmith_experiment_admin as module


@pytest.mark.parametrize('payload,error,expected', [
    (None, None, 'payload available: False provider error present: False'),
    ({'metrics': []}, None, 'payload available: True provider error present: False'),
    (None, '2026-11-29T08:00:00Z', 'payload available: False provider error present: True'),
])
def test_result_status_uses_api_envelope(monkeypatch, capsys, payload, error, expected):
    result = {'results': {'payload': payload, 'last_error_at': error}}
    saved = []
    admin = module.Admin.__new__(module.Admin)
    monkeypatch.setattr(module.bootstrap, 'read_private', lambda _: {'experiment_id': 1})
    monkeypatch.setattr(module.bootstrap, 'write_private', lambda path, value: saved.append(value))
    admin.api = lambda method, path: result
    admin.read_results()
    assert saved == [result]
    assert expected in capsys.readouterr().out


def test_unknown_results_schema_fails_clearly_and_preserves_raw_response(monkeypatch):
    result = {'unexpected': 'schema'}
    saved = []
    admin = module.Admin.__new__(module.Admin)
    monkeypatch.setattr(module.bootstrap, 'read_private', lambda _: {'experiment_id': 1})
    monkeypatch.setattr(module.bootstrap, 'write_private', lambda path, value: saved.append(value))
    admin.api = lambda method, path: result
    with pytest.raises(ValueError, match='results envelope'):
        admin.read_results()
    assert saved == [result]
