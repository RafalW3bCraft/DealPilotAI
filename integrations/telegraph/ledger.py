"""Versioned, durable spend grants and attempts; no configuration grants consent.

Amounts are integer USDC units. A signing boundary is irreversible without
reconciliation: a crashed worker never takes over another signed attempt.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from .errors import AuthorizationDenied, BudgetExceeded, PaymentRejected

TEST_NETWORKS = {'eip155:11155111', 'eip155:84532'}


class SpendingLedger:
    def __init__(self, path, *, clock=time.time):
        self.path = str(path)
        if self.path == ':memory:':
            raise ValueError('A durable database is required')
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS telegraph_schema_versions (
                    version INTEGER PRIMARY KEY, applied_at INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS telegraph_authorizations (
                    id TEXT PRIMARY KEY, actor TEXT NOT NULL, merchant TEXT NOT NULL,
                    workflow TEXT NOT NULL, intent TEXT NOT NULL, network TEXT NOT NULL,
                    asset TEXT NOT NULL, recipient TEXT NOT NULL, payer TEXT NOT NULL,
                    expires INTEGER NOT NULL, limit_atomic INTEGER NOT NULL CHECK(limit_atomic>0),
                    held INTEGER NOT NULL DEFAULT 0 CHECK(held>=0),
                    spent INTEGER NOT NULL DEFAULT 0 CHECK(spent>=0),
                    revoked INTEGER NOT NULL DEFAULT 0,
                    CHECK(held+spent<=limit_atomic));
                CREATE TABLE IF NOT EXISTS telegraph_attempts (
                    id TEXT PRIMARY KEY, grant_id TEXT NOT NULL REFERENCES telegraph_authorizations(id),
                    actor TEXT NOT NULL, merchant TEXT NOT NULL, workflow TEXT NOT NULL,
                    request_key TEXT NOT NULL, digest TEXT NOT NULL,
                    amount INTEGER NOT NULL CHECK(amount>0 AND amount<=50000),
                    state TEXT NOT NULL, delivery TEXT NOT NULL DEFAULT 'pending',
                    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
                    reason TEXT, evidence TEXT, receipt_identity TEXT UNIQUE,
                    payment_snapshot TEXT,
                    UNIQUE(merchant,actor,request_key));
                INSERT OR IGNORE INTO telegraph_schema_versions VALUES(1, unixepoch());
            ''')

            columns={row[1] for row in db.execute('PRAGMA table_info(telegraph_attempts)')}
            if 'payment_snapshot' not in columns:
                db.execute('ALTER TABLE telegraph_attempts ADD COLUMN payment_snapshot TEXT')
            db.execute('INSERT OR IGNORE INTO telegraph_schema_versions VALUES(2,unixepoch())')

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

    def authorize(self, *, actor, merchant, workflow, intent, network, asset,
                  recipient, payer, expires, limit):
        for field in (actor, merchant, workflow, intent):
            if not isinstance(field, str) or not 1 <= len(field.strip()) <= 200:
                raise ValueError('Invalid authorization binding')
        if network not in TEST_NETWORKS or intent != 'CRYPTO_PRICE_USD':
            raise AuthorizationDenied('Unsupported network or intent')
        for address in (asset, recipient, payer):
            if not isinstance(address, str) or not re.fullmatch(r'0x[0-9a-fA-F]{40}', address):
                raise ValueError('Invalid authorization address')
        if type(limit) is not int or not 0 < limit <= 2**53:
            raise ValueError('Explicit positive aggregate limit required')
        if type(expires) is not int or not self.clock() < expires <= self.clock()+86400:
            raise ValueError('Authorization must expire within 24 hours')
        identifier = uuid4().hex
        with self.connect(True) as db:
            db.execute('''INSERT INTO telegraph_authorizations
                (id,actor,merchant,workflow,intent,network,asset,recipient,payer,expires,limit_atomic)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                (identifier,actor,merchant,workflow,intent,network,asset.lower(),
                 recipient.lower(),payer.lower(),expires,limit))
        return identifier

    @staticmethod
    def _owned(row, actor, merchant):
        if row is None or row['actor'] != actor or row['merchant'] != merchant:
            raise AuthorizationDenied('Authorization or attempt not found')
        return dict(row)

    def authorization(self, identifier, actor, merchant):
        with self.connect() as db:
            return self._owned(db.execute('SELECT * FROM telegraph_authorizations WHERE id=?',
                               (identifier,)).fetchone(), actor, merchant)

    def revoke(self, identifier, actor, merchant):
        with self.connect(True) as db:
            self._owned(db.execute('SELECT * FROM telegraph_authorizations WHERE id=?',
                        (identifier,)).fetchone(), actor, merchant)
            db.execute('UPDATE telegraph_authorizations SET revoked=1 WHERE id=?',(identifier,))

    def find(self, actor, merchant, key, digest):
        with self.connect() as db:
            row = db.execute('''SELECT * FROM telegraph_attempts
                WHERE actor=? AND merchant=? AND request_key=?''',(actor,merchant,key)).fetchone()
            if row and row['digest'] != digest:
                raise PaymentRejected('Idempotency key is bound to another request')
            return dict(row) if row else None

    def status(self, identifier, actor, merchant):
        with self.connect() as db:
            return self._owned(db.execute('SELECT * FROM telegraph_attempts WHERE id=?',
                               (identifier,)).fetchone(),actor,merchant)

    def reserve(self, grant_id, *, actor, merchant, workflow, key, digest, amount, payment_snapshot=None):
        if not isinstance(key,str) or not 1 <= len(key) <= 200:
            raise ValueError('Idempotency key is required')
        if type(amount) is not int or not 0 < amount <= 50000:
            raise BudgetExceeded('Per-purchase ceiling is 0.05 USDC')
        with self.connect(True) as db:
            grant = self._owned(db.execute('SELECT * FROM telegraph_authorizations WHERE id=?',
                                          (grant_id,)).fetchone(),actor,merchant)
            row = db.execute('''SELECT * FROM telegraph_attempts
                WHERE actor=? AND merchant=? AND request_key=?''',(actor,merchant,key)).fetchone()
            if row:
                if (row['digest'],row['grant_id'],row['workflow']) != (digest,grant_id,workflow):
                    raise PaymentRejected('Idempotency key is bound to another request')
                return dict(row), False
            if grant['revoked'] or grant['expires'] <= self.clock() or grant['workflow'] != workflow:
                raise AuthorizationDenied('Authorization expired, revoked or wrong workflow')
            if grant['held']+grant['spent']+amount > grant['limit_atomic']:
                raise BudgetExceeded('Aggregate authorization exhausted')
            if payment_snapshot is not None:
                expected={'network':grant['network'],'asset':grant['asset'],'recipient':grant['recipient'],
                          'payer':grant['payer'],'amount':amount}
                if any(payment_snapshot.get(k)!=v for k,v in expected.items()):
                    raise AuthorizationDenied('Payment snapshot differs from grant')
                deadline=payment_snapshot.get('deadline')
                if type(deadline) not in (int,float) or not self.clock()<deadline<=grant['expires']:
                    raise AuthorizationDenied('Payment deadline is invalid')
            identifier,now = uuid4().hex,int(self.clock())
            db.execute('''INSERT INTO telegraph_attempts
                (id,grant_id,actor,merchant,workflow,request_key,digest,amount,state,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,?,'reserved',?,?)''',
                (identifier,grant_id,actor,merchant,workflow,key,digest,amount,now,now))
            db.execute('UPDATE telegraph_attempts SET payment_snapshot=? WHERE id=?',
                       (json.dumps(payment_snapshot,sort_keys=True) if payment_snapshot is not None else None,identifier))
            db.execute('UPDATE telegraph_authorizations SET held=held+? WHERE id=?',(amount,grant_id))
            return dict(db.execute('SELECT * FROM telegraph_attempts WHERE id=?',(identifier,)).fetchone()),True

    def start_signing(self, identifier):
        with self.connect(True) as db:
            row = db.execute('SELECT * FROM telegraph_attempts WHERE id=?',(identifier,)).fetchone()
            if not row or row['state'] != 'reserved':
                raise PaymentRejected('Attempt already executed; reconciliation required')
            grant = db.execute('SELECT * FROM telegraph_authorizations WHERE id=?',(row['grant_id'],)).fetchone()
            snapshot=json.loads(row['payment_snapshot']) if row['payment_snapshot'] else None
            if not snapshot or snapshot['deadline'] <= self.clock():
                raise AuthorizationDenied('Reserved payment has no valid signing deadline')
            if grant['revoked'] or grant['expires'] <= self.clock():
                raise AuthorizationDenied('Authorization expired or revoked before signing')
            db.execute("UPDATE telegraph_attempts SET state='signing',updated_at=? WHERE id=?",
                       (int(self.clock()),identifier))

    def review(self, identifier, reason):
        with self.connect(True) as db:
            db.execute("""UPDATE telegraph_attempts SET state='requires_review',reason=?,updated_at=?
                WHERE id=? AND state IN ('reserved','signing','requires_review')""",
                (str(reason)[:200],int(self.clock()),identifier))

    def settle(self, identifier, evidence):
        # Only the trusted verifier may call this boundary. Provider HTTP status is insufficient.
        identity = evidence.get('receipt_hash')
        if not isinstance(identity,str) or not identity:
            raise PaymentRejected('Verified provider receipt identity required')
        with self.connect(True) as db:
            row = db.execute('SELECT * FROM telegraph_attempts WHERE id=?',(identifier,)).fetchone()
            serialized=json.dumps(evidence,sort_keys=True)
            if row and row['state']=='settled' and row['evidence']==serialized:
                return
            if not row or row['state'] not in ('signing','requires_review'):
                raise PaymentRejected('Invalid settlement transition')
            try:
                db.execute("""UPDATE telegraph_attempts SET state='settled',evidence=?,receipt_identity=?,
                    updated_at=? WHERE id=?""",(serialized,identity,int(self.clock()),identifier))
            except sqlite3.IntegrityError:
                raise PaymentRejected('Consumption receipt already claimed') from None
            db.execute('UPDATE telegraph_authorizations SET held=held-?,spent=spent+? WHERE id=?',
                       (row['amount'],row['amount'],row['grant_id']))

    def deliver(self, identifier):
        with self.connect(True) as db:
            if db.execute("""UPDATE telegraph_attempts SET delivery='delivered',updated_at=?
                WHERE id=? AND state='settled'""",(int(self.clock()),identifier)).rowcount != 1:
                raise PaymentRejected('Delivery requires verified settlement')
