"""Synthetic independent review probes; no provider or private configuration."""

import concurrent.futures

import pytest
from sqlalchemy import create_engine, select

from integrations.flagsmith.workflow import ExperimentWorkflow, attempts, initialize_schema
from tests.commerce.test_flagsmith_workflow import SDK


@pytest.mark.parametrize("missing", ["primary_key", "token_unique"])
def test_unknown_historical_schema_cannot_enable_event_workflow(tmp_path, missing):
    """CREATE IF NOT EXISTS must not silently approve an incompatible table."""
    engine = create_engine("sqlite:///" + str(tmp_path / "historical.db"))
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("""
                CREATE TABLE flagsmith_experiment_attempts (
                    identity_hash VARCHAR(64) NOT NULL,
                    scope VARCHAR(64) NOT NULL,
                    variant VARCHAR(32) NOT NULL CHECK (variant IN ('control', 'transparent_budget')),
                    token_hash VARCHAR(64) NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL,
                    expires_at DOUBLE PRECISION NOT NULL,
                    exposure VARCHAR(32) NOT NULL CHECK (exposure IN ('NONE', 'CLAIMED', 'SUBMITTED', 'UNCONFIRMED')),
                    conversion VARCHAR(32) NOT NULL CHECK (conversion IN ('NONE', 'CLAIMED', 'SUBMITTED', 'UNCONFIRMED')),
                    quote_hash VARCHAR(64) PRIMARY_KEY TOKEN_UNIQUE
                )
            """.replace("TOKEN_UNIQUE", "" if missing == "token_unique"
                        else ", CONSTRAINT uq_review_token UNIQUE (token_hash)")
                .replace("PRIMARY_KEY", "" if missing == "primary_key" else ", PRIMARY KEY (identity_hash, scope)"))
        with pytest.raises((ValueError, RuntimeError)):
            initialize_schema(engine)
        with pytest.raises((ValueError, RuntimeError)):
            ExperimentWorkflow(engine, SDK(), "s" * 48, clock=lambda: 1000)
    finally:
        engine.dispose()


@pytest.fixture
def durable_workflow(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "durable.db"))
    initialize_schema(engine)
    workflow = ExperimentWorkflow(engine, SDK(), "s" * 48, clock=lambda: 1000)
    yield workflow
    engine.dispose()


@pytest.mark.parametrize("conversion", [False, True])
def test_interruption_after_durable_claim_is_never_replayed(durable_workflow, conversion):
    """Interrupt outside Exception handling, then reopen the same durable store."""
    workflow = durable_workflow
    decision = workflow.prepare("buyer")
    if conversion:
        assert workflow.expose("buyer", decision["exposure_token"]) == "submitted_to_sdk"

    def interrupted(*args):
        workflow.sdk.calls.append(("interrupted_dispatch",))
        raise SystemExit("Synthetic process interruption after claim")

    if conversion:
        workflow.sdk.convert = interrupted
        submit = lambda current: current.convert("buyer", decision["scope"], "quote")
    else:
        workflow.sdk.expose = interrupted
        submit = lambda current: current.expose("buyer", decision["exposure_token"])
    with pytest.raises(SystemExit):
        submit(workflow)
    restarted = ExperimentWorkflow(workflow.engine, workflow.sdk, "s" * 48, clock=lambda: 1001)
    assert submit(restarted) == "not_recorded"
    assert workflow.sdk.calls.count(("interrupted_dispatch",)) == 1
    with workflow.engine.connect() as connection:
        row = connection.execute(select(attempts)).mappings().one()
    assert row["conversion" if conversion else "exposure"] == "CLAIMED"


def test_simultaneous_persisted_quotes_send_one_conversion(durable_workflow):
    workflow = durable_workflow
    decision = workflow.prepare("buyer")
    assert workflow.expose("buyer", decision["exposure_token"]) == "submitted_to_sdk"
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(
            lambda index: workflow.convert("buyer", decision["scope"], "quote-" + str(index)),
            range(5),
        ))
    assert results.count("submitted_to_sdk") == 1
    assert results.count("not_recorded") == 4
    assert [call[0] for call in workflow.sdk.calls] == ["exposure", "conversion"]


@pytest.mark.parametrize("field", ["budget", "catalog_price"])
def test_short_decimal_exponent_cannot_expand_summary_without_bound(field):
    """A small probe proves expansion risk without attempting an unsafe size."""
    from types import SimpleNamespace

    from web.experimentation import _summary

    product = SimpleNamespace(active=True, stock=1, price="1.00", currency="USD")
    budget = "50.00"
    if field == "budget":
        budget = "1e100000"
    else:
        product.price = "1e100000"
    catalog = SimpleNamespace(get_product=lambda sku: product)
    summary = _summary({"items": [{"sku": "safe"}]}, catalog, budget)
    assert summary == {"budget": None, "currency": None, "total": None, "remaining": None}
