"""Durable mapping for already-verified shopper provider subjects.

This module does not authenticate tokens. Only a trusted server-side provider
verifier may call it; never pass claims supplied directly by a browser.
"""
from __future__ import annotations

import re
from uuid import uuid4

from sqlalchemy import Column, MetaData, String, Table, UniqueConstraint, create_engine, insert, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

metadata = MetaData()
shopper_identities = Table(
    'shopper_identities', metadata,
    Column('actor_id', String(32), primary_key=True),
    Column('provider', String(16), nullable=False),
    Column('issuer', String(63), nullable=False),
    Column('subject', String(128), nullable=False),
    UniqueConstraint('provider', 'issuer', 'subject', name='uq_shopper_provider_subject'),
)


class ShopperIdentityStore:
    """Map a verified subject to a durable opaque actor without claiming guest data."""

    def __init__(self, db_url, *, create_schema=True):
        url = make_url(db_url)
        backend = url.get_backend_name()
        if backend not in {'sqlite', 'postgresql'}:
            raise ValueError('SQLite or PostgreSQL is required')
        if backend == 'sqlite' and (
            not url.database or ':memory:' in url.database or url.query.get('mode') == 'memory'
        ):
            raise ValueError('A durable database is required')
        options = {'connect_args': {'timeout': 30}} if backend == 'sqlite' else {}
        self.engine = create_engine(url, hide_parameters=True, **options)
        if create_schema:
            metadata.create_all(self.engine)

    def close(self):
        self.engine.dispose()

    def resolve_verified_subject(self, provider, issuer, subject):
        """Caller must independently verify provider, issuer and subject first."""
        if provider != 'firebase':
            raise ValueError('Unsupported identity provider')
        if not isinstance(issuer, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}', issuer):
            raise ValueError('Invalid identity issuer')
        if (not isinstance(subject, str) or not 1 <= len(subject) <= 128
                or subject.strip() != subject or not subject.isprintable()):
            raise ValueError('Invalid provider subject')
        condition = (shopper_identities.c.provider == provider) & (
            shopper_identities.c.issuer == issuer) & (shopper_identities.c.subject == subject)
        with self.engine.connect() as connection:
            actor = connection.execute(select(shopper_identities.c.actor_id).where(condition)).scalar_one_or_none()
        if actor is not None:
            return actor
        actor = uuid4().hex
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(shopper_identities).values(
                    actor_id=actor, provider=provider, issuer=issuer, subject=subject,
                ))
        except IntegrityError:
            # A concurrent insertion of the same subject is safe to reuse. An
            # unrelated integrity error must never be mistaken for that race.
            with self.engine.connect() as connection:
                existing = connection.execute(
                    select(shopper_identities.c.actor_id).where(condition)
                ).scalar_one_or_none()
            if existing is None:
                raise
            return existing
        return actor
