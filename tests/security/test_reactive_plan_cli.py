"""Unsigned-plan CLI safety. Real compilation tests use only the pinned library."""
import json
import os
from pathlib import Path
import shutil
import stat
from types import SimpleNamespace

import pytest

from scripts import plan_reactive as cli


def planning_input():
    steps = ['deploy-origin','deploy-reactive','deploy-callback','set-destination','fund-reactive','fund-callback']
    return {'actor':'0x1111111111111111111111111111111111111111',
        'nonces':{'84532':'0','5318007':'0','1301':'0'},
        'gas':{step:{'gasLimit':'3000000','maxFeePerGas':'1000000000','maxPriorityFeePerGas':'100000000'} for step in steps},
        'funding':{'reactiveWei':'10000000000000000','callbackWei':'10000000000000000',
            'maxCostWei':{'84532':'100000000000000000','5318007':'100000000000000000','1301':'100000000000000000'}}}


@pytest.mark.parametrize('raw', [
    '{}', '[]', '{"actor":"one","actor":"two"}',
    json.dumps({**planning_input(), 'secret':'must-not-be-printed'}),
    json.dumps({**planning_input(), 'nonces':{'84532':1}}),
    json.dumps({**planning_input(), 'nonces':{'__proto__':'x'}}),
    json.dumps({**planning_input(), 'nonces':{'84532':float('nan')}}),
    ' ' * 16385,
])
def test_invalid_input_fails_before_any_subprocess(tmp_path, monkeypatch, capsys, raw):
    source = tmp_path/'input.json'; source.write_text(raw)
    output = tmp_path/'output.json'
    monkeypatch.setattr(cli.subprocess, 'run', lambda *a, **k: pytest.fail('Unexpected child process'))
    assert cli.main(['--library',str(tmp_path),'--node',str(source),
        '--input',str(source),'--output',str(output)]) == 1
    assert not output.exists()
    assert 'must-not-be-printed' not in capsys.readouterr().err


def test_symlinks_hardlinks_fifo_and_traversal_are_rejected(tmp_path):
    source = tmp_path/'input.json'; source.write_text(json.dumps(planning_input()))
    linked = tmp_path/'linked'; linked.symlink_to(source)
    with pytest.raises(ValueError): cli._input(str(linked))
    hard = tmp_path/'hard'; os.link(source, hard)
    with pytest.raises(ValueError): cli._input(str(hard))
    fifo = tmp_path/'fifo'; os.mkfifo(fifo)
    with pytest.raises(ValueError): cli._input(str(fifo))
    for value in ['relative', str(tmp_path/'..'/'input.json')]:
        with pytest.raises(ValueError): cli._absolute(value)


def test_existing_output_and_public_directory_are_preserved_before_compile(tmp_path, monkeypatch):
    source = tmp_path/'input.json'; source.write_text(json.dumps(planning_input()))
    output = tmp_path/'output.json'; output.write_text('preserved')
    monkeypatch.setattr(cli.subprocess, 'run', lambda *a, **k: pytest.fail('Unexpected child process'))
    with pytest.raises(ValueError):cli.generate(library=str(tmp_path), node=str(source), input_path=str(source), output=str(output))
    assert output.read_text() == 'preserved'
    tmp_path.chmod(0o755)
    with pytest.raises(ValueError):cli.generate(library=str(tmp_path), node=str(source), input_path=str(source), output=str(tmp_path/'new.json'))
    assert not (tmp_path/'new.json').exists()


@pytest.mark.parametrize('version', [b'v18.20.0\n', b'v23.1.0\n', b'not-node\n'])
def test_wrong_node_version_never_invokes_compiler(tmp_path, monkeypatch, version):
    source = tmp_path/'input.json'; source.write_text(json.dumps(planning_input()))
    calls = []
    def run(args, **kwargs):
        calls.append(args)
        assert kwargs['env'] == {'PATH':os.defpath, 'LANG':'C.UTF-8'}
        return SimpleNamespace(stdout=version)
    monkeypatch.setattr(cli.subprocess, 'run', run)
    with pytest.raises(ValueError):
        cli.generate(library=str(tmp_path), node=str(source), input_path=str(source), output=str(tmp_path/'new.json'))
    assert len(calls) == 1 and not (tmp_path/'new.json').exists()


@pytest.mark.parametrize('raw', [b'{}', b'{"plan_sha256":"one","plan_sha256":"two"}', b'x' * 1_048_577])
def test_bad_child_output_does_not_create_a_plan(tmp_path, monkeypatch, raw):
    source = tmp_path/'input.json'; source.write_text(json.dumps(planning_input()))
    def run(args, **kwargs):return SimpleNamespace(stdout=b'v22.23.5\n' if '--version' in args else raw)
    monkeypatch.setattr(cli.subprocess, 'run', run)
    with pytest.raises(ValueError):
        cli.generate(library=str(tmp_path), node=str(source), input_path=str(source), output=str(tmp_path/'new.json'))
    assert not (tmp_path/'new.json').exists()


def test_actual_offline_plan_recompiles_validates_and_never_overwrites(tmp_path, monkeypatch):
    library = os.environ.get('REACTIVE_LIB')
    node = os.environ.get('REACTIVE_NODE') or shutil.which('node')
    if not library or not node:
        pytest.skip('Explicit pinned REACTIVE_LIB and Node22 required for offline compiler')
    node = str(Path(node).resolve())
    source = tmp_path/'input.json'; source.write_text(json.dumps(planning_input()))
    output = tmp_path/'plan.json'
    # A broken preload proves the child does not inherit NODE_OPTIONS.
    monkeypatch.setenv('NODE_OPTIONS', '--require=/must-not-load-provider-or-dotenv.cjs')
    plan = cli.generate(library=library, node=node, input_path=str(source), output=str(output))
    assert plan['broadcast'] is False and plan['chain_verified'] is False
    assert len(plan['intents']) == 6
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    assert json.loads(output.read_text()) == plan
    from integrations.reactive.wallet_journal import WalletJournal
    journal = WalletJournal(str(tmp_path/'wallet.sqlite'))
    prepared = journal.prepare('test-verified-uid', plan, approved_plan_sha256=plan['plan_sha256'])
    assert prepared['signing_enabled'] is False and prepared['state'] == 'PREPARED'
    retained = output.read_bytes()
    with pytest.raises(ValueError):cli.generate(library=library, node=node, input_path=str(source), output=str(output))
    assert output.read_bytes() == retained
