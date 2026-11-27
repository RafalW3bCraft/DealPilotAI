"""Experimental durable reservation of one router plan; no payment is sent.

Both invoice stores must use the same SQLite file. Invoice IDs in the two
stores are not linked business orders. This module cannot identify a matching
purchase represented by different IDs or by another database.
"""
from contextlib import closing
import json
import sqlite3

from .bound_invoices import BoundInvoiceStore
from .errors import PaymentUnverified
from .invoice_protocol import RouterPolicy, _plan, payment_plan


_TABLE = '''CREATE TABLE aevum_router_reservations (
    invoice_id TEXT PRIMARY KEY REFERENCES bound_invoices(id),
    schema_version INTEGER NOT NULL CHECK(schema_version = 1),
    actor TEXT NOT NULL,
    policy_json TEXT NOT NULL,
    plan_json TEXT NOT NULL
)'''
_TRIGGERS = {
    'aevum_router_reservation_no_update': '''CREATE TRIGGER aevum_router_reservation_no_update
        BEFORE UPDATE ON aevum_router_reservations BEGIN
        SELECT RAISE(ABORT, 'Router reservation is immutable'); END''',
    'aevum_router_reservation_no_delete': '''CREATE TRIGGER aevum_router_reservation_no_delete
        BEFORE DELETE ON aevum_router_reservations BEGIN
        SELECT RAISE(ABORT, 'Router reservation cannot be deleted'); END''',
    'aevum_router_reservation_no_replace': '''CREATE TRIGGER aevum_router_reservation_no_replace
        BEFORE INSERT ON aevum_router_reservations WHEN EXISTS (
            SELECT 1 FROM aevum_router_reservations
            WHERE invoice_id = NEW.invoice_id OR rowid = NEW.rowid
        ) BEGIN SELECT RAISE(ABORT, 'Router reservation cannot be replaced'); END''',
}
for _table, _id in (('bound_invoices', 'id'), ('aevum_invoices', 'invoice_id')):
    _TRIGGERS[f'aevum_router_guard_{_table}_update'] = f'''CREATE TRIGGER aevum_router_guard_{_table}_update
        BEFORE UPDATE ON {_table} WHEN EXISTS (
            SELECT 1 FROM aevum_router_reservations WHERE invoice_id = OLD.{_id}
        ) OR EXISTS (
            SELECT 1 FROM aevum_router_reservations WHERE invoice_id = NEW.{_id}
        ) BEGIN SELECT RAISE(ABORT, 'Router reservation blocks alternate invoice state'); END'''
    _TRIGGERS[f'aevum_router_guard_{_table}_delete'] = f'''CREATE TRIGGER aevum_router_guard_{_table}_delete
        BEFORE DELETE ON {_table} WHEN EXISTS (
            SELECT 1 FROM aevum_router_reservations WHERE invoice_id = OLD.{_id}
        ) BEGIN SELECT RAISE(ABORT, 'Router reservation protects invoice'); END'''
    _TRIGGERS[f'aevum_router_guard_{_table}_insert'] = f'''CREATE TRIGGER aevum_router_guard_{_table}_insert
        BEFORE INSERT ON {_table} WHEN EXISTS (
            SELECT 1 FROM aevum_router_reservations WHERE invoice_id = NEW.{_id}
        ) OR EXISTS (
            SELECT 1 FROM {_table} AS victim JOIN aevum_router_reservations AS reservation
            ON reservation.invoice_id = victim.{_id} WHERE victim.rowid = NEW.rowid
        ) BEGIN SELECT RAISE(ABORT, 'Router reservation protects invoice'); END'''


def _ensure_schema(db):
    """Install atomically, rejecting unknown or partial schema and triggers."""
    expected_columns = {
        'bound_invoices': ['id', 'merchant', 'payer', 'actor', 'amount', 'chain',
                           'created_at', 'expires_at', 'status', 'tx_hash'],
        'aevum_invoices': ['invoice_id', 'merchant', 'amount_atomic', 'status', 'tx_hash'],
    }
    for table, columns in expected_columns.items():
        info = list(db.execute(f'PRAGMA table_info({table})'))
        if ([row['name'] for row in info] != columns
                or info[0]['type'].upper() != 'TEXT'
                or [row['name'] for row in info if row['pk']] != [columns[0]]
                or info[0]['pk'] != 1):
            raise PaymentUnverified('Both QDay stores must use compatible schemas in one database')
        # SQLite TEXT PRIMARY KEY permits NULL on ordinary rowid tables.
        identity = columns[0]
        if db.execute(f"SELECT 1 FROM {table} WHERE typeof({identity}) != 'text' OR length(trim({identity})) = 0 LIMIT 1").fetchone():
            raise PaymentUnverified('Historical invoice identifiers require manual review')
        indexes = [row for row in db.execute(f'PRAGMA index_list({table})') if row['origin'] == 'pk']
        if len(indexes) != 1:
            raise PaymentUnverified('Invoice identity index requires manual review')
        key_columns = [row for row in db.execute('SELECT * FROM pragma_index_xinfo(?)',
                                                   (indexes[0]['name'],)) if row['key']]
        if len(key_columns) != 1 or key_columns[0]['name'] != identity or key_columns[0]['coll'] != 'BINARY':
            raise PaymentUnverified('Invoice identity collation requires manual review')
    names = {'aevum_router_reservations': _TABLE, **_TRIGGERS}
    present = {row['name']: row['sql'] for row in db.execute(
        "SELECT name, sql FROM sqlite_master WHERE name LIKE 'aevum_router_%'"
    )}
    if present and present != names:
        raise PaymentUnverified('Router reservation schema requires manual review')
    if not present:
        db.execute(_TABLE)
        for sql in _TRIGGERS.values():
            db.execute(sql)


class RouterDispatchReservations:
    def __init__(self, store: BoundInvoiceStore):
        if not isinstance(store, BoundInvoiceStore):
            raise TypeError('An initialized bound invoice store is required')
        self.store = store

    def reserve(self, invoice_id: str, actor_id: str, policy: RouterPolicy) -> dict:
        """Reserve immutable terms before exposing any calldata, with no release.

        A trusted caller supplies the authenticated actor and reviewed policy.
        This method is not an authentication or consent boundary.
        """
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise PaymentUnverified('An authenticated nonblank actor is required')
        if not isinstance(policy, RouterPolicy):
            raise TypeError('A reviewed router policy is required')
        if policy.min_confirmations < self.store.min_confirmations:
            raise PaymentUnverified('Router policy is below the current confirmation floor')
        policy_json = json.dumps({
            'router': policy.router, 'runtime_sha256': policy.runtime_sha256,
            'token_runtime_sha256': policy.token_runtime_sha256,
            'min_confirmations': policy.min_confirmations,
        }, sort_keys=True, separators=(',', ':'))
        with closing(self.store._connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                _ensure_schema(db)
                invoice = self.store._invoice(db.execute(
                    'SELECT * FROM bound_invoices WHERE id=?', (invoice_id,),
                ).fetchone())
                self.store._authorize(invoice, actor_id)
                if db.execute('SELECT 1 FROM aevum_invoices WHERE invoice_id=?', (invoice_id,)).fetchone():
                    raise PaymentUnverified('Invoice ID exists in the legacy store; review required')
                plan = payment_plan(invoice, policy, now=int(self.store.clock()))
                plan_json = json.dumps(plan, sort_keys=True, separators=(',', ':'), allow_nan=False)
                existing = db.execute(
                    'SELECT schema_version, actor, policy_json, plan_json FROM aevum_router_reservations WHERE invoice_id=?',
                    (invoice_id,),
                ).fetchone()
                if existing:
                    if (existing['schema_version'], existing['actor'], existing['policy_json'], existing['plan_json']) != (1, actor_id, policy_json, plan_json):
                        raise PaymentUnverified('Router reservation conflicts with requested plan')
                else:
                    db.execute('INSERT INTO aevum_router_reservations VALUES (?,1,?,?,?)',
                               (invoice_id, actor_id, policy_json, plan_json))
                db.commit()
                return plan
            except Exception:
                db.rollback()
                raise

    def inspect(self, invoice_id: str, actor_id: str) -> dict:
        """Return retained reservation metadata, including after expiration."""
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise PaymentUnverified('An authenticated nonblank actor is required')
        with closing(self.store._connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='aevum_router_reservations'").fetchone() is None:
                    raise PaymentUnverified('Router reservation not found')
                _ensure_schema(db)
                invoice = self.store._invoice(db.execute(
                    'SELECT * FROM bound_invoices WHERE id=?', (invoice_id,),
                ).fetchone())
                self.store._authorize(invoice, actor_id)
                row = db.execute('SELECT * FROM aevum_router_reservations WHERE invoice_id=?', (invoice_id,)).fetchone()
                if row is None or row['actor'] != actor_id or row['schema_version'] != 1:
                    raise PaymentUnverified('Router reservation not found or incompatible')
                try:
                    policy_data = json.loads(row['policy_json'])
                    policy = RouterPolicy(**policy_data)
                    canonical_policy = json.dumps({
                        'router': policy.router, 'runtime_sha256': policy.runtime_sha256,
                        'token_runtime_sha256': policy.token_runtime_sha256,
                        'min_confirmations': policy.min_confirmations,
                    }, sort_keys=True, separators=(',', ':'))
                    plan = _plan(invoice, policy)
                    canonical_plan = json.dumps(plan, sort_keys=True, separators=(',', ':'), allow_nan=False)
                    if row['policy_json'] != canonical_policy or row['plan_json'] != canonical_plan:
                        raise ValueError('Retained policy or plan differs from invoice')
                except (ValueError, TypeError, KeyError) as exc:
                    raise PaymentUnverified('Retained router reservation is malformed or inconsistent') from exc
                db.commit()
                return {'invoice_id': invoice_id, 'schema_version': 1, 'policy': policy_data,
                        'commitment': plan['commitment'], 'deadline': plan['deadline'],
                        'state': 'reserved', 'settlement_journaled': False}
            except Exception:
                db.rollback()
                raise
