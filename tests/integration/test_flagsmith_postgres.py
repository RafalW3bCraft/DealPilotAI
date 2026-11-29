"""Real disposable PostgreSQL ledger, synthetic SDK; opt-in and isolated schemas."""
import concurrent.futures
import os
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from integrations.flagsmith.workflow import ExperimentWorkflow, initialize_schema
from tests.commerce.test_flagsmith_workflow import SDK


@pytest.fixture
def pg_engine():
    raw=os.getenv('FLAGSMITH_TEST_POSTGRES_URL','')
    if not raw:pytest.skip('Explicit disposable Flagsmith PostgreSQL URL required')
    url=make_url(raw)
    if (url.get_backend_name()!='postgresql' or url.host not in {'127.0.0.1','localhost','::1'}
            or url.database!='dealpilot_flagsmith_test' or url.query):
        pytest.fail('Refusing database that is not the dedicated loopback Flagsmith test database')
    schema='flagsmith_test_'+uuid.uuid4().hex
    admin=create_engine(url,hide_parameters=True,connect_args={'connect_timeout':5})
    with admin.begin() as connection:connection.execute(text(f'CREATE SCHEMA {schema}'))
    engine=create_engine(url,hide_parameters=True,connect_args={'connect_timeout':5,
        'options':f'-csearch_path={schema} -cstatement_timeout=5000 -clock_timeout=2000'})
    try:
        initialize_schema(engine)
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:connection.execute(text(f'DROP SCHEMA {schema} CASCADE'))
        admin.dispose()


def test_migration_and_restart_preserve_real_postgres_claim(pg_engine):
    initialize_schema(pg_engine)
    sdk=SDK();w=ExperimentWorkflow(pg_engine,sdk,'p'*48)
    p=w.prepare('synthetic-buyer')
    assert w.expose('synthetic-buyer',p['exposure_token'])=='submitted_to_sdk'
    assert w.convert('synthetic-buyer',p['scope'],'synthetic-quote')=='submitted_to_sdk'
    restarted=ExperimentWorkflow(pg_engine,sdk,'p'*48)
    assert restarted.expose('synthetic-buyer',p['exposure_token'])=='not_recorded'
    assert restarted.convert('synthetic-buyer',p['scope'],'synthetic-quote')=='not_recorded'
    assert len(sdk.calls)==2


def test_concurrent_real_postgres_exposures_and_conversions_once(pg_engine):
    sdk=SDK();w=ExperimentWorkflow(pg_engine,sdk,'p'*48);p=w.prepare('synthetic-buyer')
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        result=list(pool.map(lambda _:w.expose('synthetic-buyer',p['exposure_token']),range(8)))
    assert result.count('submitted_to_sdk')==1
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        result=list(pool.map(lambda _:w.convert('synthetic-buyer',p['scope'],'synthetic-quote'),range(8)))
    assert result.count('submitted_to_sdk')==1
    assert [x[0] for x in sdk.calls]==['exposure','conversion']
