"""CLI safety/preflight: no Firebase, database, public RPC or model calls."""
from pathlib import Path

import pytest

from scripts import reactive_foreground as cli


@pytest.fixture
def configured(monkeypatch, tmp_path):
    monkeypatch.setattr(cli,'_source',lambda:{'commit':'a'*40,'clean':True,'sha256':{}})
    monkeypatch.setenv('COMMERCE_DATABASE_URL','postgresql+psycopg://synthetic:private-marker@127.0.0.1:52749/dealpilot_reactive_sample')
    monkeypatch.setenv('FIREBASE_PROJECT_ID','test-project')
    monkeypatch.setenv('AI_PROVIDER','featherless')
    monkeypatch.setenv('AI_MODEL','reviewed-model')
    monkeypatch.delenv('FEATHERLESS_API_KEY',raising=False)
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    calls=[]
    def verify(*_):
        calls.append('Firebase')
        raise RuntimeError('Must not contact provider')
    monkeypatch.setattr(cli,'_verify_actor',verify)
    starts=tmp_path/'starts.json';starts.write_text('{"origin":0,"reactive":0,"destination":0}')
    args=['run','--actor','verified-uid','--organization','test-org','--grant-id','a'*32,
          '--start-blocks',str(starts),'--authorize-inference','--output',str(tmp_path/'output.json')]
    return args,calls


def test_missing_model_key_fails_before_any_external_account_call(configured,capsys):
    args,calls=configured
    assert cli.main(args)==1
    assert calls==[]
    output=capsys.readouterr()
    assert 'private-marker' not in output.err and 'automatic retry' in output.err


@pytest.mark.parametrize('url', ['postgresql://u:p@remote.invalid/dealpilot_reactive_sample',
    'sqlite:///commerce.db','postgresql://u:p@127.0.0.1/production'])
def test_unsafe_database_url_is_rejected_without_auth(configured,monkeypatch,url):
    args,calls=configured
    monkeypatch.setenv('COMMERCE_DATABASE_URL',url)
    assert cli.main(args)==1 and calls==[]


def test_existing_output_is_preserved_and_no_provider_called(configured):
    args,calls=configured
    path=Path(args[-1]);path.write_text('operator evidence')
    assert cli.main(args)==1 and calls==[] and path.read_text()=='operator evidence'


def test_no_run_without_explicit_inference_flag(configured):
    args,calls=configured
    args.remove('--authorize-inference')
    with pytest.raises(SystemExit) as error:cli.main(args)
    assert error.value.code==2 and calls==[]


def test_dirty_candidate_is_denied_before_output_or_auth(configured,monkeypatch):
    args,calls=configured
    monkeypatch.setattr(cli,'_source',lambda:{'commit':'a'*40,'clean':False})
    assert cli.main(args)==1 and not Path(args[-1]).exists() and calls==[]
