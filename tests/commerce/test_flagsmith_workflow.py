"""Durable experiment events with synthetic SDK; no provider claims."""
import concurrent.futures
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine

from integrations.flagsmith.workflow import ExperimentWorkflow, initialize_schema


class SDK:
    def __init__(self):
        self.calls=[]
        self.identity=None
        self.variant='transparent_budget'
        self.fail=False
        self.experiment_id='3'
    def evaluate(self, identity):
        self.identity=identity
        return SimpleNamespace(enrolled=True, variant=self.variant, experiment_id=self.experiment_id)
    def expose(self, identity, variant):
        self.calls.append(('exposure',identity,variant))
        return SimpleNamespace(status='sdk_error' if self.fail else 'submitted_to_sdk')
    def convert(self, identity):
        self.calls.append(('conversion',identity))
        return SimpleNamespace(status='submitted_to_sdk')
    def flush(self, timeout=3.5):return True
    @property
    def diagnostics(self):return {'failed_batches':int(self.fail)}


@pytest.fixture
def workflow(tmp_path):
    engine=create_engine('sqlite:///'+str(tmp_path/'events.db'))
    initialize_schema(engine)
    sdk=SDK()
    w=ExperimentWorkflow(engine,sdk,'s'*48,clock=lambda:1000)
    yield w
    engine.dispose()


def test_evaluate_does_not_record_exposure_and_uses_hmac(workflow):
    p=workflow.prepare('buyer-private-id')
    assert p['enrolled'] and p['variant']=='transparent_budget'
    assert len(p['exposure_token'])==64
    assert workflow.sdk.calls==[]
    assert len(workflow.sdk.identity)==64 and 'buyer' not in workflow.sdk.identity
    assert 'buyer' not in str(p)


def test_wrong_buyer_csrf_adjacent_token_and_replay_denied(workflow):
    p=workflow.prepare('buyer')
    assert workflow.expose('other',p['exposure_token'])=='not_recorded'
    assert workflow.convert('buyer',p['scope'],'quote-before')=='not_recorded'
    assert workflow.expose('buyer',p['exposure_token'])=='submitted_to_sdk'
    assert workflow.expose('buyer',p['exposure_token'])=='not_recorded'
    assert workflow.convert('buyer',p['scope'],'quote1')=='submitted_to_sdk'
    assert workflow.convert('buyer',p['scope'],'quote2')=='not_recorded'
    assert [c[0] for c in workflow.sdk.calls]==['exposure','conversion']


def test_restart_preserves_deduplication(workflow):
    p=workflow.prepare('buyer')
    workflow.expose('buyer',p['exposure_token'])
    workflow.convert('buyer',p['scope'],'quote')
    restarted=ExperimentWorkflow(workflow.engine,workflow.sdk,'s'*48,clock=lambda:1001)
    assert restarted.expose('buyer',p['exposure_token'])=='not_recorded'
    assert restarted.convert('buyer',p['scope'],'quote')=='not_recorded'
    assert len(workflow.sdk.calls)==2


def test_concurrent_exposure_claimed_once(workflow):
    p=workflow.prepare('buyer')
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results=list(pool.map(lambda _:workflow.expose('buyer',p['exposure_token']),range(5)))
    assert results.count('submitted_to_sdk')==1
    assert len(workflow.sdk.calls)==1


def test_expired_and_invalid_token_do_not_send(workflow):
    p=workflow.prepare('buyer')
    workflow.clock=lambda:1601
    assert workflow.expose('buyer',p['exposure_token'])=='not_recorded'
    for token in [None,False,'x'*65,'no']:
        assert workflow.expose('buyer',token)=='not_recorded'
    assert not workflow.sdk.calls


def test_failed_delivery_is_not_retried_or_converted(workflow):
    p=workflow.prepare('buyer')
    workflow.sdk.fail=True
    assert workflow.expose('buyer',p['exposure_token'])=='delivery_unconfirmed'
    assert workflow.expose('buyer',p['exposure_token'])=='not_recorded'
    assert workflow.convert('buyer',p['scope'],'quote')=='not_recorded'
    assert len(workflow.sdk.calls)==1


def test_assignment_drift_fails_closed(workflow):
    workflow.prepare('buyer')
    workflow.sdk.variant='control'
    assert workflow.prepare('buyer')['enrolled'] is False


def test_unenrolled_and_invalid_experiment_id_do_not_issue_tokens(workflow):
    for ident in ['',None,'a'*129]:
        workflow.sdk.evaluate=lambda _:SimpleNamespace(enrolled=True,variant='control',experiment_id=ident)
        assert not workflow.prepare('buyer')['enrolled']


def test_missing_secret_is_refused_and_migration_repeated(workflow):
    with pytest.raises(ValueError):ExperimentWorkflow(workflow.engine,workflow.sdk,'short')
    initialize_schema(workflow.engine)


def test_sdk_exception_is_held_without_retry(workflow):
    p=workflow.prepare('buyer')
    def fail(*args):raise TimeoutError('synthetic')
    workflow.sdk.expose=fail
    assert workflow.expose('buyer',p['exposure_token'])=='delivery_unconfirmed'
    assert workflow.expose('buyer',p['exposure_token'])=='not_recorded'


@pytest.mark.parametrize('conversion',[False,True])
def test_active_experiment_change_cannot_receive_old_events(workflow,conversion):
    p=workflow.prepare('buyer')
    if conversion:workflow.expose('buyer',p['exposure_token'])
    workflow.sdk.experiment_id='4'
    if conversion:
        assert workflow.convert('buyer',p['scope'],'quote')=='delivery_unconfirmed'
        assert [c[0] for c in workflow.sdk.calls]==['exposure']
    else:
        assert workflow.expose('buyer',p['exposure_token'])=='delivery_unconfirmed'
        assert not workflow.sdk.calls
