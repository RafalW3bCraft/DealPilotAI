"""Catch YAML syntax errors before an unpublished workflow reaches GitHub."""
from pathlib import Path

import yaml


def test_ci_workflow_parses_and_preserves_explicit_reactive_quality_gate():
    path=Path(__file__).resolve().parents[2]/'.github/workflows/ci.yml'
    workflow=yaml.safe_load(path.read_text())
    jobs=workflow['jobs']
    assert jobs['test']['strategy']['matrix']['python-version']==['3.13','3.14']
    steps=jobs['reactive-contract']['steps']
    verification=next(step['run'] for step in steps
        if step.get('name')=='Verify correlation, governed inference, restart and authorization')
    assert '--cov-fail-under=85' in verification and '--cov-branch' in verification
    assert 'tests/integration/test_reactive_foreground.py' in verification
    assert 'tests/e2e/test_reactive_wallet_ui.py' in verification
