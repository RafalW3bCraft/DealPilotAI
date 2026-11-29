"""Manifest, transport and operator CLI checks; all RPC replies are synthetic."""
from dataclasses import asdict
import json
import os
from types import SimpleNamespace

import pytest

pytest.importorskip('eth_hash.auto', reason='Install requirements-reactive.txt')

from integrations.reactive.runtime import PublicTestnetRPC, _NoRedirect, load_manifest
from integrations.reactive.verified_loop import LoopUnverified
from scripts import reactive_advice as cli
from tests.commerce.test_reactive_verified_loop import inputs


@pytest.fixture
def manifest(tmp_path):
    path = tmp_path / 'operator.json'
    data = {'version': 1, 'policy': asdict(inputs()[0])}
    path.write_text(json.dumps(data))
    return path, data


def test_manifest_has_no_default_deployment_and_requires_explicit_grant(manifest):
    path, _ = manifest
    policy, grant = load_manifest(path)
    assert policy == inputs()[0] and grant is None
    with pytest.raises(ValueError):
        load_manifest(path, require_grant=True)


@pytest.mark.parametrize('change', ['unknown', 'duplicate', 'oversized', 'mainnet', 'wrong_role',
    'missing_pin', 'bad_grant', 'invalid_json', 'version_bool', 'bad_field_type'])
def test_invalid_manifest_is_rejected_without_echoing_contents(manifest, change):
    path, data = manifest
    if change == 'unknown': data['secret'] = 'sensitive-marker'
    if change == 'mainnet': data['policy']['origin']['chain_id'] = 8453
    if change == 'wrong_role': data['policy']['reactive']['chain_id'] = 84532
    if change == 'missing_pin': data['policy']['origin'].pop('runtime_hash')
    if change == 'bad_grant': data['grant'] = {'sensitive-marker': 'bad'}
    if change == 'version_bool': data['version'] = True
    if change == 'bad_field_type': data['policy']['destination']['confirmations'] = '12'
    raw = json.dumps(data)
    if change == 'duplicate': raw = raw[:-1] + ',"version":1}'
    if change == 'oversized': raw += ' ' * 16385
    if change == 'invalid_json': raw = 'sensitive-marker'
    path.write_text(raw)
    with pytest.raises(ValueError, match='Invalid bounded operator') as error:
        load_manifest(path)
    assert 'sensitive-marker' not in str(error.value)


class Reply:
    def __init__(self, raw): self.raw = raw
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self, size): return self.raw[:size]


def test_transport_allows_fixed_testnet_read_methods_only():
    rpc = PublicTestnetRPC(84532)
    calls = []
    def opened(request, timeout):
        calls.append((request, timeout))
        return Reply(b'{"jsonrpc":"2.0","id":1,"result":"0x14a34"}')
    rpc.opener = SimpleNamespace(open=opened)
    assert rpc.call('eth_chainId', []) == '0x14a34'
    assert calls[0][0].full_url == 'https://sepolia.base.org'
    assert calls[0][1] == 5
    assert 'Authorization' not in calls[0][0].headers
    with pytest.raises(LoopUnverified): rpc.call('eth_sendRawTransaction', [])
    with pytest.raises(LoopUnverified): rpc.call('eth_sign', [])
    assert len(calls) == 1
    with pytest.raises(ValueError): PublicTestnetRPC('https://localhost/secret')
    with pytest.raises(ValueError): PublicTestnetRPC(True)
    with pytest.raises(LoopUnverified):
        _NoRedirect().redirect_request(None, None, 302, '', {}, 'http://localhost/secret')


@pytest.mark.parametrize('body', [b'{}', b'[]', b'{"result":1}', b'{"jsonrpc":"1.0","id":1,"result":1}',
    b'{"jsonrpc":"2.0","id":true,"result":1}', b'{"jsonrpc":"2.0","id":2,"result":1}',
    b'{"jsonrpc":"2.0","id":1,"error":{"message":"sensitive-marker"}}', b'not-json',
    b' ' * 1_048_577, b'\xff'])
def test_transport_rejects_ambiguous_or_unbounded_responses(body):
    rpc = PublicTestnetRPC(5318007)
    rpc.opener = SimpleNamespace(open=lambda *args, **kwargs: Reply(body))
    with pytest.raises(LoopUnverified) as error:
        rpc.call('eth_chainId', [])
    assert 'sensitive-marker' not in str(error.value)


@pytest.mark.parametrize('body', [
    b'{"jsonrpc":"2.0","jsonrpc":"2.0","id":1,"result":"0x1"}',
    b'{"jsonrpc":"2.0","id":2,"id":1,"result":"0x1"}',
    b'{"jsonrpc":"2.0","id":1,"result":"0x0","result":"0x1"}',
    b'{"jsonrpc":"2.0","id":1,"result":{"status":"0x0","status":"0x1"}}',
    b'{"jsonrpc":"2.0","id":1,"result":{"logs":[{"status":"0x0","status":"0x1"}]}}',
    b'{"jsonrpc":"2.0","id":1,"result":{"extra":NaN}}',
    b'{"jsonrpc":"2.0","id":1,"result":{"extra":Infinity}}',
    b'{"jsonrpc":"2.0","id":1,"result":{"extra":-Infinity}}',
    b'{"jsonrpc":"2.0","id":1,"result":{"extra":1e999}}',
    b'{"jsonrpc":"2.0","id":1,"result":{"extra":-1e999}}',
])
def test_transport_rejects_duplicate_keys_and_nonfinite_rpc_values(body):
    rpc = PublicTestnetRPC(5318007)
    rpc.opener = SimpleNamespace(open=lambda *args, **kwargs: Reply(body))
    with pytest.raises(LoopUnverified, match='unavailable or malformed'):
        rpc.call('eth_getTransactionReceipt', ['0x' + '11' * 32])


def test_rpc_extensions_retain_json_native_finite_values():
    rpc = PublicTestnetRPC(84532)
    body = b'{"jsonrpc":"2.0","id":1,"result":{"status":"0x1","extra":0.125}}'
    rpc.opener = SimpleNamespace(open=lambda *args, **kwargs: Reply(body))
    assert rpc.call('eth_getTransactionReceipt', []) == {'status': '0x1', 'extra': 0.125}


def arguments(manifest, output):
    result = ['verify', '--manifest', str(manifest), '--output', str(output)]
    for role, ref in zip(('origin', 'reactive', 'callback'), inputs()[2]):
        result += ['--' + role + '-tx', ref.tx_hash, '--' + role + '-log', str(ref.log_index)]
    return result


def test_verify_cli_writes_new_private_evidence_without_keys_or_broadcast(manifest, tmp_path, monkeypatch):
    path, _ = manifest
    _, rpcs, _ = inputs()
    mapping = dict(zip((84532, 5318007, 1301), rpcs))
    monkeypatch.setattr('integrations.reactive.runtime.PublicTestnetRPC', mapping.__getitem__)
    monkeypatch.setenv('OPENAI_API_KEY', 'sensitive-marker')
    output = tmp_path / 'observation.json'
    args = arguments(path, output)
    assert cli.main(args) == 0
    assert os.stat(output).st_mode & 0o777 == 0o600
    record = json.loads(output.read_text())
    assert record['result']['model_called'] is False and record['result']['funds_moved'] is False
    assert record['source']['selected_source_files']
    assert 'sensitive-marker' not in output.read_text()
    assert cli.main(args) == 1  # Never overwrite previous evidence.


def test_run_cli_requires_opt_in_and_clean_source_before_any_provider_call(manifest, tmp_path, monkeypatch):
    path, _ = manifest
    args = arguments(path, tmp_path / 'result.json')
    args[0] = 'run'
    with pytest.raises(SystemExit): cli.main(args)
    monkeypatch.setattr(cli, '_source', lambda: dict(commit='a'*40, tracked_changes=False,
                                                   untracked_runtime_paths=['commerce/reactive_advice.py']))
    assert cli.main(args + ['--authorize-inference']) == 1
    assert not (tmp_path / 'result.json').exists()
