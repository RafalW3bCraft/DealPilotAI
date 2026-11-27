"""Encrypted, revocable browser sessions shared by all Flask workers.

The browser receives only a random token. Firebase credentials remain encrypted
in the database, and token hashes prevent database rows becoming bearer cookies.
Production schema creation belongs to the versioned migration runner.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import time

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import BigInteger, Column, MetaData, String, Table, Text, create_engine, delete, insert, select, update
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

metadata = MetaData()
browser_sessions = Table(
    'browser_sessions', metadata,
    Column('token_hash', String(64), primary_key=True),
    Column('payload', Text, nullable=False),
    Column('version', BigInteger, nullable=False),
    Column('expires_at', BigInteger, nullable=False, index=True),
)
legacy_guest_cutovers = Table(
    'legacy_guest_cutovers', metadata,
    Column('actor_hash', String(64), primary_key=True),
    Column('consumed_at', BigInteger, nullable=False),
)


class SessionConflict(RuntimeError):
    """A stale request must not overwrite or recreate a revoked session."""


class BrowserSessionStore:
    TTL_SECONDS = 3600

    def __init__(self, db_url, secret, *, clock=None, create_schema=True):
        url = make_url(db_url)
        if url.get_backend_name() not in {'sqlite', 'postgresql'}:
            raise ValueError('SQLite or PostgreSQL required')
        if url.get_backend_name() == 'sqlite' and (
            not url.database or ':memory:' in url.database or url.query.get('mode') == 'memory'
        ):
            raise ValueError('Durable browser session database required')
        if not isinstance(secret, str) or len(secret) < 16:
            raise ValueError('A strong session encryption secret is required')
        options = {'connect_args': {'timeout': 30}} if url.get_backend_name() == 'sqlite' else {}
        self.engine = create_engine(url, hide_parameters=True, **options)
        key = hashlib.sha256(('dealpilot-browser-session-v1:' + secret).encode()).digest()
        self.cipher = Fernet(base64.urlsafe_b64encode(key))
        self.clock = clock or time.time
        if create_schema:
            metadata.create_all(self.engine)

    def close(self):
        self.engine.dispose()

    @staticmethod
    def _digest(token):
        if not isinstance(token, str) or re.fullmatch(r'[a-f0-9]{64}', token) is None:
            return None
        return hashlib.sha256(token.encode('ascii')).hexdigest()

    def _encode(self, data):
        raw = json.dumps(data, separators=(',', ':'), allow_nan=False).encode('utf-8')
        if len(raw) > 65536:
            raise ValueError('Session payload too large')
        return self.cipher.encrypt(raw).decode('ascii')

    def create(self, data):
        token = secrets.token_hex(32)
        with self.engine.begin() as connection:
            connection.execute(insert(browser_sessions).values(
                token_hash=self._digest(token), payload=self._encode(data),
                version=1, expires_at=int(self.clock()) + self.TTL_SECONDS,
            ))
        return token, 1

    def migrate_guest(self, actor, csrf, *, deadline):
        """Consume old guest ownership once, atomically with the new session.

        Keep this journal after session expiry/logout: deleting it would permit
        old signed cookies to resurrect guest access during the cutover window.
        No authentication or roles from a signed cookie are accepted.
        """
        if (not isinstance(actor, str) or re.fullmatch(r'[a-f0-9]{32}', actor) is None
                or not isinstance(csrf, str) or not csrf or type(deadline) is not int
                or int(self.clock()) >= deadline):
            raise SessionConflict('Guest migration unavailable')
        token = secrets.token_hex(32)
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(legacy_guest_cutovers).values(
                    actor_hash=hashlib.sha256(actor.encode('ascii')).hexdigest(),
                    consumed_at=int(self.clock())))
                connection.execute(insert(browser_sessions).values(
                    token_hash=self._digest(token), payload=self._encode({'actor_id': actor, 'csrf_token': csrf}),
                    version=1, expires_at=int(self.clock()) + self.TTL_SECONDS))
        except IntegrityError as error:
            raise SessionConflict('Guest ownership was already migrated') from error
        return token, 1

    def load(self, token):
        digest = self._digest(token)
        if digest is None:
            return None
        with self.engine.connect() as connection:
            row = connection.execute(select(browser_sessions).where(
                browser_sessions.c.token_hash == digest,
                browser_sessions.c.expires_at > int(self.clock()),
            )).mappings().first()
        if row is None:
            return None
        try:
            data = json.loads(self.cipher.decrypt(row['payload'].encode('ascii')))
        except (InvalidToken, ValueError, UnicodeError):
            return None
        if not isinstance(data, dict):
            return None
        return data, row['version']

    def save(self, token, version, data):
        with self.engine.begin() as connection:
            result = connection.execute(update(browser_sessions).where(
                browser_sessions.c.token_hash == self._digest(token),
                browser_sessions.c.version == version,
                browser_sessions.c.expires_at > int(self.clock()),
            ).values(payload=self._encode(data), version=version + 1))
            if result.rowcount != 1:
                raise SessionConflict('Session changed')
        return version + 1

    def revoke(self, token):
        with self.engine.begin() as connection:
            connection.execute(delete(browser_sessions).where(
                browser_sessions.c.token_hash == self._digest(token)))

    def rotate(self, token, version, data):
        replacement = secrets.token_hex(32)
        with self.engine.begin() as connection:
            if token is not None:
                result = connection.execute(delete(browser_sessions).where(
                    browser_sessions.c.token_hash == self._digest(token),
                    browser_sessions.c.version == version,
                    browser_sessions.c.expires_at > int(self.clock()),
                ))
                if result.rowcount != 1:
                    raise SessionConflict('Session changed')
            connection.execute(insert(browser_sessions).values(
                token_hash=self._digest(replacement), payload=self._encode(data),
                version=1, expires_at=int(self.clock()) + self.TTL_SECONDS,
            ))
        return replacement, 1

    def purge_expired(self):
        with self.engine.begin() as connection:
            return connection.execute(delete(browser_sessions).where(
                browser_sessions.c.expires_at <= int(self.clock()))).rowcount
