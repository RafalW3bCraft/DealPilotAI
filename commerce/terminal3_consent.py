"""Local precondition for a single private-budget check. No T3 authority or dispatch."""
import hashlib
from pathlib import Path
import re

from sqlalchemy import inspect, select, text

from commerce.merchant_accounts import organizations
from commerce.tenant_reservations import inventory_transaction
from commerce.terminal3_procurement import _fixed_quote, _valid_agent

_MIGRATION = Path(__file__).resolve().parents[1] / 'migrations/018_terminal3_quote_consents.sql'


def migrate_consents(engine):
    """Explicit PostgreSQL-only additive migration. Never run on website startup."""
    _migrate(engine, _MIGRATION, 18, 'terminal3_quote_consents')


def _migrate(engine, migration, version, table):
    if engine.dialect.name != 'postgresql':
        raise ValueError('Terminal 3 consent storage requires PostgreSQL')
    sql = migration.read_bytes()
    checksum = hashlib.sha256(sql).hexdigest()
    with engine.begin() as conn:
        conn.exec_driver_sql('SELECT pg_advisory_xact_lock(482916275)')
        saved = conn.execute(text('SELECT checksum FROM platform_migration_checksums WHERE version=:version'),
                             {'version': version}).scalar()
        if saved is None:
            # A pre-existing untracked table is an error, not an applied migration.
            conn.exec_driver_sql(sql.decode())
            conn.execute(text('INSERT INTO platform_migration_checksums(version,checksum) VALUES(:version,:checksum)'),
                         {'version': version, 'checksum': checksum})
        elif saved != checksum or not inspect(conn).has_table(table):
            raise RuntimeError('Terminal 3 migration mismatch')


def verify_consent_schema(engine):
    """Read-only startup check. Web processes never apply migrations."""
    with engine.connect() as conn:
        digest = conn.scalar(text('SELECT checksum FROM platform_migration_checksums WHERE version=18'))
        if digest != hashlib.sha256(_MIGRATION.read_bytes()).hexdigest() or not inspect(conn).has_table(
                'terminal3_quote_consents'):
            raise RuntimeError('Apply the approved Terminal 3 consent migration before enabling review')


class QuoteConsents:
    """The actor comes from a verified website session; the agent from trusted configuration.

    A local consent records the buyer's choice about a quoted operation. The buyer
    must still authenticate and delegate separately at T3 before protected execution.
    """

    def __init__(self, reservations, *, agent_did):
        if reservations.engine.dialect.name != 'postgresql' or not _valid_agent(agent_did):
            raise ValueError('A configured private agent and PostgreSQL are required')
        self.reservations = reservations
        self.agent_did = agent_did

    def preview(self, actor, quote_id):
        """Minimal reviewed terms. Never request or persist the private budget here."""
        actor = self.reservations._actor(actor)
        with inventory_transaction(self.reservations.engine) as conn:
            fixed, _ = _fixed_quote(self.reservations, conn, actor, quote_id)
            return dict(operation='check', agent_did=self.agent_did, **fixed)

    def review(self, actor, quote_id):
        """Show only the buyer's own snapshot and preserve withdrawal after any invalidation."""
        actor = self.reservations._actor(actor)
        with inventory_transaction(self.reservations.engine) as conn:
            quote = self.reservations._row(conn, quote_id)
            if quote['shopper_actor'] != actor:
                raise PermissionError('Quote unavailable')
            try:
                fixed, _ = _fixed_quote(self.reservations, conn, actor, quote_id)
            except ValueError:
                fixed = None
            try:
                saved = self._read(conn, actor, quote_id)
            except PermissionError:
                saved = None
            now = int(self.reservations.clock())
            expires = saved['expires_at'] if saved else fixed['valid_until_secs'] if fixed else quote['expires_at']
            state = 'review'
            if saved and saved['revoked_at'] is not None:
                state = 'withdrawn'
            elif expires <= now:
                state = 'expired'
            elif not fixed or (saved and (saved['agent_did'] != self.agent_did
                    or saved['commitment'] != fixed['quote']['commitment']
                    or saved['expires_at'] != fixed['valid_until_secs'] or now < saved['consented_at'])):
                state = 'invalid'
            elif saved:
                state = 'recorded'
            merchant = conn.scalar(select(organizations.c.name).where(organizations.c.id == quote['organization_id']))
            return dict(quote=dict(id=quote_id, merchant=merchant, **quote['snapshot']), state=state,
                        terms=dict(agent_did=self.agent_did, **fixed) if state == 'review' else None,
                        expires_at=expires, receipt=self._receipt(saved) if saved else None)

    def confirm(self, actor, quote_id, *, commitment, expected_agent, consent, expected_expiry=None):
        actor = self.reservations._actor(actor)
        if (consent is not True or expected_agent != self.agent_did or not isinstance(commitment, str)
                or re.fullmatch(r'[a-f0-9]{64}', commitment) is None):
            raise ValueError('Explicit approval for this quote and agent is required')
        with inventory_transaction(self.reservations.engine) as conn:
            fixed, org = _fixed_quote(self.reservations, conn, actor, quote_id)
            now = int(self.reservations.clock())
            if (fixed['quote']['commitment'] != commitment
                    or (expected_expiry is not None and expected_expiry != fixed['valid_until_secs'])
                    or not fixed['valid_from_secs'] <= now < fixed['valid_until_secs']):
                raise ValueError('Quote consent is no longer current')
            params = dict(quote=quote_id, org=org, actor=actor, commitment=commitment,
                          agent=self.agent_did, now=now, expiry=fixed['valid_until_secs'])
            inserted = conn.execute(text('''
                INSERT INTO terminal3_quote_consents
                    (quote_id, organization_id, shopper_actor, commitment, agent_did, consented_at, expires_at)
                VALUES (:quote,:org,:actor,:commitment,:agent,:now,:expiry)
                ON CONFLICT (quote_id) DO NOTHING RETURNING quote_id'''), params).scalar()
            row = self._read(conn, actor, quote_id)
            checked_at = int(self.reservations.clock())
            if (not row['consented_at'] <= checked_at < min(row['expires_at'], fixed['valid_until_secs'])
                    or row['revoked_at'] is not None or row['agent_did'] != expected_agent
                    or row['commitment'] != commitment or row['expires_at'] != params['expiry']):
                raise ValueError('This quote has a different or withdrawn consent')
            if inserted:
                self.reservations.directory._audit(conn, actor, org, 't3_quote_check_consented', quote_id)
            return self._receipt(row)

    def check(self, actor, quote_id):
        """Revalidate the site consent and current quote together for local preflight."""
        actor = self.reservations._actor(actor)
        with inventory_transaction(self.reservations.engine) as conn:
            return self._receipt(self._checked_row(conn, actor, quote_id))

    def _checked_row(self, conn, actor, quote_id):
        fixed, org = _fixed_quote(self.reservations, conn, actor, quote_id)
        row = self._read(conn, actor, quote_id)
        now = int(self.reservations.clock())
        if (row['revoked_at'] is not None or row['agent_did'] != self.agent_did
                or row['organization_id'] != org or row['commitment'] != fixed['quote']['commitment']
                or row['expires_at'] != fixed['valid_until_secs']
                or not row['consented_at'] <= now < row['expires_at']):
            raise ValueError('Consent unavailable for this check')
        return row

    def revoke(self, actor, quote_id):
        """Idempotent even after quote expiry, store suspension or agent rotation."""
        actor = self.reservations._actor(actor)
        with inventory_transaction(self.reservations.engine) as conn:
            row = self._read(conn, actor, quote_id)
            if row['revoked_at'] is None:
                now = max(row['consented_at'], int(self.reservations.clock()))
                conn.execute(text('UPDATE terminal3_quote_consents SET revoked_at=:now WHERE quote_id=:quote'),
                             dict(quote=quote_id, now=now))
                self.reservations.directory._audit(conn, actor, row['organization_id'], 't3_quote_check_revoked', quote_id)
                row = {**row, 'revoked_at': now}
            return self._receipt(row)

    @staticmethod
    def _read(conn, actor, quote_id):
        if not isinstance(quote_id, str) or re.fullmatch(r'[a-f0-9]{32}', quote_id) is None:
            raise ValueError('Invalid quote identifier')
        row = conn.execute(text('SELECT * FROM terminal3_quote_consents '
                                'WHERE quote_id=:quote AND shopper_actor=:actor FOR UPDATE'),
                           {'quote': quote_id, 'actor': actor}).mappings().first()
        if row is None:
            raise PermissionError('Consent unavailable')
        return row

    @staticmethod
    def _receipt(row):
        return dict(quote_id=row['quote_id'], commitment=row['commitment'], agent_did=row['agent_did'],
                    consented_at=row['consented_at'], expires_at=row['expires_at'], revoked_at=row['revoked_at'],
                    operation='check', invocation_authorized=False)
