"""One explicit bounded access-retention batch; not payment/history cleanup.

Internal maintenance authority is the operator's database credential, not a
browser-supplied actor. No schema creation, scheduler, account provider or HTTP
route. A dry run is the default. Applied counts and audit commit atomically.
"""
from math import isfinite
from time import time
import json
from uuid import uuid4

from sqlalchemy import delete, insert, select, tuple_

from commerce.browser_sessions import browser_sessions
from commerce.merchant_directory import platform_audit
from commerce.platform_migrations import verify_platform_connection
from commerce.request_limits import request_windows


def cleanup_expired_access(engine, *, apply=False, batch_size=500, grace_seconds=3600,
                           require_managed_schema=False, clock=time):
    """Inspect/delete at most 1–1000 old expired rows from each of two tables.

    The grace period is 1h–7d. `clock` is a trusted test seam, not public input.
    Sessions inside the grace period, quotas not yet expired, guest cutover
    journals, identities, orders, financial evidence and audit history remain.
    `SKIP LOCKED` partitions PostgreSQL workers; SQLite serializes the batch.
    Reports contain aggregate counts only, never cookies/payloads/quota hashes.
    """
    now = clock()
    if (type(apply) is not bool or type(require_managed_schema) is not bool
            or type(batch_size) is not int or not 1 <= batch_size <= 1000
            or type(grace_seconds) is not int or not 3600 <= grace_seconds <= 604800
            or type(now) not in {float, int} or not isfinite(now) or not 0 <= now < 253402300800):
        raise ValueError('Invalid access cleanup policy')
    if engine.dialect.name not in {'sqlite', 'postgresql'}:
        raise ValueError('SQLite or PostgreSQL required')
    observed = int(now)
    cutoff = observed - grace_seconds
    counts = {}
    audit_id = uuid4().hex if apply else None
    with engine.begin() as conn:
        if engine.dialect.name == 'postgresql':
            conn.exec_driver_sql("SET LOCAL statement_timeout = '3000ms'")
            conn.exec_driver_sql("SET LOCAL lock_timeout = '1000ms'")
        else:
            conn.exec_driver_sql('PRAGMA busy_timeout = 1000')
            if apply:
                conn.exec_driver_sql('BEGIN IMMEDIATE')
        if require_managed_schema:
            verify_platform_connection(conn)
        for table in (browser_sessions, request_windows):
            keys = list(table.primary_key.columns)
            candidates = select(*keys).where(table.c.expires_at <= cutoff).order_by(
                table.c.expires_at, *keys).limit(batch_size)
            if apply:
                if engine.dialect.name == 'postgresql':
                    candidates = candidates.with_for_update(skip_locked=True)
                # Composite quota keys must remain paired; never delete by key_hash alone.
                removed = conn.execute(delete(table).where(
                    tuple_(*keys).in_(candidates), table.c.expires_at <= cutoff).returning(*keys)).all()
                counts[table.name] = len(removed)
            else:
                counts[table.name] = len(conn.execute(candidates).all())
        report = dict(observed_at=observed, cutoff=cutoff, grace_seconds=grace_seconds,
            batch_size_per_table=batch_size, applied=apply, **counts,
            audit_event_id=audit_id, backlog_total_not_counted=True)
        if apply:
            # Fixed internal service label; this does not impersonate a Firebase owner.
            conn.execute(insert(platform_audit).values(id=audit_id, actor_id='internal-maintenance',
                organization_id=None, operation='access_records_cleanup',
                reason=json.dumps({k:report[k] for k in (
                    'cutoff', 'grace_seconds', 'batch_size_per_table', 'browser_sessions', 'request_windows')},
                    separators=(',', ':')), created_at=observed))
    return report
