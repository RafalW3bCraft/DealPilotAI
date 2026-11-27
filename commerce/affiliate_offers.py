"""A separate expiring referral cache with a durable five-hour refresh lease.

No foreign keys into merchant inventory, quotes, goods orders or financial tables.
Writes are internal worker actions. Public requests never refresh or run inference.
"""
import hashlib
import json
from decimal import Decimal, InvalidOperation
import re
from urllib.parse import parse_qs, urlsplit
from pathlib import Path
from time import time
from uuid import uuid4

from sqlalchemy import BigInteger, Column, JSON, MetaData, String, Table, delete, inspect, insert, or_, select, text, update
from sqlalchemy.exc import IntegrityError

from integrations.amazon.creators import MARKETPLACES, REFRESH_SECONDS

metadata = MetaData()
offers = Table('affiliate_offers', metadata,
    Column('asin', String(10), primary_key=True), Column('payload', JSON, nullable=False),
    Column('expires_at', BigInteger, nullable=False))
refresh = Table('affiliate_refresh', metadata,
    Column('id', String(16), primary_key=True), Column('owner', String(32)),
    Column('lease_until', BigInteger, nullable=False), Column('next_run', BigInteger, nullable=False),
    Column('last_success', BigInteger), Column('last_status', String(32), nullable=False),
    Column('ai_window_start', BigInteger, nullable=False, server_default='0'),
    Column('ai_requests', BigInteger, nullable=False, server_default='0'))
MIGRATION = Path(__file__).resolve().parents[1] / 'migrations/010_affiliate_offers.sql'


def _valid_snapshot(item, now, *, max_age):
    try:
        if (not isinstance(item, dict) or set(item) != {'asin', 'title', 'url', 'price', 'currency',
                'checked_at', 'expires_at', 'source'} or item['source'] != 'AMAZON_AFFILIATE'
                or type(item['checked_at']) is not int or type(item['expires_at']) is not int
                or not now-max_age <= item['checked_at'] <= now
                or not now < item['expires_at'] <= item['checked_at']+REFRESH_SECONDS
                or not isinstance(item['asin'], str) or not re.fullmatch(r'[A-Z0-9]{10}', item['asin'])
                or not isinstance(item['title'], str) or not 1 <= len(item['title'].strip()) <= 500
                or not isinstance(item['url'], str) or len(item['url']) > 2048
                or not isinstance(item['price'], str)):
            return False
        parsed = urlsplit(item['url'])
        tags = parse_qs(parsed.query).get('tag', [])
        if (parsed.scheme != 'https' or parsed.hostname not in MARKETPLACES
                or parsed.username or parsed.password or parsed.port not in (None, 443) or parsed.fragment
                or parsed.path != '/dp/' + item['asin'] or len(tags) != 1
                or not re.fullmatch(r'[A-Za-z0-9-]{3,64}', tags[0])
                or item['currency'] != MARKETPLACES[parsed.hostname]):
            return False
        amount = Decimal(item['price'])
        scale = Decimal('1') if item['currency'] == 'JPY' else Decimal('.01')
        return amount.is_finite() and 0 < amount < Decimal('100000000') and amount == amount.quantize(scale)
    except (TypeError, ValueError, KeyError, InvalidOperation):
        return False


def migrate_affiliate_schema(engine):
    """Explicit independent additive migration; never starts the platform or seeds data."""
    if engine.dialect.name not in {'sqlite', 'postgresql'}:
        raise ValueError('Unsupported affiliate database')
    sql = MIGRATION.read_text()
    checksum = hashlib.sha256(sql.encode()).hexdigest()
    with engine.begin() as connection:
        if engine.dialect.name == 'postgresql':
            connection.exec_driver_sql('SELECT pg_advisory_xact_lock(482916276)')
        else:
            connection.exec_driver_sql('BEGIN IMMEDIATE')
        connection.exec_driver_sql('CREATE TABLE IF NOT EXISTS affiliate_migration_checksums '
                                 '(version INTEGER PRIMARY KEY, checksum VARCHAR(64) NOT NULL)')
        saved = connection.execute(text('SELECT checksum FROM affiliate_migration_checksums WHERE version=10')).scalar_one_or_none()
        if saved is not None and saved != checksum:
            raise RuntimeError('Affiliate migration checksum mismatch')
        if saved is None:
            for statement in sql.split(';'):
                if statement.strip():
                    connection.exec_driver_sql(statement)
            connection.execute(text('INSERT INTO affiliate_migration_checksums(version,checksum) VALUES(10,:checksum)'),
                               {'checksum': checksum})


class AffiliateOffers:
    def __init__(self, engine, *, clock=time):
        self.engine, self.clock = engine, clock
        with engine.connect() as connection:
            if not {'affiliate_offers', 'affiliate_refresh', 'affiliate_migration_checksums'} <= set(inspect(connection).get_table_names()):
                raise RuntimeError('Run the explicit affiliate migration before enabling the feed')
            saved = connection.execute(text('SELECT checksum FROM affiliate_migration_checksums WHERE version=10')).scalar_one_or_none()
            if saved != hashlib.sha256(MIGRATION.read_bytes()).hexdigest():
                raise RuntimeError('Affiliate migration verification failed')

    def claim(self):
        now = int(self.clock())
        try:
            with self.engine.begin() as connection:
                if not connection.execute(select(refresh.c.id).where(refresh.c.id == 'amazon')).first():
                    connection.execute(insert(refresh).values(id='amazon', lease_until=0, next_run=0, last_status='NOT_STARTED'))
        except IntegrityError:
            pass  # Another worker inserted the same singleton; claim below remains atomic.
        token = uuid4().hex
        with self.engine.begin() as connection:
            result = connection.execute(update(refresh).where(refresh.c.id == 'amazon',
                refresh.c.next_run <= now, refresh.c.lease_until <= now).values(
                    owner=token, lease_until=now+120, last_status='RUNNING'))
        return token if result.rowcount == 1 else None

    def reserve_inference(self, owner):
        """Consume a shared five-call/24h allowance before external model work.

        A lost response/crash consumes its allowance; no automatic refund or retry.
        """
        now = int(self.clock())
        with self.engine.begin() as connection:
            connection.execute(update(refresh).where(refresh.c.id == 'amazon',
                refresh.c.owner == owner, refresh.c.lease_until > now,
                refresh.c.ai_window_start <= now-86400).values(ai_window_start=now, ai_requests=0))
            result = connection.execute(update(refresh).where(refresh.c.id == 'amazon',
                refresh.c.owner == owner, refresh.c.lease_until > now,
                refresh.c.ai_requests < 5).values(ai_requests=refresh.c.ai_requests+1))
        return result.rowcount == 1

    def complete(self, owner, items):
        now = int(self.clock())
        if not isinstance(items, list) or len(items) > 10:
            raise ValueError('Invalid referral snapshot')
        # Only sanitized adapter output enters this internal cache. No provider raw responses.
        for item in items:
            if not _valid_snapshot(item, now, max_age=120):
                raise ValueError('Invalid referral snapshot')
            json.dumps(item, allow_nan=False)
        with self.engine.begin() as connection:
            # CAS update fences out timed-out workers, including when a new lease already started.
            claimed = connection.execute(update(refresh).where(refresh.c.id == 'amazon', refresh.c.owner == owner,
                refresh.c.lease_until > now).values(owner=None, lease_until=0, next_run=now+REFRESH_SECONDS,
                last_success=now, last_status='OK'))
            if claimed.rowcount != 1:
                return False
            connection.execute(delete(offers))
            for item in items:
                connection.execute(insert(offers).values(asin=item['asin'], payload=item, expires_at=item['expires_at']))
        return True

    def fail(self, owner, code):
        if code not in {'AUTH_UNAVAILABLE', 'CATALOG_UNAVAILABLE', 'INVALID_RESPONSE', 'AI_UNAVAILABLE', 'AI_QUOTA_EXCEEDED'}:
            code = 'CATALOG_UNAVAILABLE'
        now = int(self.clock())
        with self.engine.begin() as connection:
            result = connection.execute(update(refresh).where(refresh.c.id == 'amazon', refresh.c.owner == owner,
                refresh.c.lease_until > now).values(owner=None, lease_until=0, next_run=now+REFRESH_SECONDS, last_status=code))
        return result.rowcount == 1

    def prune_expired(self):
        with self.engine.begin() as connection:
            return connection.execute(delete(offers).where(offers.c.expires_at <= int(self.clock()))).rowcount

    def active(self):
        with self.engine.connect() as connection:
            now = int(self.clock())
            items = connection.execute(select(offers.c.payload).where(
                offers.c.expires_at > now).order_by(offers.c.asin).limit(10)).scalars()
            return [item for item in items if _valid_snapshot(item, now, max_age=REFRESH_SECONDS)]
