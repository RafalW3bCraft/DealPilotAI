"""Explicit additive platform migrations with checksums and a database lock."""
import hashlib
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1] / 'migrations'


def _files(dialect):
    return [(3, '003_browser_sessions.sql'), (4, '004_shared_request_limits.sql'),
            (5, '005_platform.sqlite.sql' if dialect == 'sqlite' else '005_platform.sql'),
            (6, '006_legacy_identity_links.sql'), (7, '007_legacy_guest_cutovers.sql'),
            (8, '008_tenant_inventory_holds.sql'), (9, '009_tenant_goods_orders.sql')]


def verify_platform_schema(db_url):
    """Read-only hosted startup gate; it never creates or upgrades tables."""
    engine = create_engine(db_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            verify_platform_connection(connection)
    finally:
        engine.dispose()


def verify_platform_connection(connection):
    """Same read-only gate for callers that own the transaction/timeouts."""
    tables = set(inspect(connection).get_table_names())
    required = {'browser_sessions', 'legacy_guest_cutovers', 'request_windows', 'shopper_identities',
                'guest_order_claims', 'merchant_storefronts', 'merchant_identity_links',
                'platform_memberships', 'platform_roles', 'platform_audit_events',
                'tenant_products', 'tenant_goods_quotes', 'tenant_inventory_holds', 'tenant_goods_orders',
                'service_requests', 'community_threads', 'community_replies',
                'community_reports', 'support_conversations', 'support_messages',
                'support_read_positions', 'support_message_reports', 'platform_migration_checksums'}
    if not required <= tables:
        raise RuntimeError('Platform schema is incomplete; run the explicit migration command')
    for version, name in _files(connection.dialect.name):
        expected = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        saved = connection.execute(text('SELECT checksum FROM platform_migration_checksums WHERE version=:version'),
                                   {'version': version}).scalar_one_or_none()
        if saved != expected:
            raise RuntimeError('Platform migration verification failed')


def migrate_platform(db_url):
    url = make_url(db_url)
    if url.get_backend_name() not in {'sqlite', 'postgresql'}:
        raise ValueError('Unsupported database')
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            if engine.dialect.name == 'postgresql':
                connection.exec_driver_sql('SELECT pg_advisory_xact_lock(482916275)')
            else:
                connection.exec_driver_sql('BEGIN IMMEDIATE')
            if not inspect(connection).has_table('checkout_attempts'):
                raise RuntimeError('Initialize core commerce schema 001/002 before platform migrations')
            connection.exec_driver_sql('CREATE TABLE IF NOT EXISTS platform_migration_checksums '
                '(version INTEGER PRIMARY KEY, checksum VARCHAR(64) NOT NULL)')
            for version, name in _files(engine.dialect.name):
                sql = (ROOT / name).read_text()
                digest = hashlib.sha256(sql.encode()).hexdigest()
                saved = connection.execute(text('SELECT checksum FROM platform_migration_checksums WHERE version=:version'),
                                           {'version': version}).scalar_one_or_none()
                if saved is not None:
                    if saved != digest:
                        raise RuntimeError('Applied platform migration checksum mismatch')
                    continue
                for statement in sql.split(';'):
                    if statement.strip():
                        connection.exec_driver_sql(statement)
                connection.execute(text('INSERT INTO platform_migration_checksums(version,checksum) VALUES(:version,:checksum)'),
                                   {'version': version, 'checksum': digest})
    finally:
        engine.dispose()
