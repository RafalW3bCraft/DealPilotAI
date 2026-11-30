"""Explicit PostgreSQL operations journal; no RPC, inference or automatic retry.

Actor identifiers are not credentials. Trusted session/operator code supplies them.
`bind_dispatch` belongs in the SAME transaction as ReactiveAdvice's durable claim;
it never creates a second model attempt or increments the advice usage counter.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import time
from uuid import uuid4

from sqlalchemy import inspect, select, text
from sqlalchemy.exc import SQLAlchemyError

from commerce.merchant_catalog import tenant_products
from commerce.merchant_directory import _actor, platform_memberships, storefronts
from commerce.reactive_advice import _canonical_check, _verify_schema as verify_advice_schema

_MIGRATION = Path(__file__).resolve().parents[1] / 'migrations/016_reactive_operations.sql'
_PREFIX = 'reactive_operating_'
_TABLES = ('schema', 'deployments', 'grants', 'cursors', 'queue', 'observations', 'reconciliations')
_KINDS = {'OBSERVED', 'INVALIDATED', 'CANONICAL', 'UNAVAILABLE', 'REVIEW'}
_LOCK_TABLES = ('platform_memberships', 'merchant_storefronts', 'tenant_products')


def _json(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    if len(raw.encode()) > 32768:
        raise ValueError('Bounded operations metadata required')
    return raw


def _sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def _integer(value, minimum=0, maximum=2**63 - 1):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Bounded integer required')
    return value


def _id(value):
    if not isinstance(value, str) or not re.fullmatch('[a-f0-9]{32}', value):
        raise ValueError('Invalid operating record identifier')
    return value


def _hex(value, length):
    if not isinstance(value, str) or not re.fullmatch('0x[a-fA-F0-9]{' + str(length * 2) + '}', value):
        raise ValueError('Invalid event reference')
    return value.lower()


def _constraints(*, foreground=False):
    expected = {}
    def add(table, suffix, definition):
        expected[(_PREFIX + table, _PREFIX + table + '_' + suffix)] = definition
    for name in _TABLES:
        add(name, 'pkey', 'PRIMARY KEY (' + ('version' if name == 'schema' else 'deployment_id, chain_id' if name == 'cursors' else 'id') + ')')
    for name in ('deployments', 'grants', 'queue'):
        add(name, 'organization_id_fkey', 'FOREIGN KEY (organization_id) REFERENCES merchant_identity_organizations(id)')
    for name in ('grants', 'cursors', 'queue'):
        add(name, 'deployment_id_fkey', 'FOREIGN KEY (deployment_id) REFERENCES reactive_operating_deployments(id)')
    for name in ('observations', 'reconciliations'):
        add(name, 'queue_id_fkey', 'FOREIGN KEY (queue_id) REFERENCES reactive_operating_queue(id)')
    add('schema', 'version_check', 'CHECK ((version = 1))')
    add('deployments', 'created_at_check', 'CHECK ((created_at >= 0))')
    add('grants', 'epoch_check', 'CHECK ((epoch > 0))')
    add('grants', 'check', 'CHECK ((expires_at > created_at))')
    add('grants', 'check1', ('CHECK ((((revoked_at IS NULL) AND (revoked_by IS NULL)) OR ((revoked_at IS NOT NULL) AND (revoked_at >= created_at) AND (revoked_by IS NOT NULL))))'
        if foreground else 'CHECK ((((revoked_at IS NULL) AND (revoked_by IS NULL)) OR ((revoked_at >= created_at) AND (revoked_by IS NOT NULL))))'))
    add('grants', 'organization_id_epoch_key', 'UNIQUE (organization_id, epoch)')
    add('cursors', 'chain_id_check', 'CHECK ((chain_id > 0))')
    add('cursors', 'next_block_check', 'CHECK ((next_block >= 0))')
    add('queue', 'event_key_key', 'UNIQUE (event_key)')
    add('queue', 'advice_run_id_fkey', 'FOREIGN KEY (advice_run_id) REFERENCES reactive_advice_runs(id)')
    add('queue', 'state_check', "CHECK ((((state)::text = 'DISCOVERED'::text) OR ((state)::text = 'LEASED'::text) OR ((state)::text = 'DISPATCHED'::text)))")
    add('queue', 'check', "CHECK (((((state)::text = 'DISCOVERED'::text) AND (lease_token IS NULL) AND (lease_until IS NULL) AND (worker IS NULL) AND (advice_run_id IS NULL)) OR (((state)::text = 'LEASED'::text) AND (lease_token IS NOT NULL) AND (lease_until IS NOT NULL) AND (worker IS NOT NULL) AND (advice_run_id IS NULL)) OR (((state)::text = 'DISPATCHED'::text) AND (lease_token IS NOT NULL) AND (lease_until IS NOT NULL) AND (worker IS NOT NULL) AND (advice_run_id IS NOT NULL))))")
    return expected


def _verify(conn):
    verify_advice_schema(conn)
    names = {_PREFIX + name for name in _TABLES}
    if not names <= set(inspect(conn).get_table_names()):
        raise RuntimeError('Apply explicit Reactive operations migration first')
    for table in _LOCK_TABLES:
        marker = next((column for column in inspect(conn).get_columns(table)
                       if column['name'] == 'reactive_lock_marker'), None)
        if (marker is None or str(marker['type']) != 'BIGINT' or marker['nullable']
                or marker['default'] not in ('0', '0::bigint')):
            raise RuntimeError('Reactive operations row-lock marker differs')
    expected = hashlib.sha256(_MIGRATION.read_bytes()).hexdigest()
    if conn.execute(text('SELECT version,checksum FROM reactive_operating_schema')).all() != [(1, expected)]:
        raise RuntimeError('Reactive operations migration checksum mismatch')
    foreground = inspect(conn).has_table('reactive_foreground_schema')
    if foreground:
        from commerce.reactive_foreground_store import _verify_foreground
        _verify_foreground(conn, verify_operations=False)
    constraints = conn.execute(text("""SELECT t.relname,x.conname,pg_get_constraintdef(x.oid),
        x.convalidated,x.condeferrable FROM pg_constraint x JOIN pg_class t ON t.oid=x.conrelid
        JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname=current_schema()
        AND t.relname LIKE 'reactive_operating_%' """)).all()
    if ({(table, name): _canonical_check(definition) for table, name, definition, _, _ in constraints} != _constraints(foreground=foreground)
            or any(not validated or deferred for _, _, _, validated, deferred in constraints)):
        raise RuntimeError('Reactive operations constraints differ')
    for table, ddl in re.findall(r'CREATE TABLE (reactive_operating_\w+) \((.*?)\n\);', _MIGRATION.read_text(), re.DOTALL):
        expected_columns = {}
        for name, kind, rest in re.findall(r'(?:^|,)\s*(\w+)\s+(INTEGER|BIGINT|VARCHAR\(\d+\)|TEXT)([^,\n]*)', ddl):
            expected_columns[name] = (kind, 'NOT NULL' not in rest and 'PRIMARY KEY' not in rest)
        actual_columns = {item['name']: (str(item['type']), item['nullable']) for item in inspect(conn).get_columns(table)}
        if actual_columns != expected_columns:
            raise RuntimeError('Reactive operations columns differ')
    # Guards are part of the acceptance boundary: disabled/replaced guards fail closed.
    bodies = dict(re.findall(r'CREATE FUNCTION (reactive_operating_\w+)\(\) RETURNS trigger LANGUAGE plpgsql AS \$\$(.*?)\$\$;',
        _MIGRATION.read_text(), flags=re.DOTALL))
    functions = conn.execute(text('''SELECT p.proname,p.prosrc,p.prosecdef,p.proconfig,l.lanname
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        JOIN pg_language l ON l.oid=p.prolang WHERE n.nspname=current_schema()
        AND p.proname LIKE 'reactive_operating_%' ''')).all()
    if (len(functions) != len(bodies) or any(name not in bodies or body != bodies[name]
            or security or settings is not None or language != 'plpgsql'
            for name, body, security, settings, language in functions)):
        raise RuntimeError('Reactive operating guards differ')
    triggers = conn.execute(text('''SELECT c.relname,t.tgname,t.tgtype,p.proname
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_proc p ON p.oid=t.tgfoid
        WHERE n.nspname=current_schema() AND NOT t.tgisinternal AND p.pronamespace=n.oid
        AND t.tgqual IS NULL AND t.tgnargs=0 AND octet_length(t.tgargs)=0
        AND t.tgenabled IN ('O','A') AND c.relname LIKE 'reactive_operating_%' ''')).all()
    expected_triggers = {}
    for name in _TABLES:
        table = _PREFIX + name
        function = (_PREFIX + {'grants': 'grant_guard', 'cursors': 'cursor_guard',
            'queue': 'queue_guard'}.get(name, 'immutable'))
        expected_triggers[(table, table + '_guard')] = (27, function)
        expected_triggers[(table, table + '_truncate')] = (34, function)
    if {(table, name): (kind, function) for table, name, kind, function in triggers} != expected_triggers:
        raise RuntimeError('Reactive operating triggers differ')


def migrate_operations(engine):
    """Explicit additive migration, requiring verified 014; never startup DDL."""
    if engine.dialect.name != 'postgresql':
        raise ValueError('Reactive operations requires PostgreSQL')
    with engine.begin() as conn:
        conn.exec_driver_sql('SELECT pg_advisory_xact_lock(482916280)')
        verify_advice_schema(conn)
        inspector = inspect(conn)
        if inspector.has_table(_PREFIX + 'schema'):
            _verify(conn)
            return
        if any(inspector.has_table(_PREFIX + name) for name in _TABLES):
            raise RuntimeError('Partial unmanaged Reactive operations schema')
        sql = _MIGRATION.read_text()
        conn.exec_driver_sql(sql)
        conn.execute(text('INSERT INTO reactive_operating_schema(version,checksum) VALUES(1,:checksum)'),
            {'checksum': _sha(sql)})
        _verify(conn)


class ReactiveOperations:
    """Trusted internal journal. No network I/O or model dispatch takes place here."""
    def __init__(self, directory, *, clock=time.time, require_restricted_role=True):
        if type(require_restricted_role) is not bool:
            raise ValueError('Restricted role setting must be an explicit boolean')
        if directory.engine.dialect.name != 'postgresql':
            raise ValueError('Reactive operations requires PostgreSQL')
        self.directory, self.engine, self.clock = directory, directory.engine, clock
        self.require_restricted_role = require_restricted_role
        with self._transaction() as conn:
            _verify(conn)

    @contextmanager
    def _transaction(self):
        """Recheck pooled connections and sanitize storage failures, including commit.

        The explicit false setting is for isolated local qualification/tests only.
        Production runtime connections must authenticate directly as the runtime
        LOGIN role: SET ROLE beneath an administrator session is never accepted.
        """
        try:
            with self.engine.begin() as conn:
                self._guard(conn)
                yield conn
        except SQLAlchemyError:
            raise RuntimeError('Reactive operations storage unavailable') from None

    def _guard(self, conn):
        if self.require_restricted_role:
            self._restricted(conn)

    @staticmethod
    def _restricted(conn):
        role = conn.execute(text('''SELECT rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls,
            NOT rolcanlogin, current_user<>session_user
            FROM pg_roles WHERE rolname=current_user''')).one()
        unsafe = conn.execute(text('''SELECT EXISTS(SELECT 1 FROM pg_class c
            JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=current_schema()
            AND (c.relname LIKE 'reactive_%' OR c.relname IN
                ('platform_memberships','merchant_storefronts','tenant_products'))
            AND (pg_has_role(current_user,c.relowner,'MEMBER')
            OR has_table_privilege(current_user,c.oid,'DELETE,TRUNCATE,TRIGGER')))
            OR has_schema_privilege(current_user,current_schema(),'CREATE')
            OR EXISTS(SELECT 1 FROM pg_roles WHERE (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
                AND pg_has_role(current_user,oid,'MEMBER'))
            OR EXISTS(SELECT 1 FROM pg_roles WHERE rolname LIKE 'pg\\_%' ESCAPE '\\'
                AND pg_has_role(current_user,oid,'MEMBER'))
            OR EXISTS(SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                WHERE n.nspname=current_schema() AND
                (pg_has_role(current_user,p.proowner,'MEMBER') OR
                (p.prosecdef AND has_function_privilege(current_user,p.oid,'EXECUTE'))))''')).scalar_one()
        if any(role) or unsafe:
            raise PermissionError('Restricted non-owner PostgreSQL runtime role required')
        # Triggers are defense in depth, not permission to grant UPDATE over
        # retained identity, policy, quote or schema metadata. Effective column
        # privileges include privileges inherited through PUBLIC/role membership.
        updates = {
            **{table: {'reactive_lock_marker'} for table in _LOCK_TABLES},
            'reactive_advice_runs': {'state', 'result_json', 'result_sha256', 'updated_at'},
            'reactive_advice_usage': {'attempts'},
            'reactive_operating_grants': {'revoked_at', 'revoked_by'},
            'reactive_operating_cursors': {'next_block'},
            'reactive_operating_queue': {'state', 'lease_token', 'lease_until', 'worker', 'advice_run_id'},
            'reactive_foreground_fences': {'token', 'epoch', 'grant_id', 'backend_pid', 'created_at', 'expires_at', 'active'},
        }
        inserts = {'reactive_advice_runs', 'reactive_advice_usage',
            'reactive_foreground_fences', 'reactive_foreground_progress', *(
            _PREFIX + name for name in _TABLES if name != 'schema')}
        columns = conn.execute(text('''SELECT c.relname,a.attname,
            has_column_privilege(current_user,c.oid,a.attnum,'INSERT'),
            has_column_privilege(current_user,c.oid,a.attnum,'UPDATE')
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            JOIN pg_attribute a ON a.attrelid=c.oid WHERE n.nspname=current_schema()
            AND (c.relname LIKE 'reactive_%' OR c.relname IN
                ('platform_memberships','merchant_storefronts','tenant_products'))
            AND a.attnum>0 AND NOT a.attisdropped''')).all()
        if any((insert and table not in inserts) or (update and column not in updates.get(table, set()))
                for table, column, insert, update in columns):
            raise PermissionError('Restricted non-owner PostgreSQL runtime role required')

    def _member(self, conn, actor, organization):
        self._guard(conn)
        _actor(actor)
        _actor(organization)
        profile = conn.execute(select(storefronts).where(
            storefronts.c.organization_id == organization).with_for_update()).mappings().first()
        role = conn.execute(select(platform_memberships.c.role).where(
            platform_memberships.c.actor_id == actor,
            platform_memberships.c.organization_id == organization).with_for_update()).scalar_one_or_none()
        if profile is None or profile['status'] != 'approved' or role not in {'owner', 'operator'}:
            raise PermissionError('Current approved merchant authority required')

    def register_deployment(self, actor, organization_id, policy):
        """Retain an immutable, reviewed policy; caller must validate protocol policy."""
        if not isinstance(policy, dict) or not policy:
            raise ValueError('Reviewed deployment policy required')
        raw = _json(policy)
        row = dict(id=uuid4().hex, organization_id=organization_id, actor_id=actor,
            policy_json=raw, policy_digest=_sha(raw), created_at=int(self.clock()))
        with self._transaction() as conn:
            self._member(conn, actor, organization_id)
            conn.execute(text('''INSERT INTO reactive_operating_deployments
                (id,organization_id,actor_id,policy_json,policy_digest,created_at)
                VALUES(:id,:organization_id,:actor_id,:policy_json,:policy_digest,:created_at)'''), row)
        return row

    def get_deployment(self, deployment_id, *, conn=None):
        """Internal retained policy lookup; not an authorization or public read API."""
        if conn is None:
            with self._transaction() as connection:
                return self.get_deployment(deployment_id, conn=connection)
        self._guard(conn)
        row = conn.execute(text('SELECT * FROM reactive_operating_deployments WHERE id=:id'),
            {'id': _id(deployment_id)}).mappings().first()
        if row is None or _sha(row['policy_json']) != row['policy_digest']:
            raise PermissionError('Retained deployment unavailable')
        return dict(row)

    def issue_grant(self, actor, organization_id, deployment_id, grant_payload):
        """Create a new org-wide epoch, superseding every older grant, max2 calls/day.

        Payload: sku_versions {sku: integer}, provider, model, expires_at and
        max_daily_calls(1..2). No provider key belongs in this retained payload.
        """
        required = {'sku_versions', 'provider', 'model', 'expires_at', 'max_daily_calls'}
        if not isinstance(grant_payload, dict) or set(grant_payload) != required:
            raise ValueError('Exact bounded inference grant required')
        versions = grant_payload['sku_versions']
        if not isinstance(versions, dict) or not 1 <= len(versions) <= 20:
            raise ValueError('Bounded SKU versions required')
        for sku, version in versions.items():
            if not isinstance(sku, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}', sku):
                raise ValueError('Invalid SKU binding')
            _integer(version, 1)
        for field in ('provider', 'model'):
            if not isinstance(grant_payload[field], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./:-]{0,199}', grant_payload[field]):
                raise ValueError('Explicit provider/model required')
        _integer(grant_payload['max_daily_calls'], 1, 2)
        now = _integer(int(self.clock()))
        _integer(grant_payload['expires_at'], now + 1, now + 3600)
        raw = _json(grant_payload)
        with self._transaction() as conn:
            self._member(conn, actor, organization_id)
            deployment = self.get_deployment(deployment_id, conn=conn)
            if deployment['organization_id'] != organization_id:
                raise PermissionError('Deployment organization mismatch')
            epoch = conn.execute(text('SELECT COALESCE(MAX(epoch),0)+1 FROM reactive_operating_grants WHERE organization_id=:org'),
                {'org': organization_id}).scalar_one()
            row = dict(id=uuid4().hex, deployment_id=deployment_id, organization_id=organization_id,
                actor_id=actor, epoch=epoch, grant_json=raw, grant_digest=_sha(raw),
                expires_at=grant_payload['expires_at'], created_at=now, revoked_at=None, revoked_by=None)
            conn.execute(text('''INSERT INTO reactive_operating_grants
                (id,deployment_id,organization_id,actor_id,epoch,grant_json,grant_digest,expires_at,created_at,revoked_at,revoked_by)
                VALUES(:id,:deployment_id,:organization_id,:actor_id,:epoch,:grant_json,:grant_digest,:expires_at,:created_at,:revoked_at,:revoked_by)'''), row)
            self.assert_authority(conn, row['id'])
            return row

    def assert_authority(self, conn, grant_id, *, phase='claim'):
        """Lock/check current authority inside caller claim/publication transaction.

        Returns (grant row, deployment row, decoded payload). No quota increment.
        Root's Advice must compare provider/model, policy and exact SKU bindings.
        """
        self._guard(conn)
        if phase not in {'claim', 'publish'}:
            raise ValueError('Unknown authority phase')
        grant = conn.execute(text('SELECT * FROM reactive_operating_grants WHERE id=:id'),
            {'id': _id(grant_id)}).mappings().first()
        if grant is None:
            raise PermissionError('Inference authority unavailable')
        self._member(conn, grant['actor_id'], grant['organization_id'])
        # Serialize grant issue/revoke, claim and publication with the storefront lock.
        latest = conn.execute(text('SELECT MAX(epoch) FROM reactive_operating_grants WHERE organization_id=:org'),
            {'org': grant['organization_id']}).scalar_one()
        grant = conn.execute(text('SELECT * FROM reactive_operating_grants WHERE id=:id FOR UPDATE'),
            {'id': grant_id}).mappings().one()
        if (latest != grant['epoch'] or grant['revoked_at'] is not None or grant['revoked_by'] is not None
                or int(self.clock()) >= grant['expires_at'] or _sha(grant['grant_json']) != grant['grant_digest']):
            raise PermissionError('Stale, expired or revoked inference authority')
        deployment = self.get_deployment(grant['deployment_id'], conn=conn)
        if deployment['organization_id'] != grant['organization_id']:
            raise PermissionError('Deployment organization mismatch')
        payload = json.loads(grant['grant_json'])
        for sku, version in sorted(payload['sku_versions'].items()):
            row = conn.execute(select(tenant_products).where(
                tenant_products.c.organization_id == grant['organization_id'],
                tenant_products.c.sku == sku).with_for_update()).mappings().first()
            if row is None or row['version'] != version or row['content'].get('active') is not True:
                raise PermissionError('Current published SKU version required')
        return dict(grant), deployment, payload

    def revoke_grant(self, actor, grant_id):
        with self._transaction() as conn:
            row = conn.execute(text('SELECT organization_id FROM reactive_operating_grants WHERE id=:id'),
                {'id': _id(grant_id)}).mappings().first()
            if row is None:
                raise PermissionError('Inference authority unavailable')
            self._member(conn, actor, row['organization_id'])
            conn.execute(text('''UPDATE reactive_operating_grants SET revoked_at=:now,revoked_by=:actor
                WHERE id=:id AND revoked_at IS NULL'''), {'now': int(self.clock()), 'id': grant_id, 'actor': actor})

    @staticmethod
    def logical_event_key(chain_id, event):
        """Stable across reorg block hashes and grant/deployment rotations."""
        _integer(chain_id, 1)
        if not isinstance(event, dict):
            raise ValueError('Event metadata required')
        return _sha(_json([chain_id, _hex(event.get('contract'), 20),
            _hex(event.get('tx_hash'), 32), _integer(event.get('log_index'), 0, 2**31 - 1)]))

    def cursor(self, grant_id, chain_id):
        _integer(chain_id, 1)
        with self._transaction() as conn:
            grant, _, _ = self.assert_authority(conn, grant_id)
            return conn.execute(text('SELECT next_block FROM reactive_operating_cursors WHERE deployment_id=:dep AND chain_id=:chain'),
                {'dep': grant['deployment_id'], 'chain': chain_id}).scalar_one_or_none()

    def discover(self, grant_id, chain_id, *, expected_cursor, next_block, events, overlap_blocks=12):
        """Atomically append bounded discoveries and CAS-advance one chain cursor.

        First expected_cursor selects the operator-reviewed starting block. RPC
        verification is caller-owned; discovered metadata is never trusted proof.
        """
        _integer(chain_id, 1)
        _integer(expected_cursor)
        _integer(next_block, expected_cursor + 1, expected_cursor + 100)
        _integer(overlap_blocks, 0, 100)
        if not isinstance(events, list) or len(events) > 500:
            raise ValueError('Bounded discovery batch required')
        prepared = []
        for event in events:
            key = self.logical_event_key(chain_id, event)
            _hex(event.get('block_hash'), 32)
            _integer(event.get('block_number'), max(0, expected_cursor - overlap_blocks), next_block - 1)
            raw = _json(dict(event, chain_id=chain_id))
            prepared.append((key, raw))
        with self._transaction() as conn:
            grant, _, _ = self.assert_authority(conn, grant_id)
            params = {'dep': grant['deployment_id'], 'chain': chain_id}
            current = conn.execute(text('SELECT next_block FROM reactive_operating_cursors WHERE deployment_id=:dep AND chain_id=:chain FOR UPDATE'), params).scalar_one_or_none()
            if current is not None and current != expected_cursor:
                raise ValueError('Discovery cursor conflict')
            result = []
            for key, raw in prepared:
                row = dict(id=uuid4().hex, deployment_id=grant['deployment_id'], organization_id=grant['organization_id'],
                    event_key=key, event_json=raw, event_digest=_sha(raw), state='DISCOVERED', created_at=int(self.clock()))
                conn.execute(text('''INSERT INTO reactive_operating_queue
                    (id,deployment_id,organization_id,event_key,event_json,event_digest,state,created_at)
                    VALUES(:id,:deployment_id,:organization_id,:event_key,:event_json,:event_digest,:state,:created_at)
                    ON CONFLICT(event_key) DO NOTHING'''), row)
                old = conn.execute(text('SELECT * FROM reactive_operating_queue WHERE event_key=:key'), {'key': key}).mappings().one()
                if old['organization_id'] != grant['organization_id']:
                    raise PermissionError('Event already bound to another organization')
                result.append(dict(old))
            conn.execute(text('''INSERT INTO reactive_operating_cursors(deployment_id,chain_id,next_block)
                VALUES(:dep,:chain,:next) ON CONFLICT(deployment_id,chain_id)
                DO UPDATE SET next_block=EXCLUDED.next_block'''), dict(params, next=next_block))
            return result

    def queue(self, grant_id):
        with self._transaction() as conn:
            grant, _, _ = self.assert_authority(conn, grant_id)
            return [dict(row) for row in conn.execute(text('''SELECT * FROM reactive_operating_queue
                WHERE deployment_id=:dep AND organization_id=:org ORDER BY created_at,id LIMIT 500'''),
                {'dep': grant['deployment_id'], 'org': grant['organization_id']}).mappings()]

    def lease(self, grant_id, *, worker='foreground', seconds=60):
        """Lease discovery only; DISPATCHED or billed Advice CLAIMED never reopens."""
        _actor(worker)
        _integer(seconds, 1, 60)
        now = int(self.clock())
        with self._transaction() as conn:
            grant, _, _ = self.assert_authority(conn, grant_id)
            row = conn.execute(text('''SELECT * FROM reactive_operating_queue
                WHERE deployment_id=:dep AND organization_id=:org AND
                (state='DISCOVERED' OR (state='LEASED' AND lease_until<=:now))
                ORDER BY created_at,id LIMIT 1 FOR UPDATE SKIP LOCKED'''),
                {'dep': grant['deployment_id'], 'org': grant['organization_id'], 'now': now}).mappings().first()
            if row is None:
                return None
            params = dict(id=row['id'], token=uuid4().hex, until=now + seconds, worker=worker)
            conn.execute(text('''UPDATE reactive_operating_queue SET state='LEASED',lease_token=:token,
                lease_until=:until,worker=:worker WHERE id=:id'''), params)
            return dict(row, state='LEASED', lease_token=params['token'], lease_until=params['until'], worker=worker)

    def bind_dispatch(self, conn, grant_id, queue_id, lease_token, advice_run_id):
        """Inside Advice claim transaction, link its existing billed claim exactly once.

        Does not create an advice run or increment usage. Caller MUST insert the
        advice claim and debit its existing organization/day usage in this SAME
        transaction. A commit without this link must abort the caller transaction.
        """
        grant, _, _ = self.assert_authority(conn, grant_id)
        params = {'id': _id(queue_id), 'run': _id(advice_run_id), 'token': _id(lease_token)}
        row = conn.execute(text('SELECT * FROM reactive_operating_queue WHERE id=:id FOR UPDATE'), params).mappings().first()
        run = conn.execute(text('SELECT * FROM reactive_advice_runs WHERE id=:run FOR UPDATE'), params).mappings().first()
        if (row is None or run is None or row['organization_id'] != grant['organization_id']
                or row['deployment_id'] != grant['deployment_id'] or run['organization_id'] != grant['organization_id']
                or run['actor_id'] != grant['actor_id'] or run['origin_key'] != row['event_key']
                or row['lease_token'] != lease_token):
            raise PermissionError('Current discovery lease and matching advice claim required')
        if row['state'] == 'DISPATCHED' and row['advice_run_id'] == advice_run_id:
            return
        if row['state'] != 'LEASED' or row['lease_until'] <= int(self.clock()) or run['state'] != 'CLAIMED':
            raise PermissionError('Current discovery lease and uncompleted claim required')
        conn.execute(text("UPDATE reactive_operating_queue SET state='DISPATCHED',advice_run_id=:run WHERE id=:id"), params)

    def _append(self, table, grant_id, queue_id, kind, detail):
        if table not in {'reactive_operating_observations', 'reactive_operating_reconciliations'}:
            raise ValueError('Known append-only journal required')
        raw = _json(detail)
        with self._transaction() as conn:
            # Observation/reconciliation is not spending authority. Allow current
            # staff to record invalidation after an inference grant expires or a
            # catalog change makes that grant unusable; never reopen dispatch.
            grant = conn.execute(text('SELECT * FROM reactive_operating_grants WHERE id=:id'),
                {'id': _id(grant_id)}).mappings().first()
            if grant is None:
                raise PermissionError('Retained merchant grant required')
            self._member(conn, grant['actor_id'], grant['organization_id'])
            row = conn.execute(text('SELECT organization_id,deployment_id FROM reactive_operating_queue WHERE id=:id'),
                {'id': _id(queue_id)}).mappings().first()
            if row is None or row['organization_id'] != grant['organization_id'] or row['deployment_id'] != grant['deployment_id']:
                raise PermissionError('Current merchant event required')
            params = dict(id=uuid4().hex, queue_id=queue_id, actor=grant['actor_id'], kind=kind,
                detail=raw, digest=_sha(raw), now=int(self.clock()))
            # Table is selected only from the two literal callers below.
            conn.execute(text('INSERT INTO ' + table + '''(id,queue_id,actor_id,kind,detail_json,detail_digest,created_at)
                VALUES(:id,:queue_id,:actor,:kind,:detail,:digest,:now)'''), params)
            return params['id']

    def append_observation(self, grant_id, queue_id, kind, detail):
        """Append a bounded observation; never change terminal advice or free quota."""
        if kind not in _KINDS:
            raise ValueError('Known observation kind required')
        return self._append('reactive_operating_observations', grant_id, queue_id, kind, detail)

    def reconcile(self, grant_id, queue_id, reason, detail):
        """Append operator review; cannot retry inference or reset any queue state."""
        if not isinstance(reason, str) or not re.fullmatch('[a-z][a-z0-9-]{0,31}', reason):
            raise ValueError('Bounded reconciliation reason required')
        return self._append('reactive_operating_reconciliations', grant_id, queue_id, reason, detail)
