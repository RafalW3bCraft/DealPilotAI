"""Durable, at-most-once experiment attempts; never a financial authority.

Claim before sending. A crash or ambiguous HTTP outcome remains held rather than
being retried and counted twice. HTTP submission is not warehouse attribution.
"""
import hashlib
import hmac
import re
import time
from pathlib import Path

from sqlalchemy import Column, Float, MetaData, String, Table, insert, inspect, select, update
from sqlalchemy.exc import IntegrityError

from .experiment import EXPERIMENT_FLAG, VALUES

metadata = MetaData()
attempts = Table('flagsmith_experiment_attempts', metadata,
    Column('identity_hash', String(64), primary_key=True),
    Column('scope', String(64), primary_key=True),
    Column('variant', String(32), nullable=False),
    Column('token_hash', String(64), unique=True, nullable=False),
    Column('created_at', Float, nullable=False),
    Column('expires_at', Float, nullable=False),
    Column('exposure', String(32), nullable=False),
    Column('conversion', String(32), nullable=False),
    Column('quote_hash', String(64)),
)


def initialize_schema(engine):
    """Explicit optional migration. Never invoked by hosted request handling."""
    sql = (Path(__file__).resolve().parents[2] / 'migrations/010_flagsmith_experiments.sql').read_text()
    with engine.begin() as connection:
        connection.exec_driver_sql(sql)
    _verify_schema(engine)


def _verify_schema(engine):
    schema = inspect(engine)
    table = attempts.name
    columns = {c['name']: c for c in schema.get_columns(table)}
    primary = set(schema.get_pk_constraint(table)['constrained_columns'])
    unique = [set(c['column_names']) for c in schema.get_unique_constraints(table)]
    required = set(attempts.c.keys())
    if (not required <= set(columns) or primary != {'identity_hash', 'scope'}
            or {'token_hash'} not in unique
            or any(columns[name]['nullable'] for name in required - {'quote_hash'})):
        raise ValueError('Experiment schema lacks required durable deduplication constraints')


class ExperimentWorkflow:
    def __init__(self, engine, sdk, secret, *, clock=time.time):
        if not isinstance(secret, str) or len(secret) < 32:
            raise ValueError('Experiment identity secret must be at least 32 characters')
        self.engine, self.sdk, self.clock = engine, sdk, clock
        self._secret = secret.encode()
        # Fail closed on absent or incompatible historical optional schemas.
        _verify_schema(engine)
        with engine.connect() as connection:
            connection.execute(select(attempts.c.scope).limit(0))

    def _mac(self, value):
        return hmac.new(self._secret, value.encode(), hashlib.sha256).hexdigest()

    def identity(self, actor):
        return self._mac('flagsmith-identity-v1\0' + actor)

    def _token(self, row):
        return self._mac('exposure-v1\0' + row['identity_hash'] + '\0' + row['scope']
                         + '\0' + repr(float(row['created_at'])))

    def prepare(self, actor):
        fallback = {'enrolled': False, 'variant': 'control'}
        identity = self.identity(actor)
        decision = self.sdk.evaluate(identity)
        identifier = getattr(decision, 'experiment_id', None)
        if (decision.enrolled is not True or decision.variant not in VALUES
                or not isinstance(identifier, str) or not identifier or len(identifier) > 128):
            return fallback
        scope = hashlib.sha256((EXPERIMENT_FLAG + '\0' + identifier).encode()).hexdigest()
        where = (attempts.c.identity_hash == identity) & (attempts.c.scope == scope)
        for _ in range(2):
            try:
                with self.engine.begin() as connection:
                    row = connection.execute(select(attempts).where(where)).mappings().first()
                    now = float(self.clock())
                    if row is None:
                        row = dict(identity_hash=identity, scope=scope, variant=decision.variant,
                            created_at=now, expires_at=now + 600, exposure='NONE', conversion='NONE')
                        row['token_hash'] = hashlib.sha256(self._token(row).encode()).hexdigest()
                        connection.execute(insert(attempts).values(**row))
                    if row['variant'] != decision.variant or row['expires_at'] <= now:
                        return fallback
                    return dict(enrolled=True, variant=row['variant'], scope=scope,
                        exposure_token=self._token(row) if row['exposure'] == 'NONE' else None)
            except IntegrityError:
                # Concurrent insert; read the winner without repeating SDK evaluation.
                continue
        return fallback

    def _send(self, method, identity, variant, scope):
        try:
            active = self.sdk.evaluate(identity)
            identifier = getattr(active, 'experiment_id', None)
            if (active.enrolled is not True or active.variant != variant
                    or not isinstance(identifier, str)
                    or hashlib.sha256((EXPERIMENT_FLAG + '\0' + identifier).encode()).hexdigest() != scope):
                return 'delivery_unconfirmed'
            failures = self.sdk.diagnostics['failed_batches']
            result = (self.sdk.expose(identity, variant) if method == 'exposure'
                      else self.sdk.convert(identity))
            if (result.status != 'submitted_to_sdk' or not self.sdk.flush(timeout=3.5)
                    or self.sdk.diagnostics['failed_batches'] != failures):
                return 'delivery_unconfirmed'
            return 'submitted_to_sdk'
        except Exception:
            return 'delivery_unconfirmed'

    def expose(self, actor, token):
        if not isinstance(token, str) or not re.fullmatch('[a-f0-9]{64}', token):
            return 'not_recorded'
        identity = self.identity(actor)
        where = ((attempts.c.identity_hash == identity)
                 & (attempts.c.token_hash == hashlib.sha256(token.encode()).hexdigest())
                 & (attempts.c.expires_at > self.clock()))
        with self.engine.begin() as connection:
            row = connection.execute(select(attempts).where(where)).mappings().first()
            if row is None:
                return 'not_recorded'
            changed = connection.execute(update(attempts).where(where, attempts.c.exposure == 'NONE')
                                         .values(exposure='CLAIMED')).rowcount
        if changed != 1:
            return 'not_recorded'
        status = self._send('exposure', identity, row['variant'], row['scope'])
        with self.engine.begin() as connection:
            connection.execute(update(attempts).where(where).values(
                exposure='SUBMITTED' if status == 'submitted_to_sdk' else 'UNCONFIRMED'))
        return status

    def convert(self, actor, scope, quote_id):
        if not isinstance(scope, str) or not re.fullmatch('[a-f0-9]{64}', scope) or not quote_id:
            return 'not_recorded'
        identity = self.identity(actor)
        where = (attempts.c.identity_hash == identity) & (attempts.c.scope == scope)
        with self.engine.begin() as connection:
            row = connection.execute(select(attempts).where(where)).mappings().first()
            if row is None:
                return 'not_recorded'
            changed = connection.execute(update(attempts).where(where,
                attempts.c.exposure == 'SUBMITTED', attempts.c.conversion == 'NONE',
                attempts.c.expires_at > self.clock()).values(conversion='CLAIMED',
                    quote_hash=hashlib.sha256(str(quote_id).encode()).hexdigest())).rowcount
        if changed != 1:
            return 'not_recorded'
        status = self._send('conversion', identity, row['variant'], scope)
        with self.engine.begin() as connection:
            connection.execute(update(attempts).where(where).values(
                conversion='SUBMITTED' if status == 'submitted_to_sdk' else 'UNCONFIRMED'))
        return status
