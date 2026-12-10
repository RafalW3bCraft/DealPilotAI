"""Opt-in verified-member Reactive history. No inference, wallet or write routes."""
from datetime import datetime, timezone
import atexit
import hashlib
import json
import re
from types import SimpleNamespace

from flask import Blueprint, g, jsonify, render_template, request, url_for
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from commerce.reactive_advice import ReactiveAdvice
from commerce.merchant_directory import MerchantDirectory
from commerce.reactive_operations import ReactiveOperations, _id
from web.platform_auth import verified_account
from web.security_headers import platform_headers

_EXPLORERS = {84532: 'https://sepolia.basescan.org/tx/',
              5318007: 'https://lasna.reactscan.net/tx/',
              1301: 'https://sepolia.uniscan.xyz/tx/'}


def _database_scope(directory):
    """Compare actual database/schema and explicit host, without credentials."""
    engine = directory.engine
    host = engine.url.query.get('host', engine.url.host)
    if engine.dialect.name != 'postgresql' or not isinstance(host, str) or not host or ',' in host:
        raise ValueError('Reactive workspace requires an explicit single PostgreSQL host')
    with engine.connect() as conn:
        scope = tuple(conn.execute(text('SELECT current_database(), current_schema(), '
            "inet_server_addr()::text, current_setting('port')")).one())
    if not scope[0] or not scope[1]:
        raise ValueError('Reactive workspace database namespace unavailable')
    return host, scope


def configure_reactive_workspace(app, config):
    """Opt-in main-app history only; no migrations, grants, RPC or worker start.

    Keep the ordinary web role separate from the directly authenticated restricted
    history role. Both must address the same actual database/schema/server. The
    isolated loopback launcher retains its separate explicit registration path.
    """
    if not getattr(config, 'ENABLE_REACTIVE_WORKSPACE', False):
        return
    if 'reactive_workspace' in app.blueprints or 'reactive_history_directory' in app.extensions:
        raise ValueError('Reactive workspace is already registered')
    if (getattr(config, 'ENABLE_REACTIVE_WORKSPACE', None) is not True
            or any(getattr(config, key, None) is not True for key in
                ('ENABLE_PLATFORM', 'ENABLE_SHOPPER_ACCOUNTS', 'PLATFORM_SCHEMA_MANAGED'))
            or getattr(config, 'DEMO_MODE', True) is not False
            or 'shopper_sessions' not in app.extensions
            or 'merchant_directory' not in app.extensions):
        raise ValueError('Reactive workspace requires managed verified platform accounts')
    url = getattr(config, 'REACTIVE_HISTORY_DATABASE_URL', '')
    if not isinstance(url, str) or not url.startswith(('postgresql://', 'postgresql+')):
        raise ValueError('Reactive workspace requires an explicit PostgreSQL history connection')
    history = None
    try:
        history = MerchantDirectory(url, create_schema=False)
        if _database_scope(app.extensions['merchant_directory']) != _database_scope(history):
            raise ValueError('Reactive workspace history must use the same database and schema')
        operations = ReactiveOperations(history, require_restricted_role=True)
        from commerce.reactive_foreground_store import ForegroundStore
        ForegroundStore(operations)
        app.extensions['reactive_history_directory'] = history
        register_reactive_workspace(app, operations, config)
    except Exception as error:
        app.extensions.pop('reactive_history_directory', None)
        if history is not None:
            history.close()
        if isinstance(error, SQLAlchemyError):
            raise RuntimeError('Reactive workspace storage unavailable') from None
        raise
    atexit.register(history.close)


def _label(value, maximum=500):
    return value[:maximum] if isinstance(value, str) else ''


def _timestamp(value):
    if type(value) is not int or not 0 <= value <= 253402300799:
        raise ValueError('Invalid recorded timestamp')
    return datetime.fromtimestamp(value, timezone.utc).isoformat()


def _projection(view, row, policy, *, invalidated):
    """Return a bounded allowlist, never raw grants, config, prompts or SDK JSON."""
    state = 'INVALIDATED' if invalidated else 'PROCESSING' if view['state'] == 'CLAIMED' else view['state']
    recommendation = None
    if state == 'COMPLETED' and view['result']:
        advice = view['result']
        selected = advice['recommendation']
        recommendation = {'summary': _label(selected['intent_summary']),
            'tradeoffs': _label(selected['tradeoffs'], 1000),
            'items': [{'sku': _label(item['sku'], 64), 'price': _label(item['price'], 40),
                       'currency': _label(item['currency'], 3), 'reason': _label(item['reason'], 1000)}
                      for item in selected['items'][:4]],
            'catalog_price': _label(advice['catalog_price'], 40), 'currency': _label(advice['currency'], 3)}
    observed = (view.get('result') or {}).get('model_observation') or {}
    provenance = {}
    for key in ('provider', 'requested_model', 'reported_model', 'response_id', 'output_sha256'):
        value = observed.get(key)
        if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:/@+\-]{1,200}', value):
            provenance[key] = value
    usage = observed.get('usage')
    if isinstance(usage, dict):
        provenance['usage'] = {key: value for key, value in usage.items()
            if key in {'prompt_tokens','completion_tokens','total_tokens'}
            and type(value) is int and 0 <= value <= 1_000_000_000}
    transactions = []
    for name, leg in (('origin', 'origin'), ('reactive', 'reactive'), ('destination', 'callback')):
        deployment = policy[name]
        tx = view['evidence'][leg]['tx_hash']
        if not isinstance(tx, str) or not re.fullmatch('0x[a-fA-F0-9]{64}', tx):
            raise ValueError('Invalid retained transaction')
        transactions.append({'role': name, 'chain_id': deployment['chain_id'],
            'tx_hash': tx.lower(), 'url': _EXPLORERS[deployment['chain_id']] + tx.lower()})
    return {'id': view['id'], 'state': state, 'recorded_state': view['state'],
        'created_at': _timestamp(row['created_at']), 'fresh_chain_check': False,
        'evidence_kind': view['evidence_kind'], 'recommendation': recommendation,
        'provenance': provenance, 'transactions': transactions,
        'inference_attempt_recorded': True,
        'funds_moved': False, 'payment_authorized': False}


def register_reactive_workspace(app, operations, config):
    """Register explicitly after the real session runtime and merchant directory.

    Actor strings are never credentials. `verified_account` resolves the existing
    opaque server session; current organization membership is checked on each read.
    """
    if (not isinstance(operations, ReactiveOperations)
            or app.extensions.get('merchant_directory') is None
            or not any(value is operations.directory for value in
                (app.extensions.get('merchant_directory'), app.extensions.get('reactive_history_directory')))
            or 'shopper_sessions' not in app.extensions):
        raise ValueError('Reactive workspace requires its verified platform directory')
    directory = operations.directory
    readonly_config = SimpleNamespace(AI_MAX_RETRIES=0, AI_TIMEOUT_SECONDS=20)
    bp = Blueprint('reactive_workspace', __name__)

    @bp.after_request
    def private(response):
        response.headers['Cache-Control'] = 'no-store'
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):
        return jsonify(error='Reactive history unavailable for this account'), 403

    @bp.errorhandler(ValueError)
    def invalid(_):
        return jsonify(error='Reactive history could not be verified'), 400

    @bp.errorhandler(RuntimeError)
    @bp.errorhandler(SQLAlchemyError)
    def unavailable(_):
        return jsonify(error='Reactive history temporarily unavailable'), 503

    def rows_for(organization, identifier=None):
        if identifier is not None:
            _id(identifier)
        with operations._transaction() as conn:
            operations._member(conn, g.platform_actor, organization)
            statement = '''SELECT r.*,q.id AS queue_id,q.deployment_id,
                (SELECT id FROM reactive_operating_grants g
                 WHERE g.deployment_id=q.deployment_id AND g.organization_id=:org
                 AND g.actor_id=:actor ORDER BY g.epoch DESC LIMIT 1) AS retained_grant
                FROM reactive_advice_runs r JOIN reactive_operating_queue q ON q.advice_run_id=r.id
                WHERE r.organization_id=:org AND q.organization_id=:org AND r.actor_id=:actor'''
            params = {'org': organization, 'actor': g.platform_actor}
            if identifier is not None:
                statement += ' AND r.id=:id'
                params['id'] = identifier
            statement += ' ORDER BY r.created_at DESC,r.id DESC LIMIT 25'
            return [dict(row) for row in conn.execute(text(statement), params).mappings()]

    def result_for(organization, row):
        if not row['retained_grant']:
            raise ValueError('Retained grant unavailable')
        # Avoid nested transactions holding the same merchant row locks.
        reader = ReactiveAdvice.from_operating_grant(operations, row['retained_grant'],
            actor=g.platform_actor, organization_id=organization, config=readonly_config)
        view = reader.get(row['id'])
        with operations._transaction() as conn:
            operations._member(conn, g.platform_actor, organization)
            deployment = operations.get_deployment(row['deployment_id'], conn=conn)
            observations = observations_for(conn,row['queue_id'])
        # Invalidation is append-only and never rewrites a paid COMPLETED row.
        # This view offers no restoration or freshness claim from old observations.
        invalidated = any(item['kind'] == 'INVALIDATED' for item in observations)
        return _projection(view, row, json.loads(deployment['policy_json'])['loop'], invalidated=invalidated)

    def observations_for(conn, queue_id):
        observations = conn.execute(text('''SELECT kind,detail_json,detail_digest
            FROM reactive_operating_observations WHERE queue_id=:id
            ORDER BY created_at DESC,id DESC LIMIT 501'''), {'id': queue_id}).mappings().all()
        if len(observations)>500 or any(len(item['detail_json'].encode())>32768
                or hashlib.sha256(item['detail_json'].encode()).hexdigest()!=item['detail_digest']
                for item in observations):
            raise ValueError('Bounded observation integrity required')
        return observations

    def pending_state(conn, row, organization, foreground_verified):
        observations=observations_for(conn,row['id'])
        kinds={item['kind'] for item in observations}
        progress=None
        if foreground_verified:
            progress=conn.execute(text('''SELECT p.*,g.actor_id,g.organization_id AS grant_org,
                g.deployment_id AS grant_deployment FROM reactive_foreground_progress p
                JOIN reactive_operating_grants g ON g.id=p.grant_id WHERE p.queue_id=:queue
                ORDER BY p.revision DESC LIMIT 1'''),{'queue':row['id']}).mappings().first()
        status=None
        if progress is not None:
            deployment=operations.get_deployment(row['deployment_id'],conn=conn)
            if (progress['organization_id']!=organization or progress['grant_org']!=organization
                    or progress['deployment_id']!=row['deployment_id']
                    or progress['grant_deployment']!=row['deployment_id']
                    or progress['actor_id']!=g.platform_actor
                    or progress['policy_digest']!=deployment['policy_digest']
                    or len(progress['progress_json'].encode())>32768
                    or hashlib.sha256(progress['progress_json'].encode()).hexdigest()!=progress['progress_digest']):
                raise ValueError('Retained discovery progress scope or integrity mismatch')
            payload=json.loads(progress['progress_json'])
            policy=json.loads(deployment['policy_json'])['loop']
            expected_digest=hashlib.sha256(json.dumps(policy,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            if (not isinstance(payload,dict) or type(payload.get('version')) is not int or payload['version']!=1
                    or payload.get('event_digest')!=row['event_digest']
                    or payload.get('policy_digest')!=expected_digest
                    or payload.get('status') not in {'pending','ready','review','unavailable'}):
                raise ValueError('Retained discovery progress binding mismatch')
            status=payload['status']
        if 'INVALIDATED' in kinds:
            return 'INVALIDATED'
        # Safety review is retained until an explicit resolution exists. Pending
        # search progress cannot clear it, regardless of observation ordering.
        if 'REVIEW' in kinds:
            return 'REVIEW'
        # Latest immutable revision may supersede transient outage notes; UUID
        # or whole-second observation ordering is not proof of current progress.
        if status is not None:
            return {'review':'REVIEW','unavailable':'UNAVAILABLE'}.get(status,'PENDING')
        if 'UNAVAILABLE' in kinds:
            return 'UNAVAILABLE'
        # LEASED alone does not prove a worker is still connected or running.
        return 'PENDING'

    def snapshot(organization):
        rows = rows_for(organization)
        events = [result_for(organization, row) for row in rows]
        with operations._transaction() as conn:
            operations._member(conn, g.platform_actor, organization)
            pending = conn.execute(text('''SELECT q.* FROM reactive_operating_queue q
                WHERE q.organization_id=:org AND q.state IN ('DISCOVERED','LEASED')
                AND EXISTS(SELECT 1 FROM reactive_operating_grants g WHERE g.deployment_id=q.deployment_id
                  AND g.organization_id=:org AND g.actor_id=:actor)
                ORDER BY q.created_at DESC,q.id DESC LIMIT 25'''),
                {'org': organization, 'actor': g.platform_actor}).mappings().all()
            retained = conn.execute(text('''SELECT g.id,g.deployment_id FROM reactive_operating_grants g
                WHERE g.organization_id=:org AND g.actor_id=:actor
                AND g.epoch=(SELECT MAX(h.epoch) FROM reactive_operating_grants h
                    WHERE h.deployment_id=g.deployment_id AND h.actor_id=g.actor_id)
                ORDER BY g.epoch DESC LIMIT 10'''),
                {'org': organization, 'actor': g.platform_actor}).mappings().all()
            tables=set(inspect(conn).get_table_names())
            foreground_tables={'reactive_foreground_schema','reactive_foreground_progress','reactive_foreground_fences'}
            foreground_verified=bool(tables & foreground_tables)
            if foreground_verified:
                from commerce.reactive_foreground_store import _verify_foreground
                _verify_foreground(conn)
            pending_states={row['id']:pending_state(conn,row,organization,foreground_verified) for row in pending}
        deployments = []
        for retained_grant in retained:
            reader = ReactiveAdvice.from_operating_grant(operations, retained_grant['id'],
                actor=g.platform_actor, organization_id=organization, config=readonly_config)
            deployments.append({'id': retained_grant['deployment_id'], 'fresh_deployment_check': False,
                'chains': [{'role': name, 'chain_id': getattr(reader.policy, name).chain_id,
                            'contract': getattr(reader.policy, name).contract}
                           for name in ('origin','reactive','destination')]})
        for item in pending:
            if hashlib.sha256(item['event_json'].encode()).hexdigest() != item['event_digest']:
                raise ValueError('Discovery metadata integrity mismatch')
            hint = json.loads(item['event_json'])
            tx = hint.get('tx_hash')
            chain = hint.get('chain_id')
            if (not isinstance(tx, str) or not re.fullmatch('0x[a-fA-F0-9]{64}', tx)
                    or type(chain) is not int or chain not in _EXPLORERS):
                raise ValueError('Bounded discovery reference required')
            events.append({'id': item['id'], 'state': pending_states[item['id']],
                'recorded_state': item['state'], 'created_at': _timestamp(item['created_at']),
                'fresh_chain_check': False, 'evidence_kind': 'unverified-discovery-hint',
                'recommendation': None, 'provenance': {}, 'inference_attempt_recorded': False,
                'transactions': [{'role':'origin','chain_id':chain,'tx_hash':tx.lower(),
                                  'url':_EXPLORERS[chain]+tx.lower()}],
                'funds_moved':False,'payment_authorized':False})
        events.sort(key=lambda item:(item['created_at'],item['id']), reverse=True)
        return {'organization_id': organization, 'events': events[:25], 'deployments': deployments,
                'fresh_chain_check': False, 'inference_available': False,
                'sample_profile': getattr(config, 'REACTIVE_SAMPLE_PROFILE', False) is True}

    def read_limit():
        if not app.extensions['shared_request_limits'].allow(
                'reactive-history-read',g.platform_actor,limit=30,window=60):
            response=jsonify(error='Too many history requests. Try again later.')
            response.status_code=429
            response.headers['Retry-After']='60'
            return response

    @bp.get('/workspace/reactive')
    @verified_account
    def index():
        denied=read_limit()
        if denied is not None:
            return denied
        organizations = [item for item in directory.memberships(g.platform_actor)
                         if item['role'] in {'owner', 'operator'} and item['status'] == 'approved']
        selected = request.args.get('organization')
        if selected is None and organizations:
            selected = organizations[0]['organization_id']
        if selected is not None and not any(item['organization_id'] == selected for item in organizations):
            raise PermissionError('Organization unavailable')
        data = snapshot(selected) if selected else {'events': [], 'deployments': [],
            'sample_profile': getattr(config, 'REACTIVE_SAMPLE_PROFILE', False) is True}
        wallet_url=None
        journal=app.extensions.get('reactive_wallet_journal')
        wallet_id=app.config.get('REACTIVE_WALLET_PLAN_ID')
        if journal is not None and wallet_id and directory.is_platform_owner(g.platform_actor):
            try:
                journal.get(g.platform_actor,wallet_id)
            except PermissionError:
                pass
            else:
                wallet_url=url_for('reactive_wallet.page',identifier=wallet_id)
        return render_template('reactive_workspace.html', organizations=organizations,
                               selected=selected, report=data,wallet_url=wallet_url)

    @bp.get('/api/workspace/reactive/<organization>')
    @verified_account
    def history(organization):
        denied=read_limit()
        if denied is not None:
            return denied
        return jsonify(snapshot(organization))

    @bp.get('/api/workspace/reactive/<organization>/runs/<identifier>')
    @verified_account
    def detail(organization, identifier):
        denied=read_limit()
        if denied is not None:
            return denied
        rows = rows_for(organization, identifier)
        if not rows:
            raise PermissionError('Run unavailable')
        return jsonify(result_for(organization, rows[0]))

    app.register_blueprint(bp)
    app.extensions['reactive_workspace'] = operations

    @app.context_processor
    def reactive_navigation():
        return {'reactive_workspace_available': True}
