"""CLI fail-closed/provenance boundaries. Only opt-in compilation is real."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import stat

import pytest

from scripts import inspect_reactive_plan as cli
from integrations.reactive.wallet_journal import canonical_digest
from tests.commerce.test_reactive_wallet import plan


def args(tmp_path):
    p = plan(); source = tmp_path/'plan.json'; source.write_text(json.dumps(p))
    return p, dict(plan_path=str(source), expected_digest=p['plan_sha256'], prior_path=None,
        library=str(tmp_path), node=str(source), output=str(tmp_path/'report.json'))


def test_reproduction_must_finish_before_public_rpc(monkeypatch, tmp_path):
    _, options = args(tmp_path)
    monkeypatch.setattr('integrations.reactive.plan_preflight.observe_plan',
        lambda *a, **k: pytest.fail('No network before compilation succeeds'))
    def rejected(*a, **k):raise ValueError('test-private-do-not-output')
    monkeypatch.setattr(cli, 'compile_plan', rejected)
    with pytest.raises(ValueError):cli.inspect_plan(**options)
    assert not Path(options['output']).exists()


def test_existing_or_public_output_never_opens_network(monkeypatch, tmp_path):
    _, options = args(tmp_path)
    monkeypatch.setattr(cli, '_reproduce', lambda *a, **k: pytest.fail('Unexpected compilation'))
    target = Path(options['output']); target.write_text('retained')
    with pytest.raises(ValueError):cli.inspect_plan(**options)
    assert target.read_text() == 'retained'
    options['output'] = str(tmp_path/'new.json'); tmp_path.chmod(0o755)
    with pytest.raises(ValueError):cli.inspect_plan(**options)


@pytest.mark.parametrize('raw', ['[]', '{}', '{"a":1,"a":2}', ' '*1_048_577])
def test_malformed_plan_never_reads_rpc_or_writes_report(monkeypatch, tmp_path, raw):
    _, options = args(tmp_path); Path(options['plan_path']).write_text(raw)
    monkeypatch.setattr('integrations.reactive.plan_preflight.observe_plan',
        lambda *a, **k: pytest.fail('Unexpected network'))
    with pytest.raises((ValueError, TypeError)):cli.inspect_plan(**options)
    assert not Path(options['output']).exists()


def test_prior_success_flags_cannot_replace_fresh_receipts(monkeypatch, tmp_path):
    _, options = args(tmp_path)
    prefix = tmp_path/'prefix.json'; prefix.write_text('[{"success":true}]')
    options['prior_path'] = str(prefix)
    monkeypatch.setattr(cli, '_reproduce', lambda *a, **k: pytest.fail('Unexpected compilation'))
    with pytest.raises(ValueError):cli.inspect_plan(**options)


def test_read_only_inspection_writes_no_wallet_authority(monkeypatch, tmp_path):
    p, options = args(tmp_path)
    monkeypatch.setattr(cli, '_reproduce', lambda *a, **k: p)
    monkeypatch.setattr('integrations.reactive.plan_preflight.observe_plan',
        lambda *a, **k:{'status':'BLOCKED', 'signing_enabled':False, 'blockers':[{'code':'synthetic-unfunded-wallet'}]})
    result = cli.inspect_plan(**options)
    assert result['signing_enabled'] is False and result['observations']['status'] == 'BLOCKED'
    assert set(result['source_sha256']) and 'manually_approved' not in result
    assert stat.S_IMODE(Path(options['output']).stat().st_mode) == 0o600
    assert json.loads(Path(options['output']).read_text()) == result


def test_plan_digest_and_current_compiler_record_both_must_match(monkeypatch, tmp_path):
    p, _ = args(tmp_path)
    monkeypatch.setattr(cli, 'compile_plan', lambda **k:{'caller_hashes_are_not_compiler_provenance':True})
    with pytest.raises(ValueError):cli._reproduce(p, node=str(tmp_path/'node'), library=str(tmp_path), expected_digest=p['plan_sha256'])
    with pytest.raises(ValueError):cli._reproduce(p, node=str(tmp_path/'node'), library=str(tmp_path), expected_digest='a'*64)


def test_exit_two_distinguishes_observed_blocker_from_approval(monkeypatch, capsys):
    monkeypatch.setattr(cli, 'inspect_plan', lambda **k:{'observations':{'status':'BLOCKED'}})
    base = ['--plan','/private/plan','--plan-sha256','a'*64,'--library','/private/library',
        '--node','/private/node','--output','/private/report']
    assert cli.main(base) == 2
    assert 'Signing remains disabled' in capsys.readouterr().out
    def fail(**k):raise ValueError('test-private-do-not-output')
    monkeypatch.setattr(cli, 'inspect_plan', fail)
    assert cli.main(base) == 1
    assert 'test-private-do-not-output' not in capsys.readouterr().err


def test_actual_recompilation_rejects_forged_artifact_pin_even_with_updated_digest():
    library = os.environ.get('REACTIVE_LIB'); node = os.environ.get('REACTIVE_NODE') or shutil.which('node')
    if not library or not node:pytest.skip('Pinned REACTIVE_LIB and Node22 required for offline compiler')
    node = str(Path(node).resolve())
    from scripts.plan_reactive import compile_plan
    from tests.security.test_reactive_plan_cli import planning_input
    p = compile_plan(library=library, node=node, data=planning_input())
    assert cli._reproduce(p, library=library, node=node, expected_digest=p['plan_sha256']) == p
    changed = deepcopy(p)
    changed['artifact_sha256'] = 'f'*64
    changed['plan_sha256'] = canonical_digest({k:v for k,v in changed.items() if k != 'plan_sha256'})
    with pytest.raises(ValueError, match='current pinned compilation'):
        cli._reproduce(changed, library=library, node=node, expected_digest=changed['plan_sha256'])
