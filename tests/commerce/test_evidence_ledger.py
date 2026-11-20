import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema, DropSchema

from commerce.evidence import EvidenceLedger

# Synthetic fixture SHA, never evidence that this revision exists in Git.
FIXTURE_SHA = "a" * 40


def observation(**changes):
    values = {
        "commit_sha": FIXTURE_SHA,
        "source_state": "working_tree",
        "environment": "local",
        "command": "pytest tests/commerce/test_evidence_ledger.py",
        "observed_at": datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc),
        "provider_identifiers": {
            "provider": "fixture", "chain_id": 123, "request_id": "fixture-request",
        },
        "result": "pass",
        "limitations": ["Mocked provider; no live payment was attempted."],
    }
    values.update(changes)
    return values


@pytest.fixture
def ledger(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'evidence.db'}")
    yield EvidenceLedger(engine)
    engine.dispose()


def test_sqlite_survives_close_and_reopen(tmp_path):
    url = f"sqlite:///{tmp_path / 'persistent.db'}"
    first_engine = create_engine(url)
    first = EvidenceLedger(first_engine)
    record_id = first.append(**observation())
    before = first.get(record_id)
    first_engine.dispose()

    second_engine = create_engine(url)
    try:
        second = EvidenceLedger(second_engine)
        assert second.get(record_id) == before
        assert before["commit_sha"] == FIXTURE_SHA
        assert before["source_state"] == "working_tree"
        assert before["observed_at"] == "2026-11-20T12:00:00.000000Z"
        assert before["provider_identifiers"]["provider"] == "fixture"
        assert before["limitations"] == [
            "Mocked provider; no live payment was attempted.",
        ]
    finally:
        second_engine.dispose()


def test_initialization_is_additive_and_repeatable(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE existing_app_data (value INTEGER)"))
            connection.execute(text("INSERT INTO existing_app_data VALUES (42)"))
        EvidenceLedger(engine)
        EvidenceLedger(engine)
        assert "existing_app_data" in inspect(engine).get_table_names()
        with engine.connect() as connection:
            assert connection.execute(
                text("SELECT value FROM existing_app_data")).scalar_one() == 42
            assert connection.execute(text(
                "SELECT version FROM commerce_evidence_schema_versions"
            )).scalars().all() == [1]
    finally:
        engine.dispose()


def test_appending_same_observation_preserves_distinct_records(ledger):
    first = ledger.append(**observation())
    second = ledger.append(**observation(result="blocked"))
    assert first != second
    assert ledger.get(first)["result"] == "pass"
    assert ledger.get(second)["result"] == "blocked"
    assert not hasattr(ledger, "update")
    assert not hasattr(ledger, "delete")


def test_caller_mutation_does_not_change_persisted_record(ledger):
    values = observation()
    record_id = ledger.append(**values)
    values["limitations"].clear()
    values["provider_identifiers"]["provider"] = "changed"
    returned = ledger.get(record_id)
    returned["limitations"].clear()
    assert ledger.get(record_id)["limitations"]
    assert ledger.get(record_id)["provider_identifiers"]["provider"] == "fixture"


def test_normalizes_aware_timestamps_to_utc(ledger):
    timestamp = datetime(
        2026, 11, 20, 14, 0, tzinfo=timezone(timedelta(hours=2)))
    record_id = ledger.append(**observation(observed_at=timestamp))
    assert ledger.get(record_id)["observed_at"] == "2026-11-20T12:00:00.000000Z"


@pytest.mark.parametrize("source_state", ["exact_commit", "working_tree"])
def test_records_source_state_explicitly(ledger, source_state):
    record_id = ledger.append(**observation(source_state=source_state))
    assert ledger.get(record_id)["source_state"] == source_state


@pytest.mark.parametrize("changes", [
    {"commit_sha": "abc123"},
    {"commit_sha": "g" * 40},
    {"commit_sha": "a" * 40 + "\n"},
    {"source_state": "unknown"},
    {"result": "success"},
    {"environment": ""},
    {"command": " "},
    {"observed_at": datetime(2026, 11, 20)},
    {"provider_identifiers": {"api_key": "do-not-store"}},
    {"provider_identifiers": {"provider": {"nested": "object"}}},
    {"provider_identifiers": {"chain_id": 1.5}},
    {"provider_identifiers": {"chain_id": 2 ** 64}},
    {"limitations": "not a list"},
    {"limitations": [""]},
])
def test_invalid_observations_fail_closed(ledger, changes):
    with pytest.raises(ValueError):
        ledger.append(**observation(**changes))


def test_source_state_is_required(ledger):
    values = observation()
    del values["source_state"]
    with pytest.raises(TypeError):
        ledger.append(**values)


def test_unknown_record_returns_none(ledger):
    assert ledger.get(str(uuid4())) is None


def test_newer_schema_is_not_silently_accepted(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'future.db'}")
    try:
        EvidenceLedger(engine)
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO commerce_evidence_schema_versions "
                "(version, installed_at) VALUES (2, '2026-11-20T12:00:00Z')"
            ))
        with pytest.raises(ValueError, match="Unsupported evidence schema"):
            EvidenceLedger(engine)
    finally:
        engine.dispose()


@pytest.mark.skipif(
    not os.environ.get("EVIDENCE_TEST_POSTGRES_URL"),
    reason="Dedicated PostgreSQL test URL not configured",
)
def test_postgres_roundtrip_in_isolated_schema():
    url = os.environ["EVIDENCE_TEST_POSTGRES_URL"]
    assert make_url(url).get_backend_name() == "postgresql"
    engine = create_engine(url)
    schema = "evidence_test_" + uuid4().hex
    created = False
    try:
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema))
        created = True
        scoped_engine = engine.execution_options(schema_translate_map={None: schema})
        first = EvidenceLedger(scoped_engine)
        record_id = first.append(**observation(environment="ci"))
        second = EvidenceLedger(scoped_engine)
        assert second.get(record_id) == first.get(record_id)
        assert second.get(record_id)["environment"] == "ci"
    finally:
        if created:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()
