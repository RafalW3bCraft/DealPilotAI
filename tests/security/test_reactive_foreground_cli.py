"""CLI safety/preflight: no Firebase, database, public RPC or model calls."""
from pathlib import Path
import hashlib
import json
import stat
import subprocess
from types import SimpleNamespace

import pytest

from scripts import reactive_foreground as cli


@pytest.fixture
def configured(monkeypatch, tmp_path):
    monkeypatch.setattr(cli,'_source',lambda:{'commit':'a'*40,'clean':True,'sha256':{}})
    monkeypatch.setenv('COMMERCE_DATABASE_URL','postgresql+psycopg://synthetic:private-marker@127.0.0.1:52749/dealpilot_reactive_sample')
    monkeypatch.setenv('FIREBASE_PROJECT_ID','test-project')
    monkeypatch.setenv('AI_PROVIDER','featherless')
    monkeypatch.setenv('AI_MODEL','reviewed-model')
    monkeypatch.setenv('AI_RESPONSE_FORMAT','auto')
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


def test_unsupported_response_format_fails_before_account_or_attempt(configured,monkeypatch):
    args,calls=configured
    monkeypatch.setenv('FEATHERLESS_API_KEY','synthetic-approved-key')
    monkeypatch.setenv('AI_RESPONSE_FORMAT','unsupported-format')
    assert cli.main(args)==1 and calls==[]


@pytest.mark.parametrize('raw',[
    'not json',' '*1025,'{"origin":0,"origin":1,"reactive":0,"destination":0}',
    '{"origin":0,"reactive":0,"destination":true}',
    '{"origin":-1,"reactive":0,"destination":0}',
    '{"origin":0,"reactive":0}',
    '{"origin":9223372036854775808,"reactive":0,"destination":0}',
    '[]','{"origin":NaN,"reactive":0,"destination":0}',
])
def test_invalid_start_scope_is_denied_before_external_auth(configured,monkeypatch,raw):
    args,calls=configured
    monkeypatch.setenv('FEATHERLESS_API_KEY','synthetic-approved-key')
    Path(args[args.index('--start-blocks')+1]).write_text(raw)
    assert cli.main(args)==1 and calls==[]


def test_missing_start_file_is_denied_before_external_auth(configured,monkeypatch):
    args,calls=configured
    monkeypatch.setenv('FEATHERLESS_API_KEY','synthetic-approved-key')
    Path(args[args.index('--start-blocks')+1]).unlink()
    assert cli.main(args)==1 and calls==[]


@pytest.mark.parametrize('provider,key',[('openai','OPENAI_API_KEY'),('featherless','FEATHERLESS_API_KEY')])
@pytest.mark.parametrize('response_format',['','auto','json_object','prompt'])
def test_model_configuration_preserves_exact_approved_identity_and_cost_bounds(provider,key,response_format):
    values={'AI_PROVIDER':provider,'AI_MODEL':'reviewed/model-v1',key:'synthetic-approved-key',
            'AI_RESPONSE_FORMAT':response_format,'AI_MAX_RETRIES':'9','AI_TIMEOUT_SECONDS':'999'}
    config=cli._model_config(values)
    assert config.AI_PROVIDER==provider and config.AI_MODEL=='reviewed/model-v1'
    assert config.AI_MAX_RETRIES==0 and config.AI_TIMEOUT_SECONDS==20
    assert config.AI_RESPONSE_FORMAT==(response_format or 'auto')


@pytest.mark.parametrize('changes',[
    {'AI_PROVIDER':'unknown'}, {'AI_MODEL':''}, {'AI_MODEL':'model with spaces'},
    {'AI_MODEL':'x'*201}, {'FEATHERLESS_API_KEY':'  '},
    {'AI_PROVIDER':'openai','OPENAI_API_KEY':'','FEATHERLESS_API_KEY':'synthetic-other-provider-key'},
])
def test_invalid_model_scope_has_no_provider_fallback(changes):
    values={'AI_PROVIDER':'featherless','AI_MODEL':'reviewed-model','FEATHERLESS_API_KEY':'synthetic-key'}
    values.update(changes)
    with pytest.raises(ValueError):cli._model_config(values)


@pytest.fixture
def isolated_backends(configured,monkeypatch):
    """Only external boundaries are doubled; real CLI parsing/files/preflight run."""
    from commerce import merchant_directory,reactive_sample,reactive_operations,reactive_advice,reactive_foreground_store,reactive_foreground
    args,_=configured
    monkeypatch.setenv('FEATHERLESS_API_KEY','synthetic-approved-key')
    events=[]
    directory=SimpleNamespace(engine=object(),close=lambda:events.append('close'))
    service=object();store=object();operations=object()
    def verify(actor,project):
        output=Path(args[-1])
        assert output.exists() and stat.S_IMODE(output.stat().st_mode)==0o600
        events.append(('verify',actor,project))
    def merchant(url,*,create_schema):
        assert create_schema is False and 'dealpilot_reactive_sample' in url
        events.append('directory')
        return directory
    def profile(value):
        assert value is directory
        events.append('profile')
        return {'owner_uid':'verified-uid','organization_id':'test-org'}
    def operating(value,*,require_restricted_role):
        assert value is directory and require_restricted_role is False
        events.append('operations')
        return operations
    def retained(value,identifier,*,actor,organization_id,config):
        assert value is operations and identifier=='a'*32
        assert actor=='verified-uid' and organization_id=='test-org'
        assert config.AI_PROVIDER=='featherless' and config.AI_MAX_RETRIES==0
        events.append('retained-grant')
        return service
    class Worker:
        def __init__(self,actual_service,actual_store,*,start_blocks):
            assert actual_service is service and actual_store is store
            assert start_blocks=={'origin':0,'reactive':0,'destination':0}
            events.append('worker')
        def run(self,*,inference_authorized):
            assert inference_authorized is True
            events.append('run')
            return {'status':'pending','model_attempts':0,'read_calls':0}
    monkeypatch.setattr(cli,'_verify_actor',verify)
    monkeypatch.setattr(merchant_directory,'MerchantDirectory',merchant)
    monkeypatch.setattr(reactive_sample,'verify_sample_directory',profile)
    monkeypatch.setattr(reactive_operations,'ReactiveOperations',operating)
    monkeypatch.setattr(reactive_advice.ReactiveAdvice,'from_operating_grant',staticmethod(retained))
    monkeypatch.setattr(reactive_foreground_store,'ForegroundStore',lambda value:store if value is operations else None)
    monkeypatch.setattr(reactive_foreground_store,'migrate_foreground',lambda engine:events.append('migrate') if engine is directory.engine else None)
    monkeypatch.setattr(reactive_foreground,'ForegroundWorker',Worker)
    return args,events,directory


def test_explicit_run_wires_verified_scope_and_records_private_bounded_result(isolated_backends):
    args,events,_=isolated_backends
    assert cli.main(args)==0
    body=json.loads(Path(args[-1]).read_text())
    assert body['environment']=='isolated-loopback-sample' and body['command']=='run'
    assert body['source']['clean'] is True and body['result']['model_attempts']==0
    assert 'synthetic-approved-key' not in Path(args[-1]).read_text()
    assert events==[('verify','verified-uid','test-project'),'directory','profile','operations','retained-grant','worker','run','close']


def test_migrate_uses_only_matching_sample_owner_and_never_builds_worker(isolated_backends,monkeypatch):
    args,events,_=isolated_backends
    monkeypatch.delenv('FEATHERLESS_API_KEY',raising=False)
    args=['migrate','--actor','verified-uid','--organization','test-org','--output',args[-1]]
    assert cli.main(args)==0
    body=json.loads(Path(args[-1]).read_text())
    assert body['result']=={'foreground_schema':1,'funds_moved':False,'model_called':False}
    assert events==[('verify','verified-uid','test-project'),'directory','profile','migrate','close']


@pytest.mark.parametrize('field,value',[('owner_uid','another-uid'),('organization_id','another-org')])
def test_profile_identity_mismatch_never_allocates_inference_worker(isolated_backends,monkeypatch,field,value):
    from commerce import reactive_sample
    args,events,_=isolated_backends
    profile={'owner_uid':'verified-uid','organization_id':'test-org',field:value}
    monkeypatch.setattr(reactive_sample,'verify_sample_directory',lambda _:profile)
    assert cli.main(args)==1 and 'worker' not in events and events[-1]=='close'


def test_failed_worker_is_sanitized_and_closes_owned_database(isolated_backends,monkeypatch,capsys):
    from commerce import reactive_foreground
    args,events,_=isolated_backends
    class Failure:
        def __init__(self,*args,**kwargs):pass
        def run(self,**kwargs):raise RuntimeError('private-provider-diagnostic')
    monkeypatch.setattr(reactive_foreground,'ForegroundWorker',Failure)
    assert cli.main(args)==1 and events[-1]=='close'
    assert 'private-provider-diagnostic' not in capsys.readouterr().err


@pytest.mark.parametrize('verified,disabled,returned_uid',[(True,False,'verified-uid'),(False,False,'verified-uid'),(True,True,'verified-uid'),(True,False,'another-uid')])
def test_firebase_read_verification_requires_enabled_exact_verified_uid_and_deletes_app(monkeypatch,verified,disabled,returned_uid):
    import firebase_admin
    from firebase_admin import auth
    app=object();events=[]
    monkeypatch.setattr(firebase_admin,'initialize_app',lambda **kwargs:app)
    monkeypatch.setattr(auth,'get_user',lambda uid,**kwargs:SimpleNamespace(uid=returned_uid,email_verified=verified,disabled=disabled))
    monkeypatch.setattr(firebase_admin,'delete_app',lambda value:events.append(value))
    if verified and not disabled and returned_uid=='verified-uid':
        cli._verify_actor('verified-uid','test-project')
    else:
        with pytest.raises(PermissionError):cli._verify_actor('verified-uid','test-project')
    assert events==[app]


def test_firebase_lookup_failure_still_deletes_only_its_own_app(monkeypatch):
    import firebase_admin
    from firebase_admin import auth
    app=object();deleted=[]
    monkeypatch.setattr(firebase_admin,'initialize_app',lambda **kwargs:app)
    def failed(*args,**kwargs):raise RuntimeError('private-lookup-diagnostic')
    monkeypatch.setattr(auth,'get_user',failed)
    monkeypatch.setattr(firebase_admin,'delete_app',deleted.append)
    with pytest.raises(RuntimeError):cli._verify_actor('verified-uid','test-project')
    assert deleted==[app]


@pytest.mark.parametrize('dirty',['',' M commerce/reactive_advice.py\n'])
def test_source_snapshot_hashes_candidate_files_and_reports_any_dirty_state(tmp_path,monkeypatch,dirty):
    paths=['commerce/reactive_foreground.py','commerce/reactive_foreground_store.py',
        'commerce/reactive_advice.py','commerce/reactive_operations.py','integrations/reactive/discovery.py',
        'integrations/reactive/verified_loop.py','integrations/reactive/runtime.py',
        'ai/agent.py','ai/providers.py','scripts/reactive_foreground.py','migrations/017_reactive_foreground.sql',
        'integrations/reactive/advisor.py','commerce/reactive_sample.py']
    content=b'synthetic candidate fixture, not executable source\n'
    for name in paths:
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
    monkeypatch.setattr(cli,'ROOT',tmp_path)
    def git(command,*,cwd,text):
        assert cwd==tmp_path and text is True
        return ('a'*40+'\n') if command[1]=='rev-parse' else dirty
    monkeypatch.setattr(subprocess,'check_output',git)
    value=cli._source()
    assert value['commit']=='a'*40 and value['clean']==(not dirty)
    assert 'scripts/reactive_foreground.py' in value['sha256']
    assert all(digest==hashlib.sha256(content).hexdigest() for digest in value['sha256'].values())
