"""Opt-in PostgreSQL worker fencing and immutable correlation checkpoints.

No RPC, model, wallet, automatic retries or startup migration. Actor/grant inputs
come from trusted operator/session code; neither identifiers nor a fence DTO are
credentials. The dedicated advisory connection is never transparently resumed.
"""
from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import time
from typing import Callable
from uuid import uuid4

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from commerce.reactive_operations import _actor, _id, _integer, _json, _sha

_MIGRATION = Path(__file__).resolve().parents[1] / 'migrations/017_reactive_foreground.sql'
_TABLES = ('reactive_foreground_schema', 'reactive_foreground_fences', 'reactive_foreground_progress')


def _key(organization):
    _actor(organization)
    return int.from_bytes(hashlib.sha256(('DealPilotAI/reactive-worker/v1/' + organization).encode()).digest()[:8],
                          'big', signed=True)


def _lock_owned(conn, pid, key):
    unsigned = key & ((1 << 64) - 1)
    return conn.execute(text('''SELECT EXISTS(SELECT 1 FROM pg_locks
        WHERE locktype='advisory' AND database=(SELECT oid FROM pg_database WHERE datname=current_database())
        AND pid=:pid AND granted AND mode='ExclusiveLock' AND objsubid=1
        AND classid::bigint=:high AND objid::bigint=:low)'''),
        {'pid': pid, 'high': unsigned >> 32, 'low': unsigned & ((1 << 32) - 1)}).scalar_one()


def _verify_foreground(conn, *, verify_operations=True):
    """Verify an exact forward migration, not a plausible marker or table name."""
    if not set(_TABLES) <= set(inspect(conn).get_table_names()):
        raise RuntimeError('Apply explicit Reactive foreground migration first')
    expected = hashlib.sha256(_MIGRATION.read_bytes()).hexdigest()
    if conn.execute(text('SELECT version,checksum FROM reactive_foreground_schema')).all() != [(1, expected)]:
        raise RuntimeError('Reactive foreground migration checksum mismatch')
    columns = {
        _TABLES[0]: {'version': ('INTEGER', False), 'checksum': ('VARCHAR(64)', False)},
        _TABLES[1]: dict(organization_id=('VARCHAR(64)', False), token=('VARCHAR(32)', False),
            epoch=('BIGINT', False), grant_id=('VARCHAR(32)', False), backend_pid=('INTEGER', False),
            advisory_key=('BIGINT', False), created_at=('BIGINT', False), expires_at=('BIGINT', False),
            active=('BOOLEAN', False)),
        _TABLES[2]: dict(queue_id=('VARCHAR(32)', False), revision=('BIGINT', False),
            organization_id=('VARCHAR(64)', False), deployment_id=('VARCHAR(32)', False),
            grant_id=('VARCHAR(32)', False), policy_digest=('VARCHAR(64)', False),
            fence_epoch=('BIGINT', False), lease_token=('VARCHAR(32)', False), progress_json=('TEXT', False),
            progress_digest=('VARCHAR(64)', False), created_at=('BIGINT', False)),
    }
    for table, expected_columns in columns.items():
        actual = {item['name']: (str(item['type']), item['nullable']) for item in inspect(conn).get_columns(table)}
        if actual != expected_columns:
            raise RuntimeError('Reactive foreground columns differ')
    constraints = {}
    def add(table, suffix, definition):
        constraints[(table, table + '_' + suffix)] = definition
    add(_TABLES[0], 'pkey', 'PRIMARY KEY (version)')
    add(_TABLES[0], 'version_check', 'CHECK ((version = 1))')
    add(_TABLES[1], 'pkey', 'PRIMARY KEY (organization_id)')
    add(_TABLES[1], 'organization_id_fkey', 'FOREIGN KEY (organization_id) REFERENCES merchant_identity_organizations(id)')
    add(_TABLES[1], 'grant_id_fkey', 'FOREIGN KEY (grant_id) REFERENCES reactive_operating_grants(id)')
    for column in ('epoch', 'backend_pid'):
        add(_TABLES[1], column + '_check', 'CHECK ((' + column + ' > 0))')
    add(_TABLES[1], 'created_at_check', 'CHECK ((created_at >= 0))')
    add(_TABLES[1], 'check', 'CHECK ((expires_at > created_at))')
    add(_TABLES[2], 'pkey', 'PRIMARY KEY (queue_id, revision)')
    for column, target in [('queue_id', 'reactive_operating_queue'), ('organization_id', 'merchant_identity_organizations'),
                           ('deployment_id', 'reactive_operating_deployments'), ('grant_id', 'reactive_operating_grants')]:
        add(_TABLES[2], column + '_fkey', 'FOREIGN KEY (' + column + ') REFERENCES ' + target + '(id)')
    for column in ('revision', 'fence_epoch'):
        add(_TABLES[2], column + '_check', 'CHECK ((' + column + ' > 0))')
    add(_TABLES[2], 'created_at_check', 'CHECK ((created_at >= 0))')
    actual = conn.execute(text('''SELECT c.relname,x.conname,pg_get_constraintdef(x.oid),x.convalidated,x.condeferrable
        FROM pg_constraint x JOIN pg_class c ON c.oid=x.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=current_schema() AND c.relname LIKE 'reactive_foreground_%' ''')).all()
    if ({(table, name): definition for table, name, definition, _, _ in actual} != constraints
            or any(not valid or deferred for _, _, _, valid, deferred in actual)):
        raise RuntimeError('Reactive foreground constraints differ')
    bodies = dict(re.findall(r'CREATE FUNCTION (reactive_foreground_\w+)\(\) RETURNS trigger LANGUAGE plpgsql AS \$\$(.*?)\$\$;',
                             _MIGRATION.read_text(), flags=re.DOTALL))
    functions = conn.execute(text('''SELECT p.proname,p.prosrc,p.prosecdef,p.proconfig,l.lanname
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace JOIN pg_language l ON l.oid=p.prolang
        WHERE n.nspname=current_schema() AND p.proname LIKE 'reactive_foreground_%' ''')).all()
    if (len(functions) != len(bodies) or any(name not in bodies or body != bodies[name]
            or security or settings is not None or language != 'plpgsql'
            for name, body, security, settings, language in functions)):
        raise RuntimeError('Reactive foreground guards differ')
    expected_triggers = {}
    for table in _TABLES:
        function = 'reactive_foreground_fence_guard' if table == _TABLES[1] else 'reactive_foreground_immutable'
        expected_triggers[(table, table + '_guard')] = (27, function)
        expected_triggers[(table, table + '_truncate')] = (34, function)
    actual = conn.execute(text('''SELECT c.relname,t.tgname,t.tgtype,p.proname
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_proc p ON p.oid=t.tgfoid WHERE n.nspname=current_schema() AND p.pronamespace=n.oid
        AND NOT t.tgisinternal AND t.tgqual IS NULL AND t.tgnargs=0 AND octet_length(t.tgargs)=0
        AND t.tgenabled IN ('O','A') AND c.relname LIKE 'reactive_foreground_%' ''')).all()
    if {(table, name): (kind, function) for table, name, kind, function in actual} != expected_triggers:
        raise RuntimeError('Reactive foreground triggers differ')
    if verify_operations:
        from commerce.reactive_operations import _verify
        _verify(conn)


def migrate_foreground(engine):
    """Explicit additive017, including validated correction of016's NULL CHECK."""
    from commerce.reactive_operations import _verify
    if engine.dialect.name != 'postgresql':
        raise ValueError('Reactive foreground requires PostgreSQL')
    with engine.begin() as conn:
        conn.exec_driver_sql('SELECT pg_advisory_xact_lock(482916281)')
        _verify(conn)
        existing = set(inspect(conn).get_table_names()) & set(_TABLES)
        if existing:
            _verify_foreground(conn)
            return
        sql = _MIGRATION.read_text()
        conn.exec_driver_sql(sql)
        conn.execute(text('INSERT INTO reactive_foreground_schema(version,checksum) VALUES(1,:checksum)'),
                     {'checksum': _sha(sql)})
        _verify_foreground(conn)


@dataclass(frozen=True)
class WorkerFence:
    organization_id: str
    token: str = field(repr=False)
    epoch: int
    backend_pid: int
    advisory_key: int
    grant_id: str
    expires_at: int
    _checker: Callable = field(repr=False, compare=False)

    def check(self):
        self._checker()


def assert_worker_fence(conn, organization_id, fence, *, clock=time.time):
    """Inside caller authority transaction; never grants membership or spending.

    Unfenced legacy operations remain supported until that organization's first
    session. Once a fence row exists it is retained forever, even after release.
    """
    _actor(organization_id)
    if not inspect(conn).has_table(_TABLES[0]):
        if set(_TABLES) & set(inspect(conn).get_table_names()):
            raise RuntimeError('Partial unmanaged Reactive foreground schema')
        if fence is not None:
            raise PermissionError('Reactive worker fence unavailable')
        return
    _verify_foreground(conn)
    row = conn.execute(text('SELECT * FROM reactive_foreground_fences WHERE organization_id=:org FOR UPDATE'),
                       {'org': organization_id}).mappings().first()
    if row is None and fence is None:
        return
    if not isinstance(fence, WorkerFence) or fence.organization_id != organization_id:
        raise PermissionError('Current Reactive worker fence required')
    fence.check()
    if (row is None or not row['active'] or row['expires_at'] <= int(clock())
            or any(row[key] != getattr(fence, key) for key in
                   ('token', 'epoch', 'backend_pid', 'advisory_key', 'grant_id', 'expires_at'))
            or not _lock_owned(conn, fence.backend_pid, fence.advisory_key)):
        raise PermissionError('Stale, expired or lost Reactive worker fence')


class ForegroundStore:
    def __init__(self, operations, *, clock=None):
        from commerce.reactive_operations import ReactiveOperations
        if not isinstance(operations, ReactiveOperations):
            raise ValueError('Verified Reactive operating store required')
        self.operations, self.engine = operations, operations.engine
        self.clock = operations.clock if clock is None else clock
        with operations._transaction() as conn:
            _verify_foreground(conn)

    def assert_fence(self, conn, organization_id, fence):
        self.operations._guard(conn)
        return assert_worker_fence(conn, organization_id, fence, clock=self.clock)

    @contextmanager
    def session(self, grant_id, *, seconds=900):
        _id(grant_id)
        _integer(seconds, 1, 900)
        # No connection is returned to the pool while it owns our advisory lock.
        connection, acquired, fence, lost = None, False, None, [False]
        try:
            with self.operations._transaction() as conn:
                grant, _, _ = self.operations.assert_authority(conn, grant_id)
                organization = grant['organization_id']
            connection = self.engine.connect()
            self.operations._guard(connection)
            pid = connection.execute(text('SELECT pg_backend_pid()')).scalar_one()
            key = _key(organization)
            acquired = connection.execute(text('SELECT pg_try_advisory_lock(:key)'), {'key': key}).scalar_one()
            connection.commit()
            if not acquired:
                raise PermissionError('Another Reactive worker already owns this organization')

            def check():
                if lost[0] or connection.closed or connection.invalidated:
                    raise PermissionError('Reactive worker connection or lock lost')
                try:
                    actual_pid = connection.execute(text('SELECT pg_backend_pid()')).scalar_one()
                    owned = actual_pid == pid and _lock_owned(connection, pid, key)
                    connection.commit()
                    if not owned:
                        lost[0] = True
                        raise PermissionError('Reactive worker connection or lock lost')
                except SQLAlchemyError:
                    lost[0] = True
                    raise PermissionError('Reactive worker connection or lock lost') from None

            now = _integer(int(self.clock()))
            with self.operations._transaction() as conn:
                grant, _, _ = self.operations.assert_authority(conn, grant_id)
                check()
                previous = conn.execute(text('SELECT * FROM reactive_foreground_fences WHERE organization_id=:org FOR UPDATE'),
                                        {'org': organization}).mappings().first()
                epoch = 1 if previous is None else _integer(previous['epoch'] + 1, 1)
                token, expires = uuid4().hex, min(now + seconds, grant['expires_at'])
                params = dict(org=organization, token=token, epoch=epoch, grant=grant_id,
                              pid=pid, key=key, now=now, expires=expires)
                conn.execute(text('''INSERT INTO reactive_foreground_fences
                    (organization_id,token,epoch,grant_id,backend_pid,advisory_key,created_at,expires_at,active)
                    VALUES(:org,:token,:epoch,:grant,:pid,:key,:now,:expires,true)
                    ON CONFLICT(organization_id) DO UPDATE SET token=EXCLUDED.token,epoch=EXCLUDED.epoch,
                    grant_id=EXCLUDED.grant_id,backend_pid=EXCLUDED.backend_pid,created_at=EXCLUDED.created_at,
                    expires_at=EXCLUDED.expires_at,active=true'''), params)
                fence = WorkerFence(organization, token, epoch, pid, key, grant_id, expires, check)
            yield fence
        except SQLAlchemyError:
            raise RuntimeError('Reactive foreground storage unavailable') from None
        finally:
            # Release is not renewed inference authority; it still works after a
            # grant is revoked. A stale context cannot deactivate its replacement.
            try:
                if fence is not None:
                    with self.operations._transaction() as conn:
                        conn.execute(text('''UPDATE reactive_foreground_fences SET active=false
                            WHERE organization_id=:org AND token=:token AND epoch=:epoch'''),
                            {'org': fence.organization_id, 'token': fence.token, 'epoch': fence.epoch})
            finally:
                if connection is not None:
                    try:
                        if acquired and not connection.closed and not connection.invalidated:
                            connection.execute(text('SELECT pg_advisory_unlock(:key)'), {'key': key})
                            connection.commit()
                    except SQLAlchemyError:
                        connection.invalidate()
                    finally:
                        lost[0] = True
                        connection.close()

    def _context(self, conn, grant_id, queue_id, lease_token, fence):
        if not isinstance(fence, WorkerFence):
            raise PermissionError('Current Reactive worker fence required')
        grant, deployment, _ = self.operations.assert_authority(conn, grant_id)
        self.assert_fence(conn, grant['organization_id'], fence)
        if fence.grant_id != grant_id:
            raise PermissionError('Current worker grant required')
        row = conn.execute(text('SELECT * FROM reactive_operating_queue WHERE id=:id FOR UPDATE'),
                           {'id': _id(queue_id)}).mappings().first()
        if (row is None or row['organization_id'] != grant['organization_id']
                or row['deployment_id'] != grant['deployment_id'] or row['state'] != 'LEASED'
                or row['lease_token'] != _id(lease_token) or row['lease_until'] <= int(self.clock())
                or _sha(row['event_json']) != row['event_digest']):
            raise PermissionError('Current unbilled discovery lease required')
        return grant, deployment, row

    def _last(self, conn, grant, deployment, queue, fence):
        row = conn.execute(text('''SELECT * FROM reactive_foreground_progress WHERE queue_id=:id
            ORDER BY revision DESC LIMIT 1'''), {'id': queue['id']}).mappings().first()
        if row is None:
            return 0, None
        if (row['organization_id'] != grant['organization_id'] or row['deployment_id'] != deployment['id']
                or row['policy_digest'] != deployment['policy_digest'] or row['fence_epoch'] > fence.epoch
                or _sha(row['progress_json']) != row['progress_digest']):
            raise RuntimeError('Reactive search progress integrity mismatch')
        # A replacement grant has new authority; old progress remains retained
        # but cannot silently carry its approved scope into that new grant.
        return row['revision'], json.loads(row['progress_json']) if row['grant_id'] == grant['id'] else None

    def load_progress(self, grant_id, queue_id, lease_token, fence):
        with self.operations._transaction() as conn:
            grant, deployment, queue = self._context(conn, grant_id, queue_id, lease_token, fence)
            return self._last(conn, grant, deployment, queue, fence)

    def save_progress(self, grant_id, queue_id, lease_token, fence, *, expected_revision, progress):
        _integer(expected_revision)
        if not isinstance(progress, dict):
            raise ValueError('Bounded correlation progress object required')
        raw = _json(progress)
        with self.operations._transaction() as conn:
            grant, deployment, queue = self._context(conn, grant_id, queue_id, lease_token, fence)
            revision, _ = self._last(conn, grant, deployment, queue, fence)
            if revision != expected_revision:
                raise ValueError('Search progress revision conflict')
            revision = _integer(revision + 1, 1)
            conn.execute(text('''INSERT INTO reactive_foreground_progress
                (queue_id,revision,organization_id,deployment_id,grant_id,policy_digest,fence_epoch,
                 lease_token,progress_json,progress_digest,created_at)
                VALUES(:queue,:revision,:org,:dep,:grant,:policy,:epoch,:lease,:raw,:digest,:now)'''),
                dict(queue=queue_id, revision=revision, org=grant['organization_id'], dep=deployment['id'],
                     grant=grant_id, policy=deployment['policy_digest'], epoch=fence.epoch, lease=lease_token,
                     raw=raw, digest=_sha(raw), now=int(self.clock())))
            return revision

    def renew_discovery(self, grant_id, queue_id, lease_token, fence):
        with self.operations._transaction() as conn:
            _, _, row = self._context(conn, grant_id, queue_id, lease_token, fence)
            until = int(self.clock()) + 60
            conn.execute(text('UPDATE reactive_operating_queue SET lease_until=:until WHERE id=:id'),
                         {'until': until, 'id': queue_id})
            return dict(row, lease_until=until)
