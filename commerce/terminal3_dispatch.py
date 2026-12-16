"""Internal one-shot budget checks with durable, conservative credit accounting.

There is no live adapter. The trusted adapter must authenticate the website
session, verify the DID binding, scoped delegation, contract and attestation,
and independently validate activity receipts. No public input is accepted as
proof. Credit units are integers supplied by that adapter's approved policy.
"""
import asyncio
from dataclasses import dataclass
from pathlib import Path
import re
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from commerce.terminal3_consent import _migrate


def migrate_dispatch(engine):
    """Explicit additive PostgreSQL migration after migrate_consents()."""
    migration = Path(__file__).resolve().parents[1] / 'migrations/019_terminal3_dispatch.sql'
    _migrate(engine, migration, 19, 'terminal3_dispatch')
    _migrate(engine, migration.with_name('020_terminal3_unsent.sql'), 20, 'terminal3_dispatch')
    _migrate(engine, migration.with_name('021_terminal3_presend.sql'), 21, 'terminal3_dispatch')


@dataclass(frozen=True)
class VerifiedAccess:
    """Trusted local verifier output binding session, subject, tenant, agent and check-only grant."""
    actor: str
    organization_id: str
    agent_did: str
    commitment: str
    binding_digest: str
    expires_at: int


@dataclass(frozen=True)
class CheckRequest:
    """Local correlation context. Only commitment is a WASI check argument."""
    request_id: str
    agent_did: str
    commitment: str
    binding_digest: str
    expires_at: int
    reserved: int


@dataclass(frozen=True)
class VerifiedReceipt:
    """Adapter-verified check and cost, with a unique hash of authenticated evidence."""
    request: CheckRequest
    evidence_digest: str
    credits: int
    allowed: bool


def _digest(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def _request(row):
    return CheckRequest(row['request_id'], row['agent_did'], row['commitment'], row['binding_digest'],
                        row['expires_at'], row['reserved'])


def _result(row, *, current=False):
    allowed = row['allowed'] if current else None
    state = 'completed' if allowed is not None else 'withheld'
    if row['expired_unsent'] or row['send_phase'] == 'blocked':
        state = 'unsubmitted'
    elif row['charged'] is None:
        state = 'uncertain'
    return {'state': state, 'request_id': row['request_id'], 'allowed': allowed}


class BudgetChecks:
    """Server-configured lifetime cap per agent, at most one unresolved call per agent.

    authorize() must be a fast local verification under the quote lock. Async
    check() must enforce the exact binding, expiry, operation and maximum charge
    at execution. lookup() is strictly read-only. Both must honor cancellation.
    No network call takes place inside a database transaction.
    """
    timeout_seconds = 15

    def __init__(self, consents, adapter, *, credit_limit, per_check):
        if (type(credit_limit) is not int or type(per_check) is not int
                or not 0 < per_check <= credit_limit <= 2**63 - 1):
            raise ValueError('A positive and bounded credit policy is required')
        self.consents = consents
        self.reservations = consents.reservations
        self.adapter = adapter
        self.credit_limit = credit_limit
        self.per_check = per_check

    def _access(self, conn, actor, quote_id):
        consent = self.consents._checked_row(conn, actor, quote_id)
        context = dict(actor=actor, organization_id=consent['organization_id'],
                       agent_did=consent['agent_did'], commitment=consent['commitment'])
        try:
            access = self.adapter.authorize(**context)
        except Exception:
            raise PermissionError('Access verification unavailable') from None
        now = int(self.reservations.clock())
        if (type(access) is not VerifiedAccess or not _digest(access.binding_digest)
                or any(getattr(access, key) != value for key, value in context.items())
                or type(access.expires_at) is not int
                or not consent['consented_at'] <= now < min(consent['expires_at'], access.expires_at)):
            raise PermissionError('Current verified access required')
        return access, now, min(consent['expires_at'], access.expires_at)

    @staticmethod
    def _current(row, access, now):
        return (row['binding_digest'] == access.binding_digest and row['agent_did'] == access.agent_did
                and row['commitment'] == access.commitment
                and (row['recorded_at'] or row['claimed_at']) <= now < row['expires_at'])

    def _claim(self, actor, quote_id):
        with self.reservations.engine.begin() as conn:
            # Serialize totals across all merchants sharing this configured agent.
            conn.execute(text('SELECT pg_advisory_xact_lock(482916276, hashtext(:agent))'),
                         {'agent': self.consents.agent_did})
            access, now, expiry = self._access(conn, actor, quote_id)
            existing = self._read(conn, actor, quote_id)
            if existing:
                return None, _result(existing, current=self._current(existing, access, now))
            totals = conn.execute(text("""
                SELECT coalesce(sum(coalesce(charged, reserved)), 0) AS cost,
                       count(*) FILTER (WHERE charged IS NULL) AS unresolved
                FROM terminal3_dispatch WHERE agent_did=:agent
            """), {'agent': access.agent_did}).one()
            if totals.unresolved or totals.cost + self.per_check > self.credit_limit:
                raise PermissionError('Credit or concurrency limit reached')
            row = conn.execute(text("""
                INSERT INTO terminal3_dispatch
                  (quote_id, request_id, agent_did, commitment, binding_digest, claimed_at, expires_at, reserved, send_phase)
                VALUES (:quote, :request, :agent, :commitment, :binding, :now, :expiry, :reserved, 'pending')
                RETURNING *
            """), dict(quote=quote_id, request=uuid4().hex, agent=access.agent_did, commitment=access.commitment,
                       binding=access.binding_digest, now=now, expiry=expiry, reserved=self.per_check)).mappings().one()
            self.reservations.directory._audit(conn, actor, access.organization_id,
                                               't3_check_claimed', row['request_id'])
            return row, None

    def _read(self, conn, actor, quote_id):
        return conn.execute(text("""
            SELECT d.*, c.organization_id FROM terminal3_dispatch d
            JOIN terminal3_quote_consents c USING (quote_id)
            WHERE d.quote_id=:quote AND c.shopper_actor=:actor AND d.agent_did=:agent
        """), dict(quote=quote_id, actor=actor, agent=self.consents.agent_did)).mappings().first()

    def _unsent(self, conn, actor, row, now, *, phase='pending'):
        """Release only a proven unsent claim, atomically fencing a delayed sender."""
        expired = now >= row['expires_at']
        saved = conn.execute(text("""
            UPDATE terminal3_dispatch
            SET send_phase=:reason, expired_unsent=:expired, charged=0, recorded_at=:recorded
            WHERE request_id=:request AND send_phase=:phase AND charged IS NULL
            RETURNING *
        """), dict(request=row['request_id'], phase=phase, expired=expired,
                   reason='expired' if expired else 'blocked',
                   recorded=max(row['claimed_at'], int(now)))).mappings().first()
        if saved is None:
            return _result(self._read(conn, actor, row['quote_id']))
        org = self.reservations._row(conn, row['quote_id'])['organization_id']
        self.reservations.directory._audit(conn, actor, org, 't3_check_unsent', row['request_id'])
        return _result(saved)

    def _before_send(self, actor, row):
        """Revalidate after the claim commit. Never await a provider under these locks."""
        with self.reservations.engine.begin() as conn:
            try:
                access, now, expiry = self._access(conn, actor, row['quote_id'])
            except (ValueError, PermissionError):
                return self._unsent(conn, actor, row, self.reservations.clock())
            if expiry < row['expires_at'] or not self._current(row, access, now):
                return self._unsent(conn, actor, row, now)
            # Only this caller may invoke check(). An interrupted attempt can
            # only be reconciled by authenticated, read-only receipt lookup.
            started = conn.execute(text("""
                UPDATE terminal3_dispatch SET send_phase='attempted'
                WHERE request_id=:request AND send_phase='pending' AND charged IS NULL
                RETURNING request_id
            """), dict(request=row['request_id'])).scalar()
            if started is None:
                return _result(self._read(conn, actor, row['quote_id']))
            return None

    async def dispatch(self, actor, quote_id):
        actor = self.reservations._actor(actor)
        row, previous = self._claim(actor, quote_id)
        if previous is not None:
            return previous
        stopped = self._before_send(actor, row)
        if stopped is not None:
            return stopped
        now = self.reservations.clock()
        remaining = row['expires_at'] - now
        if remaining <= 0 or now < row['claimed_at']:
            # Only this original sender knows check() has not started yet.
            with self.reservations.engine.begin() as conn:
                return self._unsent(conn, actor, row, now, phase='attempted')
        return await self._run(actor, row, self.adapter.check, min(remaining, self.timeout_seconds))

    async def reconcile(self, actor, quote_id):
        """Read back evidence after interruption, even after consent withdrawal."""
        actor = self.reservations._actor(actor)
        with self.reservations.engine.begin() as conn:
            self.consents._read(conn, actor, quote_id)
            row = self._read(conn, actor, quote_id)
            if not row:
                raise PermissionError('No matching check')
            if row['send_phase'] == 'pending':
                now = self.reservations.clock()
                if now >= row['expires_at']:
                    return self._unsent(conn, actor, row, now)
                return _result(row)
        if row['expired_unsent'] or row['send_phase'] == 'blocked':
            return _result(row)
        if row['charged'] is not None:
            return self._record(actor, row, None)
        return await self._run(actor, row, self.adapter.lookup, self.timeout_seconds)

    async def _run(self, actor, row, operation, timeout):
        request = _request(row)
        try:
            # Enter the adapter in this task without an intervening scheduling
            # yield. The adapter must still enforce authorization at execution.
            async with asyncio.timeout(timeout):
                receipt = await operation(request)
        except Exception:
            # Unknown delivery or malformed response. Preserve the claim and omit provider details.
            return _result(row)
        if (type(receipt) is not VerifiedReceipt or receipt.request != request
                or not _digest(receipt.evidence_digest) or type(receipt.allowed) is not bool
                or type(receipt.credits) is not int or not 0 <= receipt.credits <= request.reserved):
            return _result(row)
        try:
            return self._record(actor, row, receipt)
        except IntegrityError as exc:
            diagnostic = getattr(exc.orig, 'diag', None)
            if getattr(diagnostic, 'constraint_name', None) != 'terminal3_dispatch_evidence_digest_key':
                raise
            # Evidence used by a different request cannot clear this reservation.
            return _result(row)

    def _record(self, actor, row, receipt):
        with self.reservations.engine.begin() as conn:
            try:
                access, now, _ = self._access(conn, actor, row['quote_id'])
                current = self._current(row, access, now)
            except (ValueError, PermissionError):
                now = int(self.reservations.clock())
                current = False
            if receipt is None:
                return _result(row, current=current)
            if now < row['claimed_at']:
                return _result(row)
            saved = conn.execute(text("""
                UPDATE terminal3_dispatch SET charged=:charged, recorded_at=:now,
                    evidence_digest=:evidence, allowed=:allowed
                WHERE request_id=:request AND charged IS NULL
                    AND (send_phase='attempted' OR send_phase IS NULL) RETURNING *
            """), dict(request=row['request_id'], charged=receipt.credits, now=now,
                       evidence=receipt.evidence_digest,
                       allowed=receipt.allowed if current else None)).mappings().first()
            if saved is None:
                saved = self._read(conn, actor, row['quote_id'])
                return _result(saved, current=current and saved['evidence_digest'] == receipt.evidence_digest)
            org = self.reservations._row(conn, row['quote_id'])['organization_id']
            self.reservations.directory._audit(conn, actor, org, 't3_check_recorded', row['request_id'])
            return _result(saved, current=current)
