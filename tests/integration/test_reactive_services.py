"""Actual disposable PostgreSQL, zero-stock services; synthetic chain/model only."""
from dataclasses import asdict,replace
from sqlalchemy import select,text
import pytest

from commerce.schemas import CatalogProduct
from commerce.reactive_advice import ReactiveAdvice,runs,usage
from commerce.reactive_operations import ReactiveOperations,migrate_operations
from tests.commerce.test_reactive_verified_loop import SKU
from tests.integration.test_reactive_advice_postgres import workflow,ANSWER  # noqa:F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa:F401


@pytest.fixture
def service_workflow(workflow):
    original,rpcs,refs,_,now,catalog=workflow
    item=CatalogProduct(sku='WEB-1',title='Website source kit',description='Editable website source',
        price='9.00',currency='USD',stock=0,category='Websites and web apps',version=1,
        rights_evidence='Original evaluation fixture',active=True,offering_type='service',
        service_scope='One source bundle',delivery_terms='Manual evaluation only',accepting_orders=True)
    catalog.create('merchant',item)
    calls=[]
    def provider(messages):calls.append(messages);return ANSWER.replace('SKU-1','WEB-1')
    service=ReactiveAdvice(original.directory,original.policy,replace(original.grant,sku_bindings={SKU:'WEB-1'}),
        config=original.config,provider=provider,clock=original.clock)
    return service,rpcs,refs,calls,now,catalog


@pytest.fixture
def service_operating(service_workflow):
    previous,rpcs,refs,calls,now,catalog=service_workflow
    migrate_operations(previous.engine)
    operations=ReactiveOperations(previous.directory,clock=previous.clock,require_restricted_role=False)
    deployment=operations.register_deployment('merchant',previous.grant.organization_id,
        {'loop':asdict(previous.policy),'sku_bindings':dict(previous.grant.sku_bindings)})
    grant=operations.issue_grant('merchant',previous.grant.organization_id,deployment['id'],
        {'sku_versions':{'WEB-1':1},'provider':'featherless','model':'reviewed-model',
         'expires_at':previous.grant.expires_at,'max_daily_calls':2})
    config=replace(previous.config,AI_PROVIDER='featherless',AI_MODEL='reviewed-model')
    service=ReactiveAdvice(previous.directory,previous.policy,previous.grant,config=config,
        provider=previous.provider,clock=previous.clock,operations=operations,operating_grant_id=grant['id'])
    verified=service._verify(rpcs,refs)
    operations.discover(grant['id'],previous.policy.origin.chain_id,expected_cursor=100,next_block=101,
        events=[{'contract':previous.policy.origin.contract,'tx_hash':verified.origin.tx_hash,
                 'log_index':verified.origin.log_index,'block_number':100,'block_hash':verified.origin_block_hash}])
    return service,rpcs,refs,calls,now,catalog,operations,grant,operations.lease(grant['id'])


def dispatch(state):
    kwargs={}
    if len(state)==9:kwargs['discovery_lease']={'id':state[8]['id'],'lease_token':state[8]['lease_token']}
    return state[0].run(state[1],state[2],inference_authorized=True,**kwargs)


@pytest.mark.parametrize('fixture',['service_workflow','service_operating'])
def test_service_advice_is_catalog_priced_and_replay_safe(request,fixture):
    state=request.getfixturevalue(fixture)
    result=dispatch(state)
    assert result['state']=='COMPLETED' and result['evidence_kind']=='synthetic-model'
    assert result['result']['catalog_price']=='9.00'
    assert result['result']['recommendation']['items'][0]['price']=='9.00'
    assert 'cart_proposal' not in result['result']['recommendation']
    assert dispatch(state)['replayed'] and len(state[3])==1
    assert next(item for item in state[5].products('merchant') if item.sku=='WEB-1').stock==0
    with state[0].engine.connect() as conn:assert conn.execute(select(usage.c.attempts)).scalar_one()==1


@pytest.mark.parametrize('fixture',['service_workflow','service_operating'])
@pytest.mark.parametrize('field',['active','accepting_orders'])
def test_service_closure_before_dispatch_never_calls_model(request,fixture,field):
    state=request.getfixturevalue(fixture)
    with state[0].engine.begin() as conn:
        row=conn.execute(text("SELECT content FROM tenant_products WHERE sku='WEB-1'")).scalar_one()
        row[field]=False
        from sqlalchemy import update
        from commerce.merchant_catalog import tenant_products
        conn.execute(update(tenant_products).where(tenant_products.c.sku=='WEB-1').values(content=row))
    if fixture=='service_operating':
        with pytest.raises(PermissionError):dispatch(state)
        with state[0].engine.connect() as conn:
            assert conn.execute(select(runs)).first() is None and conn.execute(select(usage)).first() is None
    else:
        # Preserve the existing legacy contract: an unavailable attempt remains
        # retained and charged against quota, never reopened or silently refunded.
        result=dispatch(state)
        assert result['state']=='UNAVAILABLE' and result['result'] is None
        assert dispatch(state)['replayed']
        with state[0].engine.connect() as conn:assert conn.execute(select(usage.c.attempts)).scalar_one()==1
    assert not state[3]


@pytest.mark.parametrize('fixture',['service_workflow','service_operating'])
def test_service_closed_after_model_retains_terminal_claim_without_result(request,fixture):
    state=request.getfixturevalue(fixture);service=state[0];original=service.provider
    def close(messages):
        result=original(messages)
        from sqlalchemy import update
        from commerce.merchant_catalog import tenant_products
        with service.engine.begin() as conn:
            row=conn.execute(select(tenant_products.c.content).where(tenant_products.c.sku=='WEB-1')).scalar_one()
            row['accepting_orders']=False
            conn.execute(update(tenant_products).where(tenant_products.c.sku=='WEB-1').values(content=row))
        return result
    service.provider=close
    try:result=dispatch(state)
    except (ValueError,PermissionError):result=None
    if result is not None:assert result['state'] in {'REVIEW','UNAVAILABLE'} and result['result'] is None
    assert len(state[3])==1
    with service.engine.connect() as conn:
        assert conn.execute(select(runs.c.state)).scalar_one() in {'REVIEW','UNAVAILABLE'}
        assert conn.execute(select(runs.c.result_json)).scalar_one() is None
        assert conn.execute(select(usage.c.attempts)).scalar_one()==1
