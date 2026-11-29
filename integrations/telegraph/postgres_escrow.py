"""Explicit PostgreSQL persistence for the existing bounded escrow policy.

No HTTP, automatic migration, fallback, automatic retry or payment activation.
Only trusted server configuration may choose the canonical database/schema.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import time

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from .escrow_ledger import EscrowLedger

LOCK_ID = 709035470120260015  # One lock across every principal, account and intent.
_MIGRATION = Path(__file__).resolve().parents[2] / 'migrations' / '015_telegraph_escrow.sql'
_TABLES = ('grants', 'attempts', 'cancellations', 'migration')
_STATEMENTS = (
    'INSERT INTO anjoman_grants (id,actor,merchant,workflow,account_ref,expires,budget,credential_id,intent) VALUES (?,?,?,?,?,?,?,?,?)',
    'SELECT * FROM anjoman_grants WHERE id=?',
    'UPDATE anjoman_grants SET revoked=1 WHERE id=?',
    'SELECT * FROM anjoman_attempts WHERE actor=? AND merchant=? AND request_key=?',
    'SELECT 1 FROM anjoman_cancellations WHERE attempt_id=?',
    'SELECT COALESCE(SUM(held), 0) FROM anjoman_grants',
    'INSERT INTO anjoman_attempts (id,grant_id,actor,merchant,request_key,digest,amount,state,created_at,updated_at,request_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
    'UPDATE anjoman_grants SET held=held+? WHERE id=?',
    'SELECT * FROM anjoman_attempts WHERE id=?',
    "UPDATE anjoman_attempts SET state='dispatching',updated_at=? WHERE id=?",
    'UPDATE anjoman_grants SET held=held-? WHERE id=? AND held>=?',
    'INSERT INTO anjoman_cancellations VALUES (?,?)',
    "UPDATE anjoman_attempts SET state='review',updated_at=?,job_id=? WHERE id=?",
)


class EscrowStoreUnavailable(RuntimeError):
    """Fail closed without exposing connection credentials or database parameters."""


def _schema(value):
    if (not isinstance(value, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,62}', value)
            or value.startswith('pg_') or value == 'information_schema'):
        raise ValueError('A trusted simple schema identifier is required')
    return value


def _engine(raw):
    url = make_url(raw)
    if url.drivername not in ('postgresql', 'postgresql+psycopg'):
        raise ValueError('PostgreSQL with the pinned psycopg driver is required')
    return create_engine(url.set(drivername='postgresql+psycopg'), hide_parameters=True,
                         connect_args={'connect_timeout': 5}, pool_size=2, max_overflow=0,
                         pool_timeout=5, pool_pre_ping=False)


class _Row(dict):
    def __getitem__(self, key):
        return tuple(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


class _Result:
    def __init__(self, result):
        self.result = result
        self.rowcount = result.rowcount

    def fetchone(self):
        row = self.result.mappings().fetchone()
        return None if row is None else _Row(row)


class _PolicyConnection:
    """Only the reviewed base policy's exact statements can reach this driver."""
    def __init__(self, connection, schema, *, write=False):
        self.connection = connection
        self.schema = _schema(schema)
        self.write = write

    def execute(self, sql, params=()):
        normalized = ' '.join(sql.split())
        if normalized not in _STATEMENTS or normalized.count('?') != len(params):
            raise ValueError('Unreviewed escrow statement or parameter count')
        if not self.write and not normalized.startswith('SELECT '):
            raise ValueError('Escrow writes require the canonical lock')
        if normalized == 'INSERT INTO anjoman_cancellations VALUES (?,?)':
            normalized = 'INSERT INTO anjoman_cancellations (attempt_id,cancelled_at) VALUES (?,?)'
        for suffix in _TABLES:
            normalized = normalized.replace('anjoman_' + suffix,
                                            f'"{self.schema}".telegraph_escrow_{suffix}')
        parts = normalized.split('?')
        converted = parts[0] + ''.join(f':p{i}' + part for i, part in enumerate(parts[1:]))
        return _Result(self.connection.execute(text(converted), {f'p{i}': v for i, v in enumerate(params)}))


def _configure(db):
    db.exec_driver_sql("SET LOCAL search_path = pg_catalog")
    db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
    db.exec_driver_sql("SET LOCAL statement_timeout = '10s'")
    db.exec_driver_sql("SET LOCAL idle_in_transaction_session_timeout = '10s'")


def _signature(db, schema):
    """Fingerprint structural guards, excluding restore-dependent object OIDs.

    This detects drift under a trusted DDL owner. It cannot protect against a
    hostile database administrator replacing both guards and the migration row.
    Runtime must use a separate least-privilege role, with no schema ownership.
    """
    queries = (
        """SELECT c.relname, c.relkind, c.relpersistence, c.relrowsecurity, c.relforcerowsecurity,
                  c.relreplident, c.reloptions
           FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           WHERE n.nspname=:schema AND starts_with(c.relname, 'telegraph_escrow_') ORDER BY c.relname""",
        """SELECT c.relname, a.attnum, a.attname, pg_catalog.format_type(a.atttypid,a.atttypmod),
                  a.attnotnull, a.attisdropped, a.attidentity, a.attgenerated,
                  pg_catalog.pg_get_expr(d.adbin,d.adrelid), cn.nspname, co.collname
           FROM pg_catalog.pg_attribute a JOIN pg_catalog.pg_class c ON c.oid=a.attrelid
           JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid=c.oid AND d.adnum=a.attnum
           LEFT JOIN pg_catalog.pg_collation co ON co.oid=a.attcollation
           LEFT JOIN pg_catalog.pg_namespace cn ON cn.oid=co.collnamespace
           WHERE n.nspname=:schema AND starts_with(c.relname, 'telegraph_escrow_') AND a.attnum>0
           ORDER BY c.relname,a.attnum""",
        """SELECT c.relname, k.conname, k.contype, k.convalidated, k.condeferrable, k.condeferred,
                  pg_catalog.pg_get_constraintdef(k.oid, false)
           FROM pg_catalog.pg_constraint k JOIN pg_catalog.pg_class c ON c.oid=k.conrelid
           JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           WHERE n.nspname=:schema AND starts_with(c.relname, 'telegraph_escrow_')
           ORDER BY c.relname,k.conname""",
        """SELECT c.relname, i.indisunique, i.indisvalid, i.indisready, i.indislive,
                  pg_catalog.pg_get_indexdef(i.indexrelid)
           FROM pg_catalog.pg_index i JOIN pg_catalog.pg_class c ON c.oid=i.indexrelid
           JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           WHERE n.nspname=:schema AND starts_with(c.relname, 'telegraph_escrow_') ORDER BY c.relname""",
        """SELECT c.relname, t.tgisinternal, t.tgtype, t.tgenabled, k.conname, pn.nspname, p.proname,
                  CASE WHEN t.tgisinternal THEN '' ELSE pg_catalog.pg_get_triggerdef(t.oid,false) END
           FROM pg_catalog.pg_trigger t JOIN pg_catalog.pg_class c ON c.oid=t.tgrelid
           JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           JOIN pg_catalog.pg_proc p ON p.oid=t.tgfoid
           JOIN pg_catalog.pg_namespace pn ON pn.oid=p.pronamespace
           LEFT JOIN pg_catalog.pg_constraint k ON k.oid=t.tgconstraint
           WHERE n.nspname=:schema AND starts_with(c.relname, 'telegraph_escrow_')
           ORDER BY c.relname,t.tgisinternal,t.tgtype,k.conname,p.proname,t.tgenabled""",
        """SELECT p.proname, pg_catalog.pg_get_functiondef(p.oid)
           FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
           WHERE n.nspname=:schema AND starts_with(p.proname, 'telegraph_escrow_')
           ORDER BY p.proname,pg_catalog.pg_get_functiondef(p.oid)""",
        """SELECT c.relname, p.polname, p.polcmd, p.polpermissive, p.polroles,
                  pg_catalog.pg_get_expr(p.polqual,p.polrelid), pg_catalog.pg_get_expr(p.polwithcheck,p.polrelid)
           FROM pg_catalog.pg_policy p JOIN pg_catalog.pg_class c ON c.oid=p.polrelid
           JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           WHERE n.nspname=:schema AND starts_with(c.relname, 'telegraph_escrow_') ORDER BY c.relname,p.polname""",
    )
    snapshot = [[list(row) for row in db.execute(text(query), {'schema': schema})] for query in queries]
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _verify(db, schema):
    # ACCESS SHARE prevents concurrent ALTER TABLE while this transaction acts.
    names = ', '.join(f'"{schema}".telegraph_escrow_{suffix}' for suffix in _TABLES)
    db.exec_driver_sql(f'LOCK TABLE {names} IN ACCESS SHARE MODE')
    rows = db.execute(text(f'SELECT version,checksum,schema_sha256 FROM "{schema}".telegraph_escrow_migration')).all()
    expected = hashlib.sha256(_MIGRATION.read_bytes()).hexdigest()
    if len(rows) != 1 or tuple(rows[0]) != (1, expected, _signature(db, schema)):
        raise EscrowStoreUnavailable('Escrow schema is missing or differs from the reviewed migration')


def _require_runtime_role(db, schema):
    """Do not run a financial dispatcher with migration/administrator authority."""
    if not db.exec_driver_sql('SELECT current_user = session_user').scalar_one():
        raise EscrowStoreUnavailable('Runtime must authenticate directly as its restricted role')
    roles = db.exec_driver_sql('SELECT rolname,rolsuper,rolcreaterole,rolcreatedb,rolreplication,rolbypassrls '
                              "FROM pg_catalog.pg_roles WHERE pg_catalog.pg_has_role(current_user,oid,'MEMBER')").all()
    for role in roles:
        if any(role[1:]) or role[0].startswith('pg_'):
            raise EscrowStoreUnavailable('Escrow requires a restricted runtime database role and memberships')
        if db.execute(text("SELECT pg_catalog.has_schema_privilege(:r,:s,'CREATE')"),
                      {'r': role[0], 's': schema}).scalar_one():
            raise EscrowStoreUnavailable('Runtime roles must not own or create in the escrow schema')
    # MEMBER catches SET ROLE escalation even through NOINHERIT memberships.
    owners = db.execute(text("""SELECT pg_catalog.pg_has_role(current_user,c.relowner,'MEMBER')
        FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=:s AND starts_with(c.relname,'telegraph_escrow_')
        UNION ALL SELECT pg_catalog.pg_has_role(current_user,p.proowner,'MEMBER')
        FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname=:s AND starts_with(p.proname,'telegraph_escrow_')"""), {'s': schema})
    if any(row[0] for row in owners):
        raise EscrowStoreUnavailable('Runtime role must not inherit migration ownership')
    for role in roles:
        for suffix in _TABLES:
            table = f'"{schema}".telegraph_escrow_{suffix}'
            forbidden = 'INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER' if suffix == 'migration' else 'DELETE,TRUNCATE,TRIGGER'
            if db.execute(text('SELECT pg_catalog.has_table_privilege(:r,:t,:p)'),
                          {'r': role[0], 't': table, 'p': forbidden}).scalar_one():
                raise EscrowStoreUnavailable('Runtime role has excessive escrow permissions')
            mutable = {'grants': {'held', 'revoked'}, 'attempts': {'state', 'updated_at', 'job_id'}}.get(suffix, set())
            columns = db.execute(text("""SELECT a.attname FROM pg_catalog.pg_attribute a
                WHERE a.attrelid=pg_catalog.to_regclass(:t) AND a.attnum>0 AND NOT a.attisdropped
                AND pg_catalog.has_column_privilege(:r,a.attrelid,a.attnum,'UPDATE')"""), {'r': role[0], 't': table})
            if any(row[0] not in mutable for row in columns):
                raise EscrowStoreUnavailable('Runtime role can update immutable escrow columns')


def migrate_escrow(database_url, *, schema='public'):
    """Explicit atomic first migration, never adopt/reset unmanaged old objects."""
    schema = _schema(schema)
    engine = _engine(database_url)
    try:
        with engine.connect().execution_options(isolation_level='READ COMMITTED') as db:
            with db.begin():
                _configure(db)
                db.execute(text('SELECT pg_catalog.pg_advisory_xact_lock(:key)'), {'key': LOCK_ID})
                existing = db.execute(text("""SELECT c.relname FROM pg_catalog.pg_class c
                    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
                    WHERE n.nspname=:schema AND starts_with(c.relname,'telegraph_escrow_')
                    UNION ALL SELECT p.proname FROM pg_catalog.pg_proc p
                    JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
                    WHERE n.nspname=:schema AND starts_with(p.proname,'telegraph_escrow_')"""), {'schema': schema}).all()
                if existing:
                    _verify(db, schema)
                    return
                db.exec_driver_sql(_MIGRATION.read_text().replace('@schema', f'"{schema}"'))
                db.execute(text(f'INSERT INTO "{schema}".telegraph_escrow_migration '
                                '(version,checksum,schema_sha256) VALUES (1,:checksum,:fingerprint)'),
                           {'checksum': hashlib.sha256(_MIGRATION.read_bytes()).hexdigest(),
                            'fingerprint': _signature(db, schema)})
                _verify(db, schema)
    except (SQLAlchemyError, OSError):
        raise EscrowStoreUnavailable('Escrow migration failed; dispatch remains disabled') from None
    finally:
        engine.dispose()


class PostgresEscrowLedger(EscrowLedger):
    """Shared durable holds using the existing policy and one write lock.

    One canonical configured database/schema is mandatory. This lock cannot
    coordinate SQLite, another database or independently configured schemas.
    """
    def __init__(self, database_url, *, schema='public', clock=time.time, allow_privileged_role=False):
        self.schema = _schema(schema)
        if type(allow_privileged_role) is not bool:
            raise ValueError('Privileged inspection requires an explicit boolean')
        self.clock = clock
        # Only explicit isolated migration inspection/tests may opt out. No web
        # configuration or application factory exposes this option.
        self._restricted = not allow_privileged_role
        self.engine = _engine(database_url)
        try:
            with self.connect():
                pass
        except Exception:
            self.close()
            raise

    @contextmanager
    def connect(self, write=False):
        try:
            with self.engine.connect().execution_options(isolation_level='READ COMMITTED') as db:
                with db.begin():
                    if not write:
                        db.exec_driver_sql('SET TRANSACTION READ ONLY')
                    _configure(db)
                    if write:
                        # Separate statement: after waiting, later reads see the
                        # previous writer's commit under READ COMMITTED.
                        db.execute(text('SELECT pg_catalog.pg_advisory_xact_lock(:key)'), {'key': LOCK_ID})
                    _verify(db, self.schema)
                    if self._restricted:
                        _require_runtime_role(db, self.schema)
                    yield _PolicyConnection(db, self.schema, write=write)
        except (SQLAlchemyError, OSError):
            # Includes commit acknowledgement uncertainty. Never retry or POST.
            raise EscrowStoreUnavailable('Escrow store unavailable; reconciliation may be required') from None

    def close(self):
        self.engine.dispose()
