"""The PostgreSQL adapter is a closed policy statement boundary, not arbitrary SQL."""
import importlib
from unittest.mock import Mock

import pytest


def backend():
    return importlib.import_module('integrations.telegraph.postgres_escrow')


@pytest.mark.parametrize('raw', ['sqlite:///:memory:', 'sqlite:///local.db', 'postgresql+psycopg2://user@localhost/database'])
def test_no_alternative_backend_or_driver_fallback(raw):
    with pytest.raises(ValueError): backend().PostgresEscrowLedger(raw)


@pytest.mark.parametrize('schema', ['', 'public;DROP SCHEMA public', 'pg_temp', 'a.b', 'A', 'x' * 64])
def test_schema_is_explicit_and_cannot_change_search_path(schema):
    with pytest.raises(ValueError): backend().PostgresEscrowLedger('postgresql+psycopg://user@localhost/db', schema=schema)


@pytest.mark.parametrize('sql,params', [('DROP TABLE anjoman_grants', ()),
                                       ('SELECT * FROM anjoman_grants', ()),
                                       ('SELECT * FROM anjoman_grants WHERE id=?', ()),
                                       ('SELECT * FROM anjoman_grants WHERE id=?', ('one', 'two'))])
def test_unknown_sql_and_argument_mismatch_never_reach_driver(sql, params):
    connection = Mock()
    with pytest.raises(ValueError): backend()._PolicyConnection(connection, 'public').execute(sql, params)
    connection.execute.assert_not_called()


@pytest.mark.parametrize('optout', ['false', 'true', 1, None])
def test_privileged_inspection_optout_requires_literal_boolean(optout):
    with pytest.raises(ValueError):
        backend().PostgresEscrowLedger('postgresql+psycopg://user@localhost/db', allow_privileged_role=optout)
