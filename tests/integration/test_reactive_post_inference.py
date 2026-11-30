"""Disposable PostgreSQL with synthetic chain/model changes; no paid calls."""
from sqlalchemy import select

from commerce.reactive_advice import runs, usage
from tests.integration.test_reactive_advice_postgres import workflow, run  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


def test_reorg_during_model_withholds_result_and_preserves_claim(workflow):
    service, rpcs, _, calls, _, _ = workflow
    original = service.provider

    def model(messages):
        answer = original(messages)
        rpcs[0].responses['eth_chainId'] = '0x1'
        return answer

    service.provider = model
    result = run(workflow)
    assert result['state'] == 'REVIEW' and result['result'] is None
    assert result['fresh_chain_check'] is False and len(calls) == 1
    with service.engine.connect() as conn:
        assert conn.execute(select(usage.c.attempts)).scalar_one() == 1
        assert conn.execute(select(runs.c.state)).scalar_one() == 'REVIEW'


def test_publication_checks_chains_after_model(workflow, monkeypatch):
    service = workflow[0]
    order = []
    original_verify, original_model = service._verify, service.provider

    def verify(*args):
        order.append('verify')
        return original_verify(*args)

    def model(messages):
        order.append('model')
        return original_model(messages)

    monkeypatch.setattr(service, '_verify', verify)
    service.provider = model
    result = run(workflow)
    assert order == ['verify', 'model', 'verify']
    assert result['state'] == 'COMPLETED' and result['fresh_chain_check'] is True
