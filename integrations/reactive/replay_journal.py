"""Durable at-most-once claims for Reactive callback processing.

This is a local building block, not an authenticated worker. Callers must
verify chain provenance, deployment configuration and actor authorization
before claiming an event. A claim survives a crash and is never retried by this
module, because the model request may already have incurred a cost.
"""

import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from .callback_evidence import CallbackEvidence, TEST_CHAINS


class EventClaimError(ValueError):
    """A claim is invalid, conflicts with an existing claim or is not owned."""


def _hex(value, size):
    if not isinstance(value, str) or not re.fullmatch(rf'0x[0-9a-fA-F]{{{size * 2}}}', value):
        raise EventClaimError('Invalid event identity')
    return value.lower()


def _owner(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@-]{0,127}', value):
        raise EventClaimError('Invalid owner identifier')
    return value


class CallbackJournal:
    """Record claims before any model call. Does not authenticate its caller."""

    def __init__(self, path, *, clock=time.time):
        self.path = str(path)
        if self.path == ':memory:' or self.path.startswith('file:'):
            raise ValueError('A durable database path is required')
        if not Path(self.path).parent.is_dir():
            raise ValueError('Database directory must already exist')
        self.clock = clock
        with self._connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS reactive_callback_claims (
                chain_id INTEGER NOT NULL, contract TEXT NOT NULL, event_id TEXT NOT NULL,
                tx_hash TEXT NOT NULL, block_hash TEXT NOT NULL, log_index INTEGER NOT NULL,
                sku_hash TEXT NOT NULL, reference_cents TEXT NOT NULL, observed_cents TEXT NOT NULL,
                actor TEXT NOT NULL, merchant TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('claimed','completed','review')),
                claimed_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
                PRIMARY KEY(chain_id, contract, event_id))''')

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _identity(chain_id, contract, event_id):
        if type(chain_id) is not int or chain_id not in TEST_CHAINS:
            raise EventClaimError('Unsupported destination chain')
        contract, event_id = _hex(contract, 20), _hex(event_id, 32)
        if contract == '0x' + '00' * 20:
            raise EventClaimError('Invalid destination contract')
        return chain_id, contract, event_id

    def claim(self, event, *, chain_id, contract, actor, merchant):
        """Return True once only; duplicate events return False, conflicts fail closed."""
        if not isinstance(event, CallbackEvidence):
            raise EventClaimError('Verified callback observation required')
        identity = self._identity(chain_id, contract, event.event_id)
        actor, merchant = _owner(actor), _owner(merchant)
        tx, block, sku = _hex(event.tx_hash, 32), _hex(event.block_hash, 32), _hex(event.sku_hash, 32)
        if (type(event.log_index) is not int or not 0 <= event.log_index < 2**63
                or type(event.reference_cents) is not int or not 0 <= event.reference_cents < 2**256
                or type(event.observed_cents) is not int or not event.reference_cents < event.observed_cents < 2**256
                or type(event.confirmations) is not int or event.confirmations < 1):
            raise EventClaimError('Invalid callback data')
        binding = (tx, block, event.log_index, sku, str(event.reference_cents), str(event.observed_cents), actor, merchant)
        now = int(self.clock())
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM reactive_callback_claims WHERE chain_id=? AND contract=? AND event_id=?',
                             identity).fetchone()
            if old:
                old_binding = tuple(old[key] for key in ('tx_hash', 'block_hash', 'log_index', 'sku_hash',
                                                          'reference_cents', 'observed_cents', 'actor', 'merchant'))
                if old_binding != binding:
                    raise EventClaimError('Event claim conflicts with existing evidence or owner')
                return False
            db.execute('INSERT INTO reactive_callback_claims VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (*identity, *binding, 'claimed', now, now))
            return True

    def finish(self, *, chain_id, contract, event_id, actor, merchant, success):
        """Record completion or uncertainty; neither state can be retried here."""
        identity = self._identity(chain_id, contract, event_id)
        actor, merchant = _owner(actor), _owner(merchant)
        if type(success) is not bool:
            raise EventClaimError('Explicit outcome required')
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM reactive_callback_claims WHERE chain_id=? AND contract=? AND event_id=?',
                             identity).fetchone()
            if row is None or row['actor'] != actor or row['merchant'] != merchant or row['state'] != 'claimed':
                raise EventClaimError('Claim not found or unavailable')
            db.execute('UPDATE reactive_callback_claims SET state=?,updated_at=? '
                       'WHERE chain_id=? AND contract=? AND event_id=?',
                       ('completed' if success else 'review', int(self.clock()), *identity))

    def status(self, *, chain_id, contract, event_id, actor, merchant):
        identity = self._identity(chain_id, contract, event_id)
        actor, merchant = _owner(actor), _owner(merchant)
        with self._connect() as db:
            row = db.execute('SELECT state,actor,merchant FROM reactive_callback_claims '
                             'WHERE chain_id=? AND contract=? AND event_id=?', identity).fetchone()
        if row is None or row['actor'] != actor or row['merchant'] != merchant:
            raise EventClaimError('Claim not found or unavailable')
        return row['state']
