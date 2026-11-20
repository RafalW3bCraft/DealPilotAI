"""Append-only evidence API; not a secret scanner or Git checkout verifier.

Callers must redact every supplied string, supply the actual Git revision, and
set source_state accurately. For working_tree, commit_sha is the base revision.
Database administrators retain their normal ability to modify stored records.
"""
import re
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON, Column, Integer, MetaData, String, Table, Text, insert, select,
)
from sqlalchemy.exc import IntegrityError

_METADATA = MetaData()
_VERSIONS = Table(
    "commerce_evidence_schema_versions", _METADATA,
    Column("version", Integer, primary_key=True),
    Column("installed_at", String(32), nullable=False),
)
_OBSERVATIONS = Table(
    "commerce_evidence_observations", _METADATA,
    Column("id", String(36), primary_key=True),
    Column("commit_sha", String(40), nullable=False),
    Column("source_state", String(20), nullable=False),
    Column("environment", String(80), nullable=False),
    Column("command", Text, nullable=False),
    Column("observed_at", String(32), nullable=False),
    Column("provider_identifiers", JSON, nullable=False),
    Column("result", String(7), nullable=False),
    Column("limitations", JSON, nullable=False),
)
_ALLOWED_IDENTIFIERS = frozenset({
    "provider", "model", "network", "chain_id", "sdk_version",
    "endpoint_host", "request_id", "run_id", "transaction_hash", "tool_name",
})


def _utc(value):
    if (not isinstance(value, datetime) or value.tzinfo is None
            or value.utcoffset() is None):
        raise ValueError("An aware observation timestamp is required")
    return value.astimezone(timezone.utc).isoformat(
        timespec="microseconds").replace("+00:00", "Z")


def _text(value, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError("Invalid evidence text")
    return value


class EvidenceLedger:
    """Accepts a SQLAlchemy Engine; schema creation is additive."""

    def __init__(self, engine):
        self._engine = engine
        _METADATA.create_all(engine)
        with engine.begin() as connection:
            versions = set(connection.execute(select(_VERSIONS.c.version)).scalars())
            if versions - {1}:
                raise ValueError("Unsupported evidence schema version")
            if 1 not in versions:
                try:
                    with connection.begin_nested():
                        connection.execute(insert(_VERSIONS).values(
                            version=1, installed_at=_utc(datetime.now(timezone.utc))))
                except IntegrityError:
                    if connection.execute(select(_VERSIONS.c.version).where(
                            _VERSIONS.c.version == 1)).scalar_one_or_none() != 1:
                        raise

    def append(self, *, commit_sha, source_state, environment, command,
               observed_at, provider_identifiers, result, limitations):
        if not isinstance(commit_sha, str) or not re.fullmatch(
                r"[0-9a-f]{40}", commit_sha):
            raise ValueError("A full lowercase Git commit SHA is required")
        if source_state not in ("exact_commit", "working_tree"):
            raise ValueError("Explicit source state is required")
        if result not in ("pass", "fail", "blocked"):
            raise ValueError("Invalid evidence result")
        if not isinstance(provider_identifiers, dict):
            raise ValueError("Provider identifiers must be a mapping")
        for key, value in provider_identifiers.items():
            if key not in _ALLOWED_IDENTIFIERS:
                raise ValueError("Unsupported provider identifier")
            if type(value) not in (str, int, bool, type(None)):
                raise ValueError("Provider identifiers must be simple values")
            if isinstance(value, str):
                _text(value, 512)
            if type(value) is int and not -(2 ** 63) <= value < 2 ** 63:
                raise ValueError("Provider identifier integer is out of range")
        if not isinstance(limitations, list) or len(limitations) > 100:
            raise ValueError("Limitations must be a bounded list")
        record = {
            "id": str(uuid4()), "commit_sha": commit_sha,
            "source_state": source_state, "environment": _text(environment, 80),
            "command": _text(command, 8192), "observed_at": _utc(observed_at),
            "provider_identifiers": dict(provider_identifiers), "result": result,
            "limitations": [_text(item, 2000) for item in limitations],
        }
        with self._engine.begin() as connection:
            connection.execute(insert(_OBSERVATIONS).values(**record))
        return record["id"]

    def get(self, observation_id):
        with self._engine.connect() as connection:
            row = connection.execute(select(_OBSERVATIONS).where(
                _OBSERVATIONS.c.id == observation_id)).mappings().first()
            return None if row is None else dict(row)
