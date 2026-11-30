"""Durable Anjoman escrow reservations. This module cannot make payments.

Account references are application identifiers, not API keys. No provider
response is treated as settlement and unresolved reservations remain held.
"""
import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

from .anjoman_chat import prepare_price_request, prepare_shipping_request
from .credentials import is_credential_id
from .errors import AuthorizationDenied, BudgetExceeded, PaymentRejected


def _request(symbol, amount):
    if type(amount) is not int or not 0 < amount <= 50000:
        raise BudgetExceeded('Per-request ceiling is 0.05 USDC')
    payload = prepare_price_request(symbol, f'{amount // 1000000}.{amount % 1000000:06d}')
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return payload, digest


def _shipping_request(origin, destination, weight_kg, amount):
    if type(amount) is not int or not 0 < amount <= 50000:
        raise BudgetExceeded('Per-request ceiling is 0.05 USDC')
    return prepare_shipping_request(origin, destination, weight_kg,
                                    f'{amount // 1000000}.{amount % 1000000:06d}')


def _canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False)


class EscrowLedger:
    def __init__(self, path, *, clock=time.time):
        self.path = str(path)
        if self.path == ':memory:' or self.path.startswith('file:'):
            raise ValueError('A durable database path is required')
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        with self.connect(True) as db:
            # execute(), unlike executescript(), preserves the migration lock.
            statements = ('''
                CREATE TABLE IF NOT EXISTS anjoman_grants (
                    id TEXT PRIMARY KEY, actor TEXT NOT NULL, merchant TEXT NOT NULL,
                    workflow TEXT NOT NULL, account_ref TEXT NOT NULL,
                    expires INTEGER NOT NULL, budget INTEGER NOT NULL CHECK(budget>0),
                    held INTEGER NOT NULL DEFAULT 0 CHECK(held>=0 AND held<=budget),
                    revoked INTEGER NOT NULL DEFAULT 0, credential_id TEXT)''', '''
                CREATE TABLE IF NOT EXISTS anjoman_attempts (
                    id TEXT PRIMARY KEY, grant_id TEXT NOT NULL REFERENCES anjoman_grants(id),
                    actor TEXT NOT NULL, merchant TEXT NOT NULL, request_key TEXT NOT NULL,
                    digest TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0 AND amount<=50000),
                    state TEXT NOT NULL CHECK(state IN ('reserved','dispatching','review')),
                    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
                    UNIQUE(actor, merchant, request_key))''', '''
                CREATE TABLE IF NOT EXISTS anjoman_cancellations (
                    attempt_id TEXT PRIMARY KEY REFERENCES anjoman_attempts(id),
                    cancelled_at INTEGER NOT NULL)''', '''
                CREATE TRIGGER IF NOT EXISTS anjoman_cancellations_no_update
                BEFORE UPDATE ON anjoman_cancellations
                BEGIN SELECT RAISE(ABORT, 'Cancellation is immutable'); END''', '''
                CREATE TRIGGER IF NOT EXISTS anjoman_cancellations_no_delete
                BEFORE DELETE ON anjoman_cancellations
                BEGIN SELECT RAISE(ABORT, 'Cancellation is immutable'); END''')
            for statement in statements:
                db.execute(statement)
            grant_columns = {row[1] for row in db.execute('PRAGMA table_info(anjoman_grants)')}
            if 'credential_id' not in grant_columns:
                db.execute('ALTER TABLE anjoman_grants ADD COLUMN credential_id TEXT')
            if 'intent' not in grant_columns:
                db.execute("ALTER TABLE anjoman_grants ADD COLUMN intent TEXT NOT NULL DEFAULT 'CRYPTO_PRICE_USD'")
            db.execute('''CREATE TRIGGER IF NOT EXISTS anjoman_grant_intent_immutable
                       BEFORE UPDATE OF intent ON anjoman_grants
                       WHEN NEW.intent IS NOT OLD.intent
                       BEGIN SELECT RAISE(ABORT, 'Grant intent is immutable'); END''')
            columns = {row[1] for row in db.execute('PRAGMA table_info(anjoman_attempts)')}
            if 'job_id' not in columns:
                db.execute('ALTER TABLE anjoman_attempts ADD COLUMN job_id TEXT')
            if 'request_json' not in columns:
                db.execute('ALTER TABLE anjoman_attempts ADD COLUMN request_json TEXT')
            db.execute('CREATE UNIQUE INDEX IF NOT EXISTS anjoman_job_id ON anjoman_attempts(job_id)')

    @contextmanager
    def connect(self, write=False):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            if write:
                db.execute('BEGIN IMMEDIATE')
            yield db
            if write:
                db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _binding(value):
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise ValueError('A bounded nonempty identifier is required')
        return value

    @staticmethod
    def _owned(row, actor, merchant):
        if row is None or row['actor'] != actor or row['merchant'] != merchant:
            raise AuthorizationDenied('Grant or attempt not found')
        return row

    def authorize(self, *, actor, merchant, workflow, account_ref, expires, budget, credential_id,
                  intent='CRYPTO_PRICE_USD'):
        if not isinstance(intent, str) or intent not in ('CRYPTO_PRICE_USD', 'SHIP_RATE_ETA_GENERAL'):
            raise ValueError('Only reviewed price or shipping intent grants are supported')
        if not is_credential_id(credential_id):
            raise ValueError('A canonical credential digest is required')
        for value in (actor, merchant, workflow, account_ref):
            self._binding(value)
        if type(expires) is not int or not self.clock() < expires <= self.clock() + 86400:
            raise ValueError('Grant must expire within 24 hours')
        if type(budget) is not int or not 0 < budget <= 50000:
            raise BudgetExceeded('Aggregate grant ceiling is 0.05 USDC')
        identifier = uuid4().hex
        with self.connect(True) as db:
            db.execute('INSERT INTO anjoman_grants '
                       '(id,actor,merchant,workflow,account_ref,expires,budget,credential_id,intent) VALUES (?,?,?,?,?,?,?,?,?)',
                       (identifier, actor, merchant, workflow, account_ref, expires, budget, credential_id, intent))
        return identifier

    def revoke(self, grant_id, *, actor, merchant):
        with self.connect(True) as db:
            self._owned(db.execute('SELECT * FROM anjoman_grants WHERE id=?',
                                   (grant_id,)).fetchone(), actor, merchant)
            db.execute('UPDATE anjoman_grants SET revoked=1 WHERE id=?', (grant_id,))

    def reserve(self, grant_id, *, actor, merchant, workflow, account_ref, key, symbol, amount):
        payload, _ = _request(symbol, amount)
        return self._reserve_payload(grant_id, actor=actor, merchant=merchant, workflow=workflow,
                                     account_ref=account_ref, key=key, payload=payload, amount=amount)

    def reserve_shipping(self, grant_id, *, actor, merchant, workflow, account_ref, key,
                         origin, destination, weight_kg, amount):
        payload = _shipping_request(origin, destination, weight_kg, amount)
        return self._reserve_payload(grant_id, actor=actor, merchant=merchant, workflow=workflow,
                                     account_ref=account_ref, key=key, payload=payload, amount=amount)

    def _reserve_payload(self, grant_id, *, actor, merchant, workflow, account_ref, key, payload, amount):
        self._binding(key)
        # Build from integer units so the digest binds the exact outgoing payload.
        encoded = _canonical(payload)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        with self.connect(True) as db:
            grant = self._owned(db.execute('SELECT * FROM anjoman_grants WHERE id=?',
                                          (grant_id,)).fetchone(), actor, merchant)
            if grant['workflow'] != workflow or grant['account_ref'] != account_ref:
                raise AuthorizationDenied('Workflow or account does not match grant')
            if grant['intent'] != payload['intent']:
                raise AuthorizationDenied('Intent does not match grant')
            existing = db.execute('SELECT * FROM anjoman_attempts WHERE actor=? AND merchant=? AND request_key=?',
                                  (actor, merchant, key)).fetchone()
            if existing:
                if existing['grant_id'] != grant_id or existing['digest'] != digest:
                    raise PaymentRejected('Idempotency key is bound to another request')
                if db.execute('SELECT 1 FROM anjoman_cancellations WHERE attempt_id=?',
                              (existing['id'],)).fetchone():
                    raise PaymentRejected('Cancelled request cannot be retried')
                return dict(existing), False
            if grant['revoked'] or grant['expires'] <= self.clock():
                raise AuthorizationDenied('Grant expired or revoked')
            if grant['held'] + amount > grant['budget']:
                raise BudgetExceeded('Aggregate grant exhausted')
            total_held = db.execute('SELECT COALESCE(SUM(held), 0) FROM anjoman_grants').fetchone()[0]
            if total_held + amount > 50000:
                raise BudgetExceeded('Global reservation ceiling is 0.05 USDC')
            identifier, now = uuid4().hex, int(self.clock())
            db.execute('''INSERT INTO anjoman_attempts
                       (id,grant_id,actor,merchant,request_key,digest,amount,state,created_at,updated_at,request_json)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
                       (identifier, grant_id, actor, merchant, key, digest, amount, 'reserved', now, now, encoded))
            db.execute('UPDATE anjoman_grants SET held=held+? WHERE id=?', (amount, grant_id))
            return dict(db.execute('SELECT * FROM anjoman_attempts WHERE id=?', (identifier,)).fetchone()), True

    def begin_dispatch(self, attempt_id, *, actor, merchant, symbol, amount, credential_id=None):
        """Record the boundary before I/O; never take over an interrupted attempt."""
        payload, _ = _request(symbol, amount)
        return self._begin_dispatch(attempt_id, actor=actor, merchant=merchant, payload=payload,
                                    amount=amount, credential_id=credential_id, allow_legacy=True)

    def begin_shipping_dispatch(self, attempt_id, *, actor, merchant, origin, destination,
                                weight_kg, amount, credential_id=None):
        payload = _shipping_request(origin, destination, weight_kg, amount)
        return self._begin_dispatch(attempt_id, actor=actor, merchant=merchant, payload=payload,
                                    amount=amount, credential_id=credential_id, allow_legacy=False)

    def _begin_dispatch(self, attempt_id, *, actor, merchant, payload, amount, credential_id, allow_legacy):
        encoded = _canonical(payload)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        with self.connect(True) as db:
            attempt = self._owned(db.execute('SELECT * FROM anjoman_attempts WHERE id=?',
                                            (attempt_id,)).fetchone(), actor, merchant)
            if attempt['state'] != 'reserved':
                raise PaymentRejected('Attempt already dispatched; reconciliation required')
            if db.execute('SELECT 1 FROM anjoman_cancellations WHERE attempt_id=?', (attempt_id,)).fetchone():
                raise PaymentRejected('Cancelled request cannot be dispatched')
            if attempt['digest'] != digest or attempt['amount'] != amount:
                raise AuthorizationDenied('Dispatch payload differs from reserved request')
            if (attempt['request_json'] != encoded
                    and (attempt['request_json'] is not None or not allow_legacy)):
                raise AuthorizationDenied('Persisted request does not match dispatch payload')
            grant = db.execute('SELECT * FROM anjoman_grants WHERE id=?', (attempt['grant_id'],)).fetchone()
            if grant['intent'] != payload['intent']:
                raise AuthorizationDenied('Intent does not match grant')
            if not is_credential_id(credential_id) or grant['credential_id'] != credential_id:
                raise AuthorizationDenied('Configured credential does not match grant')
            if grant['revoked'] or grant['expires'] <= self.clock():
                raise AuthorizationDenied('Grant expired or revoked before dispatch')
            total_held = db.execute('SELECT COALESCE(SUM(held), 0) FROM anjoman_grants').fetchone()[0]
            if total_held > 50000:
                raise BudgetExceeded('Global reservation ceiling exceeded; reconciliation required')
            db.execute("UPDATE anjoman_attempts SET state='dispatching',updated_at=? WHERE id=?",
                       (int(self.clock()), attempt_id))
        return payload

    def cancel_reserved(self, attempt_id, *, actor, merchant):
        """Release only a reservation that has never crossed the dispatch boundary."""
        with self.connect(True) as db:
            attempt = self._owned(db.execute('SELECT * FROM anjoman_attempts WHERE id=?',
                                             (attempt_id,)).fetchone(), actor, merchant)
            if db.execute('SELECT 1 FROM anjoman_cancellations WHERE attempt_id=?', (attempt_id,)).fetchone():
                return False
            if attempt['state'] != 'reserved':
                raise PaymentRejected('Dispatched attempt requires reconciliation')
            changed = db.execute('UPDATE anjoman_grants SET held=held-? WHERE id=? AND held>=?',
                                 (attempt['amount'], attempt['grant_id'], attempt['amount'])).rowcount
            if changed != 1:
                raise PaymentRejected('Reservation ledger is inconsistent')
            db.execute('INSERT INTO anjoman_cancellations VALUES (?,?)', (attempt_id, int(self.clock())))
            return True

    def require_review(self, attempt_id, *, actor, merchant, job_id=None):
        if job_id is not None:
            try:
                if not isinstance(job_id, str) or str(UUID(job_id)) != job_id:
                    raise ValueError('invalid job ID')
            except (ValueError, AttributeError):
                raise ValueError('Job ID must be a canonical UUID') from None
        with self.connect(True) as db:
            attempt = self._owned(db.execute('SELECT * FROM anjoman_attempts WHERE id=?',
                                            (attempt_id,)).fetchone(), actor, merchant)
            if attempt['state'] != 'dispatching':
                raise PaymentRejected('Attempt has not started dispatch')
            db.execute("UPDATE anjoman_attempts SET state='review',updated_at=?,job_id=? WHERE id=?",
                       (int(self.clock()), job_id, attempt_id))

    def lookup_job(self, attempt_id, *, actor, merchant, credential_id):
        """Return a correlated job for read-only recovery, never spending authority."""
        with self.connect() as db:
            attempt = self._owned(db.execute('SELECT * FROM anjoman_attempts WHERE id=?',
                                             (attempt_id,)).fetchone(), actor, merchant)
            grant = db.execute('SELECT * FROM anjoman_grants WHERE id=?',
                               (attempt['grant_id'],)).fetchone()
            if (not is_credential_id(credential_id) or grant is None
                    or grant['credential_id'] != credential_id):
                raise AuthorizationDenied('Configured credential does not match grant')
            if attempt['state'] != 'review' or not attempt['job_id']:
                raise PaymentRejected('No correlated job is available; reconcile manually')
            return attempt['job_id']

    def status(self, attempt_id, *, actor, merchant):
        with self.connect() as db:
            result = dict(self._owned(db.execute('SELECT * FROM anjoman_attempts WHERE id=?',
                                                (attempt_id,)).fetchone(), actor, merchant))
            if db.execute('SELECT 1 FROM anjoman_cancellations WHERE attempt_id=?', (attempt_id,)).fetchone():
                result['state'] = 'cancelled'
            return result
