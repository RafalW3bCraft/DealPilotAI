"""Internal, opt-in Reactive → grounded AI worker with durable at-most-once cost.

An actor identifier is NOT a credential. A trusted operator/session layer must
authenticate the caller before constructing this worker. No public route or
scheduler is registered. Never retry a CLAIMED job: a crash may follow billing.
"""
from dataclasses import asdict, dataclass, field, replace
from collections.abc import Mapping
import hashlib
import json
from pathlib import Path
import re
import time
from types import MappingProxyType
from uuid import uuid4

from sqlalchemy import BigInteger, Column, MetaData, String, Table, Text, inspect, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError

from ai.agent import AIShoppingService
from commerce.merchant_directory import _actor, platform_memberships, storefronts
from commerce.merchant_catalog import MerchantCatalog, tenant_products
from commerce.published_catalog import PublishedCatalog
from integrations.reactive.advisor import advise_callback
from integrations.reactive.callback_evidence import _hex
from integrations.reactive.verified_loop import Deployment, LoopPolicy, verify_loop

_MIGRATION = Path(__file__).resolve().parents[1] / 'migrations/014_reactive_advice.sql'
metadata = MetaData()
runs = Table('reactive_advice_runs', metadata,
    Column('id', String(32), primary_key=True), Column('origin_key', String(64), nullable=False, unique=True),
    Column('organization_id', String(64), nullable=False), Column('actor_id', String(64), nullable=False),
    Column('binding_sha256', String(64), nullable=False), Column('evidence_json', Text, nullable=False),
    Column('evidence_sha256', String(64), nullable=False),
    Column('grant_json', Text, nullable=False),
    Column('model_transport', String(16), nullable=False),
    Column('state', String(16), nullable=False), Column('result_json', Text), Column('result_sha256', String(64)),
    Column('created_at', BigInteger, nullable=False), Column('updated_at', BigInteger, nullable=False))
usage = Table('reactive_advice_usage', metadata,
    Column('organization_id', String(64), primary_key=True), Column('utc_day', BigInteger, primary_key=True),
    Column('attempts', BigInteger, nullable=False))

_CONSTRAINTS = {
    'reactive_advice_runs_pkey': 'PRIMARY KEY (id)',
    'reactive_advice_runs_origin_key_key': 'UNIQUE (origin_key)',
    'reactive_advice_runs_organization_id_fkey': 'FOREIGN KEY (organization_id) REFERENCES merchant_identity_organizations(id)',
    'reactive_advice_result': "CHECK (((((state)::text = 'COMPLETED'::text) AND (result_json IS NOT NULL) AND (result_sha256 IS NOT NULL)) OR (((state)::text <> 'COMPLETED'::text) AND (result_json IS NULL) AND (result_sha256 IS NULL))))",
    'reactive_advice_state': "CHECK (((state)::text = ANY (ARRAY['CLAIMED', 'COMPLETED', 'UNAVAILABLE', 'REVIEW'])))",
    'reactive_advice_transport': "CHECK (((model_transport)::text = ANY (ARRAY['injected', 'provider-api'])))",
    'reactive_advice_time': 'CHECK ((updated_at >= created_at))',
    'reactive_advice_usage_bounds': 'CHECK (((utc_day >= 0) AND ((attempts >= 0) AND (attempts <= 100))))',
    'reactive_advice_usage_organization_id_fkey': 'FOREIGN KEY (organization_id) REFERENCES merchant_identity_organizations(id)',
    'reactive_advice_usage_pkey': 'PRIMARY KEY (organization_id, utc_day)',
    'reactive_advice_schema_pkey': 'PRIMARY KEY (version)',
    'reactive_advice_schema_version_check': 'CHECK ((version = 1))',
}


def _canonical_check(definition):
    # Narrow equivalent literal casts introduced by pg_dump/restore. Preserve boolean grouping.
    definition = re.sub(r'\(ARRAY\[(.*?)\]\)::text\[\]', r'ARRAY[\1]', definition)
    definition = re.sub(r"\('([^']*)'::character varying\)::text", r"'\1'", definition)
    return re.sub(r"'([^']*)'::character varying", r"'\1'", definition)


def _json(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    if len(raw.encode()) > 32768:
        raise ValueError('Bounded advice evidence required')
    return raw


def _digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def _verify_schema(conn):
    inspector = inspect(conn)
    if not {'reactive_advice_schema', runs.name, usage.name} <= set(inspector.get_table_names()):
        raise RuntimeError('Run the explicit optional Reactive advice migration first')
    saved = conn.execute(text('SELECT version,checksum FROM reactive_advice_schema')).all()
    if saved != [(1, hashlib.sha256(_MIGRATION.read_bytes()).hexdigest())]:
        raise RuntimeError('Reactive advice migration checksum mismatch')
    for table in (runs, usage):
        columns = inspector.get_columns(table.name)
        if ({item['name'] for item in columns} != set(table.c.keys())
                or any(item['nullable'] != table.c[item['name']].nullable
                       or str(item['type']) != str(table.c[item['name']].type) for item in columns)):
            raise RuntimeError('Reactive advice schema columns differ')
    constraints = conn.execute(text('''SELECT t.relname,x.conname,pg_get_constraintdef(x.oid),
            x.convalidated,x.condeferrable
        FROM pg_constraint x JOIN pg_class t ON t.oid=x.conrelid
        JOIN pg_namespace n ON n.oid=t.relnamespace
        WHERE n.nspname=current_schema() AND t.relname IN
          ('reactive_advice_schema','reactive_advice_runs','reactive_advice_usage')''')).all()
    expected = {(('reactive_advice_usage' if name.startswith('reactive_advice_usage_')
                  else 'reactive_advice_schema' if name.startswith('reactive_advice_schema_')
                  else 'reactive_advice_runs'), name): definition for name, definition in _CONSTRAINTS.items()}
    if ({(table, name): _canonical_check(definition) for table, name, definition, _, _ in constraints} != expected
            or any(not validated or deferred for _, _, _, validated, deferred in constraints)):
        raise RuntimeError('Reactive advice schema constraints differ')
    expected_triggers = {
        ('reactive_advice_runs', 'reactive_advice_runs_immutable'): (27, 'reactive_advice_runs_guard'),
        ('reactive_advice_runs', 'reactive_advice_runs_no_truncate'): (34, 'reactive_advice_runs_guard'),
        ('reactive_advice_usage', 'reactive_advice_usage_monotonic'): (27, 'reactive_advice_usage_guard'),
        ('reactive_advice_usage', 'reactive_advice_usage_no_truncate'): (34, 'reactive_advice_usage_guard'),
        ('reactive_advice_schema', 'reactive_advice_schema_immutable'): (27, 'reactive_advice_schema_guard'),
        ('reactive_advice_schema', 'reactive_advice_schema_no_truncate'): (34, 'reactive_advice_schema_guard'),
    }
    triggers = conn.execute(text('''SELECT c.relname,t.tgname,t.tgtype,p.proname
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_proc p ON p.oid=t.tgfoid
        WHERE n.nspname=current_schema() AND NOT t.tgisinternal AND p.pronamespace=n.oid
          AND t.tgqual IS NULL AND t.tgnargs=0 AND octet_length(t.tgargs)=0
          AND t.tgenabled IN ('O','A') AND c.relname IN
          ('reactive_advice_schema','reactive_advice_runs','reactive_advice_usage')''')).all()
    bodies = dict(re.findall(r'CREATE FUNCTION (reactive_advice_\w+)\(\) RETURNS trigger LANGUAGE plpgsql AS \$\$(.*?)\$\$;',
        _MIGRATION.read_text(), flags=re.DOTALL))
    functions = conn.execute(text('''SELECT p.proname,p.prosrc,p.prosecdef,p.proconfig,l.lanname
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        JOIN pg_language l ON l.oid=p.prolang WHERE n.nspname=current_schema()
        AND p.proname IN ('reactive_advice_runs_guard','reactive_advice_usage_guard','reactive_advice_schema_guard')''')).all()
    if ({(table, name): (kind, function) for table, name, kind, function in triggers} != expected_triggers
            or len(functions) != 3 or len(bodies) != 3
            or any(name not in bodies or body != bodies[name] or security or settings is not None or language != 'plpgsql'
                   for name, body, security, settings, language in functions)):
        raise RuntimeError('Reactive advice history guards differ')


def migrate_advice(engine):
    """Explicit additive migration; no startup DDL and no existing table adoption."""
    if engine.dialect.name != 'postgresql':
        raise ValueError('Reactive advice requires PostgreSQL')
    with engine.begin() as conn:
        conn.exec_driver_sql('SELECT pg_advisory_xact_lock(482916279)')
        inspector = inspect(conn)
        if inspector.has_table('reactive_advice_schema'):
            _verify_schema(conn)
            return
        if any(inspector.has_table(name) for name in (runs.name, usage.name)):
            raise RuntimeError('Partial unmanaged Reactive advice schema; review before migration')
        sql = _MIGRATION.read_text(encoding='utf-8')
        conn.exec_driver_sql(sql)
        conn.execute(text('INSERT INTO reactive_advice_schema(version,checksum) VALUES(1,:checksum)'),
            {'checksum': hashlib.sha256(sql.encode()).hexdigest()})
        _verify_schema(conn)


@dataclass(frozen=True)
class AdviceGrant:
    actor: str
    organization_id: str
    sku_bindings: dict
    expires_at: int
    max_daily_calls: int

    def __post_init__(self):
        _actor(self.actor)
        _actor(self.organization_id)
        if (type(self.expires_at) is not int or self.expires_at < 1
                or type(self.max_daily_calls) is not int or not 1 <= self.max_daily_calls <= 100
                or not isinstance(self.sku_bindings, Mapping) or not 1 <= len(self.sku_bindings) <= 20):
            raise ValueError('Bounded, expiring merchant inference grant required')
        normalized = {}
        for key, sku in self.sku_bindings.items():
            key = _hex(key, 32)
            if (not isinstance(sku, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', sku)
                    or key in normalized):
                raise ValueError('Unique supported SKU bindings required')
            normalized[key] = sku
        object.__setattr__(self, 'sku_bindings', MappingProxyType(normalized))

    @property
    def payload(self):
        return dict(actor=self.actor, organization_id=self.organization_id,
            sku_bindings=dict(self.sku_bindings), expires_at=self.expires_at, max_daily_calls=self.max_daily_calls)

    @property
    def digest(self):
        return _digest(_json(self.payload))


@dataclass(frozen=True)
class _InferenceConfig:
    AI_PROVIDER: str = ''
    AI_MODEL: str = ''
    AI_RESPONSE_FORMAT: str = 'auto'
    OPENAI_API_KEY: str = field(default='', repr=False)
    FEATHERLESS_API_KEY: str = field(default='', repr=False)
    FEATHERLESS_BASE_URL: str = ''
    AI_MAX_RETRIES: int = 0
    AI_TIMEOUT_SECONDS: float = 20


class ReactiveAdvice:
    def __init__(self, directory, policy, grant, *, config, provider=None, clock=time.time,
                 operations=None, operating_grant_id=None, foreground_fence=None):
        if not isinstance(policy, LoopPolicy) or not isinstance(grant, AdviceGrant):
            raise ValueError('Reviewed loop policy and explicit inference grant required')
        if directory.engine.dialect.name != 'postgresql':
            raise ValueError('Reactive advice requires PostgreSQL')
        # SDK retries can bill again independently of this journal's at-most-once dispatch.
        retries = getattr(config, 'AI_MAX_RETRIES', None)
        if type(retries) is not int or retries != 0:
            raise ValueError('Disable automatic AI retry for the Reactive worker')
        timeout = getattr(config, 'AI_TIMEOUT_SECONDS', 20)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 20:
            raise ValueError('Bounded model timeout required')
        self.directory, self.engine = directory, directory.engine
        frozen_config = _InferenceConfig(**{name: getattr(config, name, definition.default)
            for name, definition in _InferenceConfig.__dataclass_fields__.items()})
        self.policy, self.grant, self.config, self.provider, self.clock = policy, grant, frozen_config, provider, clock
        if (operations is None) != (operating_grant_id is None):
            raise ValueError('Paired operating store and retained grant required')
        if operations is not None:
            from commerce.reactive_operations import ReactiveOperations, _id
            if not isinstance(operations, ReactiveOperations) or operations.engine is not self.engine:
                raise ValueError('Operating store must share the advice transaction engine')
            _id(operating_grant_id)
        self.operations, self.operating_grant_id = operations, operating_grant_id
        if foreground_fence is not None and operations is None:
            raise ValueError('A foreground fence requires retained operating authority')
        self.foreground_fence = foreground_fence
        with self.engine.connect() as conn:
            _verify_schema(conn)

    @classmethod
    def from_operating_grant(cls, operations, identifier, *, actor, organization_id,
                             config, provider=None, clock=time.time):
        """Trusted authenticated history/worker factory using retained policy.

        Matching email or a supplied actor string is not authentication. Callers
        derive both identities from their existing verified session/operator.
        Expired/revoked grants remain readable, but cannot authorize dispatch.
        """
        from commerce.reactive_operations import _id
        with operations.engine.begin() as conn:
            operations._member(conn, actor, organization_id)
            row = conn.execute(text('SELECT * FROM reactive_operating_grants WHERE id=:id'),
                               {'id': _id(identifier)}).mappings().first()
            if (row is None or row['actor_id'] != actor or row['organization_id'] != organization_id
                    or _digest(row['grant_json']) != row['grant_digest']):
                raise PermissionError('Retained inference grant unavailable')
            deployment = operations.get_deployment(row['deployment_id'], conn=conn)
            if deployment['organization_id'] != organization_id:
                raise PermissionError('Retained deployment unavailable')
            policy = json.loads(deployment['policy_json'])
            payload = json.loads(row['grant_json'])
            loop = LoopPolicy(**{name: Deployment(**value) for name, value in policy['loop'].items()})
            grant = AdviceGrant(actor, organization_id, policy['sku_bindings'],
                                payload['expires_at'], payload['max_daily_calls'])
        return cls(operations.directory, loop, grant, config=config, provider=provider, clock=clock,
                   operations=operations, operating_grant_id=identifier)

    def _operating_authority(self, conn, *, phase):
        row, deployment, payload = self.operations.assert_authority(
            conn, self.operating_grant_id, phase=phase)
        expected_policy = {'loop': asdict(self.policy), 'sku_bindings': dict(self.grant.sku_bindings)}
        if (row['actor_id'] != self.grant.actor or row['organization_id'] != self.grant.organization_id
                or payload['expires_at'] != self.grant.expires_at
                or payload['max_daily_calls'] != self.grant.max_daily_calls
                or set(payload['sku_versions']) != set(self.grant.sku_bindings.values())
                or json.loads(deployment['policy_json']) != expected_policy
                or payload['provider'] != self.config.AI_PROVIDER
                or payload['model'] != self.config.AI_MODEL):
            raise PermissionError('Worker differs from retained inference scope')
        # The version locks live in assert_authority. Availability can change
        # without a content-version change (stock reservations), so check again
        # under the same transaction immediately before claim/publication.
        for sku in sorted(payload['sku_versions']):
            product = conn.execute(select(tenant_products).where(
                tenant_products.c.organization_id == self.grant.organization_id,
                tenant_products.c.sku == sku).with_for_update()).mappings().one()
            item = MerchantCatalog._product(product)
            if not item.available or item.currency != 'USD' or item.stock <= 0:
                raise PermissionError('Current available USD catalog scope required')

    def _authority(self, conn, *, fresh, phase='claim'):
        # Locks last only for the claim or result commit, never during RPC/model I/O.
        store = conn.execute(select(storefronts).where(
            storefronts.c.organization_id == self.grant.organization_id).with_for_update()).mappings().first()
        member = conn.execute(select(platform_memberships.c.role).where(
            platform_memberships.c.organization_id == self.grant.organization_id,
            platform_memberships.c.actor_id == self.grant.actor).with_for_update()).scalar_one_or_none()
        if (store is None or store['status'] != 'approved' or member not in {'owner', 'operator'}
                or (fresh and int(self.clock()) >= self.grant.expires_at)):
            raise PermissionError('Current approved merchant inference authority required')
        if self.operations is not None and fresh:
            self._operating_authority(conn, phase=phase)
            from commerce.reactive_foreground_store import assert_worker_fence
            assert_worker_fence(conn, self.grant.organization_id, self.foreground_fence, clock=self.clock)
        elif fresh and inspect(conn).has_table('reactive_operating_grants'):
            # Cutover also fences old processes holding an in-memory grant.
            # The storefront lock serializes this check with grant issuance;
            # expiration/revocation must never reactivate the legacy pathway.
            if conn.execute(text('''SELECT 1 FROM reactive_operating_grants
                    WHERE organization_id=:org LIMIT 1'''),
                    {'org': self.grant.organization_id}).first() is not None:
                raise PermissionError('A retained operating grant is required after cutover')
        return store['slug']

    def _verify(self, rpcs, refs):
        return verify_loop(self.policy, rpcs, refs)

    def _binding(self, verified):
        evidence = asdict(verified)
        # Increasing confirmations do not change event identity or authorize another call.
        evidence['callback'].pop('confirmations')
        binding = _digest(_json(dict(evidence=evidence, grant=self.grant.digest,
            model_transport='injected' if self.provider is not None else 'provider-api')))
        origin_key = _digest(_json([self.policy.origin.chain_id, self.policy.origin.contract,
            verified.origin.tx_hash, verified.origin.log_index]))
        return origin_key, binding, _json(asdict(verified))

    def _claim(self, verified, discovery_lease=None):
        key, binding, evidence = self._binding(verified)
        now = int(self.clock())
        try:
            with self.engine.begin() as conn:
                self._authority(conn, fresh=True)
                old = conn.execute(select(runs).where(runs.c.origin_key == key)).mappings().first()
                if old is not None:
                    existing = self._existing(old, binding)
                    self._bind_discovery(conn, discovery_lease, existing['id'])
                    return existing, False
                conn.execute(pg_insert(usage).values(organization_id=self.grant.organization_id,
                    utc_day=now // 86400, attempts=0).on_conflict_do_nothing())
                count = conn.execute(update(usage).where(
                    usage.c.organization_id == self.grant.organization_id, usage.c.utc_day == now // 86400,
                    usage.c.attempts < self.grant.max_daily_calls).values(attempts=usage.c.attempts + 1))
                if count.rowcount != 1:
                    # A duplicate may have committed while this transaction waited on the daily counter.
                    old = conn.execute(select(runs).where(runs.c.origin_key == key)).mappings().first()
                    if old is not None:
                        return self._existing(old, binding), False
                    raise PermissionError('Merchant daily inference quota exhausted')
                row = dict(id=uuid4().hex, origin_key=key, binding_sha256=binding,
                    organization_id=self.grant.organization_id, actor_id=self.grant.actor,
                    evidence_json=evidence, evidence_sha256=_digest(evidence), grant_json=_json(self.grant.payload),
                    model_transport='injected' if self.provider is not None else 'provider-api',
                    state='CLAIMED', result_json=None, result_sha256=None,
                    created_at=now, updated_at=now)
                conn.execute(runs.insert().values(**row))
                self._bind_discovery(conn, discovery_lease, row['id'])
                return row, True
        except IntegrityError:
            # The losing insert and quota update rolled back together.
            with self.engine.begin() as conn:
                self._authority(conn, fresh=True)
                old = conn.execute(select(runs).where(runs.c.origin_key == key)).mappings().first()
                if old is None:
                    raise ValueError('Reactive claim could not be persisted') from None
                existing = self._existing(old, binding)
                self._bind_discovery(conn, discovery_lease, existing['id'])
                return existing, False

    def _bind_discovery(self, conn, lease, identifier):
        if self.operations is not None:
            self.operations.bind_dispatch(conn, self.operating_grant_id,
                lease['id'], lease['lease_token'], identifier)

    def _existing(self, row, binding):
        if (row['binding_sha256'] != binding or row['organization_id'] != self.grant.organization_id
                or row['actor_id'] != self.grant.actor):
            raise ValueError('Reactive origin claim conflict; operator review required')
        return dict(row)

    def _infer(self, verified, slug):
        catalog = PublishedCatalog(self.directory, slug)
        observations = []
        service = AIShoppingService(self.config, catalog, provider=self.provider,
                                    completion_observer=observations.append)
        advice = advise_callback(verified.callback, sku_bindings=dict(self.grant.sku_bindings),
            catalog=catalog, shopping_service=service, actor_id=self.grant.actor)
        return replace(advice, model_observation=asdict(observations[-1]) if observations else None)

    def _catalog_binding(self, conn, verified):
        """Lock mapped catalog facts through the final publication transaction."""
        sku = self.grant.sku_bindings.get(verified.callback.sku_hash)
        row = conn.execute(select(tenant_products).where(
            tenant_products.c.organization_id == self.grant.organization_id,
            tenant_products.c.sku == sku).with_for_update()).mappings().first()
        if row is None:
            raise ValueError('Mapped catalog product unavailable')
        item = MerchantCatalog._product(row)
        if not item.available or item.stock <= 0 or item.currency != 'USD':
            raise ValueError('Mapped catalog product unavailable')
        return (item.sku, item.version, str(item.price), item.currency)

    def _view(self, row, *, replayed, fresh):
        if _digest(row['evidence_json']) != row['evidence_sha256']:
            raise ValueError('Stored event evidence integrity check failed')
        evidence = json.loads(row['evidence_json'])
        stored_grant = AdviceGrant(**json.loads(row['grant_json']))
        stable_evidence = json.loads(row['evidence_json'])
        stable_evidence['callback'].pop('confirmations')
        binding = _digest(_json(dict(evidence=stable_evidence, grant=stored_grant.digest,
            model_transport=row['model_transport'])))
        key = _digest(_json([self.policy.origin.chain_id, self.policy.origin.contract,
            evidence['origin']['tx_hash'], evidence['origin']['log_index']]))
        if (binding != row['binding_sha256'] or evidence['policy_digest'] != self.policy.digest
                or row['origin_key'] != key or stored_grant.actor != row['actor_id']
                or stored_grant.organization_id != row['organization_id']):
            raise ValueError('Stored event binding integrity check failed')
        result = row['result_json']
        if ((row['state'] == 'COMPLETED') != (result is not None)
                or (result is not None and _digest(result) != row['result_sha256'])):
            raise ValueError('Stored recommendation integrity check failed')
        parsed = json.loads(result) if result is not None else None
        if parsed is not None:
            from ai.schemas import AIRecommendation
            recommendation = parsed['recommendation']
            AIRecommendation.model_validate(recommendation)
            if (parsed['event_id'] != evidence['callback']['event_id']
                    or parsed['sku'] != stored_grant.sku_bindings.get(evidence['callback']['sku_hash'])
                    or parsed['signal_reference_cents'] != evidence['callback']['reference_cents']
                    or parsed['signal_observed_cents'] != evidence['callback']['observed_cents']
                    or parsed['fallback'] is not False or recommendation['fallback'] is not False
                    or not parsed['provider'] or parsed['provider'] != recommendation['provider']
                    or 'cart_proposal' in recommendation):
                raise ValueError('Stored recommendation event mismatch')
        return dict(id=row['id'], state=row['state'], result=parsed,
            evidence=evidence, replayed=replayed, fresh_chain_check=fresh,
            model_transport=row['model_transport'],
            evidence_kind=('synthetic-model' if parsed and row['model_transport'] == 'injected'
                           else 'provider-response' if parsed else 'no-model-result'),
            funds_moved=False, payment_authorized=False)

    def get(self, identifier):
        if not isinstance(identifier, str) or not re.fullmatch(r'[a-f0-9]{32}', identifier):
            raise PermissionError('Advice unavailable')
        with self.engine.begin() as conn:
            self._authority(conn, fresh=False)
            row = conn.execute(select(runs).where(runs.c.id == identifier,
                runs.c.actor_id == self.grant.actor,
                runs.c.organization_id == self.grant.organization_id)).mappings().first()
            if row is None:
                raise PermissionError('Advice unavailable')
            return self._view(row, replayed=True, fresh=False)

    def run(self, rpcs, refs, *, inference_authorized=False, discovery_lease=None):
        """One explicit bounded call. Pending/crashed/failed jobs are never retried.

        The grant and true flag must come from a trusted authenticated control
        path. No automatic purchase, catalog write, fulfillment or wallet action.
        """
        if inference_authorized is not True:
            raise PermissionError('Explicit inference authorization required')
        if self.operations is not None:
            from commerce.reactive_operations import _id
            if not isinstance(discovery_lease, dict) or set(discovery_lease) != {'id', 'lease_token'}:
                raise PermissionError('Current discovery lease required')
            for value in discovery_lease.values():
                _id(value)
        elif discovery_lease is not None:
            raise ValueError('A discovery lease requires the operating store')
        with self.engine.begin() as conn:
            slug = self._authority(conn, fresh=True)
        verified = self._verify(rpcs, refs)
        row, created = (self._claim(verified, discovery_lease) if self.operations is not None
                        else self._claim(verified))
        if not created:
            return self._view(row, replayed=True, fresh=True)
        result_json = None
        state = 'UNAVAILABLE'
        post_verified = False
        try:
            # Recheck after the durable claim and immediately before model dispatch.
            with self.engine.begin() as conn:
                slug = self._authority(conn, fresh=True)
                catalog_binding = self._catalog_binding(conn, verified)
            advice = self._infer(verified, slug)
            if not advice.fallback:
                try:
                    refreshed = self._verify(rpcs, refs)
                    if self._binding(refreshed)[:2] != self._binding(verified)[:2]:
                        raise ValueError('Chain evidence changed during inference')
                except Exception:
                    # The provider may already have billed. Preserve the claim
                    # and quota; never publish or automatically run it again.
                    state = 'REVIEW'
                else:
                    result_json = _json(asdict(advice))
                    state, post_verified = 'COMPLETED', True
        except PermissionError:
            state = 'REVIEW'
        except Exception:
            # Upstream errors can contain credentials/customer data. Persist only a finite state.
            state = 'UNAVAILABLE'
        try:
            with self.engine.begin() as conn:
                self._authority(conn, fresh=True, phase='publish')
                if state == 'COMPLETED':
                    try:
                        current_catalog = self._catalog_binding(conn, verified)
                    except ValueError:
                        current_catalog = None
                    if current_catalog != catalog_binding:
                        # A change during post-model RPC checks must not publish
                        # stale merchant facts. The already-debited claim is kept.
                        state, result_json, post_verified = 'REVIEW', None, False
                changed = conn.execute(update(runs).where(runs.c.id == row['id'], runs.c.state == 'CLAIMED')
                    .values(state=state, result_json=result_json,
                        result_sha256=_digest(result_json) if result_json is not None else None,
                        updated_at=max(int(self.clock()), row['created_at'])))
                if changed.rowcount != 1:
                    raise RuntimeError('Advice claim changed; review required')
                saved = conn.execute(select(runs).where(runs.c.id == row['id'])).mappings().one()
                return self._view(saved, replayed=False, fresh=post_verified)
        except PermissionError:
            with self.engine.begin() as conn:
                conn.execute(update(runs).where(runs.c.id == row['id'], runs.c.state == 'CLAIMED')
                    .values(state='REVIEW', updated_at=max(int(self.clock()), row['created_at'])))
            raise
