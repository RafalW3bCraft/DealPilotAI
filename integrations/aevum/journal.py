"""Explicit PostgreSQL-only experimental router observation journal.

No public route, signing, broadcast, fulfillment, or paid status. A caller must
authenticate the actor and supply the server's canonical business reference;
this journal is not integrated with platform order ownership. Migrate only an
explicitly selected disposable or operator-approved PostgreSQL database.
"""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import time

from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from .bound_invoices import Invoice, _bytes
from .errors import ChainMismatch, DuplicatePayment, PaymentUnverified
from .invoice_protocol import RouterPolicy, _plan, payment_plan, verify_router_payment


_MIGRATION = Path(__file__).resolve().parents[2] / 'migrations' / '011_aevum_journal.sql'
_TABLES = {'aevum_journal_migration', 'aevum_journal_policy', 'aevum_journal_head',
           'aevum_journal_invoice', 'aevum_journal_reservation', 'aevum_journal_observation'}
_TRIGGERS = {
    **{f'aevum_journal_{table}_immutable': (f'aevum_journal_{table}', 58, 'aevum_journal_reject_mutation')
       for table in ('policy', 'invoice', 'reservation', 'observation', 'migration')},
    'aevum_journal_head_update': ('aevum_journal_head', 19, 'aevum_journal_head_guard'),
    'aevum_journal_head_immutable': ('aevum_journal_head', 42, 'aevum_journal_reject_mutation'),
}
_LOCK = 873459917
_CONSTRAINTS = {
    ('aevum_journal_migration', 'p', ('version',), None, ()),
    ('aevum_journal_policy', 'p', ('epoch',), None, ()),
    ('aevum_journal_head', 'p', ('singleton',), None, ()),
    ('aevum_journal_invoice', 'p', ('invoice_id',), None, ()),
    ('aevum_journal_invoice', 'u', ('business_reference',), None, ()),
    ('aevum_journal_reservation', 'p', ('invoice_id',), None, ()),
    ('aevum_journal_reservation', 'f', ('invoice_id',), 'aevum_journal_invoice', ('invoice_id',)),
    ('aevum_journal_reservation', 'f', ('policy_epoch',), 'aevum_journal_policy', ('epoch',)),
    ('aevum_journal_observation', 'p', ('invoice_id',), None, ()),
    ('aevum_journal_observation', 'u', ('chain_id', 'tx_hash'), None, ()),
    ('aevum_journal_observation', 'f', ('invoice_id',), 'aevum_journal_reservation', ('invoice_id',)),
}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _engine(engine):
    if engine.dialect.name != 'postgresql':
        raise ValueError('Aevum journal requires PostgreSQL')


def _verify_schema(conn):
    tables = set(inspect(conn).get_table_names())
    if {name for name in tables if name.startswith('aevum_journal_')} != _TABLES:
        raise PaymentUnverified('Aevum journal schema is missing, partial or unknown')
    checksum = hashlib.sha256(_MIGRATION.read_bytes()).hexdigest()
    rows = conn.execute(text('SELECT version,checksum FROM aevum_journal_migration')).all()
    if rows != [(1, checksum)]:
        raise PaymentUnverified('Aevum journal schema checksum is unknown')
    triggers = {row[0]: (row[1], row[2], row[3]) for row in conn.execute(text('''
        SELECT t.tgname, c.relname, t.tgtype, p.proname FROM pg_trigger t
        JOIN pg_class c ON c.oid=t.tgrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_proc p ON p.oid=t.tgfoid
        WHERE n.nspname=current_schema() AND NOT t.tgisinternal
          AND p.pronamespace=n.oid
          AND t.tgqual IS NULL AND t.tgnargs=0 AND octet_length(t.tgargs)=0
          AND t.tgenabled IN ('O','A') AND c.relname LIKE 'aevum_journal_%'
    '''))}
    if triggers != _TRIGGERS:
        raise PaymentUnverified('Aevum journal guards are missing or unknown')
    sql = _MIGRATION.read_text(encoding='utf-8')
    bodies = dict(re.findall(
        r'CREATE FUNCTION (aevum_journal_\w+)\(\) RETURNS trigger LANGUAGE plpgsql AS \$\$(.*?)\$\$;',
        sql, flags=re.DOTALL,
    ))
    functions = conn.execute(text('''
        SELECT p.proname, p.prosrc, p.prosecdef, p.proconfig, l.lanname
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        JOIN pg_language l ON l.oid=p.prolang
        WHERE n.nspname=current_schema() AND p.proname IN
          ('aevum_journal_reject_mutation', 'aevum_journal_head_guard')
    ''')).all()
    if (len(functions) != 2 or len(bodies) != 2
            or any(name not in bodies or body != bodies[name] or security or config is not None or language != 'plpgsql'
                   for name, body, security, config, language in functions)):
        raise PaymentUnverified('Aevum journal guard function is missing or altered')
    constraints = conn.execute(text('''
        SELECT c.relname, x.contype,
          ARRAY(SELECT a.attname FROM unnest(x.conkey) WITH ORDINALITY AS k(num,ord)
                JOIN pg_attribute a ON a.attrelid=x.conrelid AND a.attnum=k.num ORDER BY k.ord),
          target.relname,
          ARRAY(SELECT a.attname FROM unnest(x.confkey) WITH ORDINALITY AS k(num,ord)
                JOIN pg_attribute a ON a.attrelid=x.confrelid AND a.attnum=k.num ORDER BY k.ord),
          x.convalidated, x.condeferrable, target_ns.nspname
        FROM pg_constraint x JOIN pg_class c ON c.oid=x.conrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace
        LEFT JOIN pg_class target ON target.oid=x.confrelid
        LEFT JOIN pg_namespace target_ns ON target_ns.oid=target.relnamespace
        WHERE n.nspname=current_schema() AND c.relname LIKE 'aevum_journal_%'
          AND x.contype IN ('p','u','f')
    ''')).all()
    found = {(table, kind, tuple(columns), target, tuple(target_columns))
             for table, kind, columns, target, target_columns, _, _, _ in constraints}
    if (found != _CONSTRAINTS or len(constraints) != len(_CONSTRAINTS)
            or any(not validated or deferred or (kind == 'f' and namespace != conn.execute(text('SELECT current_schema()')).scalar_one())
                   for _, kind, _, _, _, validated, deferred, namespace in constraints)):
        raise PaymentUnverified('Aevum journal key constraints are missing or altered')


def migrate_journal(engine):
    """Explicit migration only; no engine initialization or startup writes."""
    _engine(engine)
    with engine.begin() as conn:
        conn.execute(text('SELECT pg_advisory_xact_lock(:lock)'), {'lock': _LOCK})
        existing = {name for name in inspect(conn).get_table_names() if name.startswith('aevum_journal_')}
        if existing:
            if existing != _TABLES:
                raise PaymentUnverified('Aevum journal schema is partial')
            _verify_schema(conn)
            return
        source = _MIGRATION.read_text(encoding='utf-8')
        conn.exec_driver_sql(source)
        conn.execute(text('INSERT INTO aevum_journal_migration(version,checksum) VALUES(1,:checksum)'),
                     {'checksum': hashlib.sha256(source.encode()).hexdigest()})


def _head(conn):
    row = conn.execute(text('SELECT epoch FROM aevum_journal_head WHERE singleton=1 FOR UPDATE')).one_or_none()
    if row is None:
        raise PaymentUnverified('Aevum policy head is missing')
    return row.epoch


def _epoch(value):
    if type(value) is not int or value < 0:
        raise ValueError('Expected policy epoch must be a nonnegative integer')


def _identifier(value, name):
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise PaymentUnverified(f'{name} must be nonblank and at most 256 characters')
    return value


def _policy(conn, epoch):
    row = conn.execute(text('SELECT * FROM aevum_journal_policy WHERE epoch=:epoch'), {'epoch': epoch}).mappings().one_or_none()
    if row is None:
        raise PaymentUnverified('Policy epoch is unavailable')
    try:
        policy = RouterPolicy(**json.loads(row['policy_json']))
        if _json(asdict(policy)) != row['policy_json'] or policy.min_confirmations != row['min_confirmations']:
            raise ValueError('Inconsistent policy')
    except (TypeError, ValueError) as exc:
        raise PaymentUnverified('Stored router policy is inconsistent') from exc
    return policy, row['enabled']


def _invoice(conn, invoice_id, actor_id):
    _identifier(invoice_id, 'invoice_id')
    _identifier(actor_id, 'actor_id')
    row = conn.execute(text('SELECT * FROM aevum_journal_invoice WHERE invoice_id=:invoice'),
                       {'invoice': invoice_id}).mappings().one_or_none()
    if row is None or row['actor'] != actor_id:
        raise PaymentUnverified('Invoice is unavailable to this actor')
    try:
        invoice = Invoice(**json.loads(row['invoice_json']))
        if invoice.id != invoice_id or invoice.actor != actor_id or _json(asdict(invoice)) != row['invoice_json']:
            raise ValueError('Inconsistent invoice')
    except (TypeError, ValueError) as exc:
        raise PaymentUnverified('Stored invoice is inconsistent') from exc
    return invoice


def _retained_observation(invoice, policy, row):
    """Revalidate stored observations using only their immutable RPC responses."""
    try:
        raw = row['evidence_json']
        if hashlib.sha256(raw.encode()).hexdigest() != row['evidence_sha256']:
            raise ValueError('Evidence digest mismatch')
        original = json.loads(raw)
        if _json(original) != raw or row['chain_id'] != 44005:
            raise ValueError('Evidence encoding or chain mismatch')
        tx_hash = _bytes(row['tx_hash'], 32)
        if tx_hash != row['tx_hash']:
            raise ValueError('Noncanonical transaction identity')
        saved = original['rpc_results']

        class StoredRPC:
            blocks = 0

            def call(self, method, params):
                direct = {'eth_chainId': 'chain', 'eth_getTransactionReceipt': 'receipt',
                          'eth_getTransactionByHash': 'transaction', 'eth_blockNumber': 'head'}
                if method in direct:
                    return saved[direct[method]]
                if method == 'eth_getCode':
                    return saved['router_code'][params[0]][1 if params[1] == 'latest' else 0]
                if method == 'eth_getBlockByNumber':
                    self.blocks += 1
                    return saved['block' if self.blocks == 1 else 'final_block']
                raise ValueError('Unexpected stored RPC request')

        replayed = verify_router_payment(invoice, tx_hash, policy, StoredRPC())
        if (_json(replayed) != raw or replayed['invoice_id'] != row['invoice_id']
                or replayed['transaction_hash'] != tx_hash or replayed['block_hash'] != row['block_hash']
                or replayed['status'] != 'verified_observation' or replayed['settlement_journaled'] is not False):
            raise ValueError('Evidence identity or content mismatch')
        return original
    except (KeyError, TypeError, ValueError, ChainMismatch, PaymentUnverified) as exc:
        raise PaymentUnverified('Retained observation is malformed or inconsistent') from exc


class AevumJournal:
    def __init__(self, engine, clock=time.time):
        _engine(engine)
        self.engine = engine
        self.clock = clock
        with self.engine.connect() as conn:
            _verify_schema(conn)

    def publish_policy(self, policy: RouterPolicy, *, expected_epoch: int, enabled: bool = True) -> int:
        if not isinstance(policy, RouterPolicy) or type(enabled) is not bool:
            raise ValueError('Valid router policy and explicit enabled state are required')
        _epoch(expected_epoch)
        with self.engine.begin() as conn:
            _verify_schema(conn)
            head = _head(conn)
            if head != expected_epoch:
                raise PaymentUnverified('Stale policy epoch')
            if head and policy.min_confirmations < _policy(conn, head)[0].min_confirmations:
                raise PaymentUnverified('Confirmation floor cannot be lowered')
            epoch = head + 1
            conn.execute(text('INSERT INTO aevum_journal_policy VALUES (:epoch,:enabled,:floor,:policy)'),
                         {'epoch': epoch, 'enabled': enabled, 'floor': policy.min_confirmations,
                          'policy': _json(asdict(policy))})
            conn.execute(text('UPDATE aevum_journal_head SET epoch=:epoch WHERE singleton=1'), {'epoch': epoch})
            return epoch

    def create_invoice(self, invoice: Invoice, *, business_reference: str, expected_epoch: int) -> None:
        if not isinstance(invoice, Invoice):
            raise ValueError('Trusted invoice is required')
        _identifier(invoice.id, 'invoice_id')
        _identifier(invoice.actor, 'actor_id')
        _identifier(business_reference, 'business_reference')
        _epoch(expected_epoch)
        try:
            with self.engine.begin() as conn:
                _verify_schema(conn)
                head = _head(conn)
                if head != expected_epoch or not head:
                    raise PaymentUnverified('Stale or unavailable policy epoch')
                policy, enabled = _policy(conn, head)
                if not enabled:
                    raise PaymentUnverified('Router policy is paused')
                payment_plan(invoice, policy, now=int(self.clock()))
                existing = conn.execute(text('SELECT * FROM aevum_journal_invoice WHERE invoice_id=:id OR business_reference=:reference'),
                                        {'id': invoice.id, 'reference': business_reference}).mappings().all()
                if existing:
                    if (len(existing) == 1 and existing[0]['invoice_id'] == invoice.id
                            and existing[0]['business_reference'] == business_reference
                            and existing[0]['actor'] == invoice.actor
                            and existing[0]['invoice_json'] == _json(asdict(invoice))):
                        return
                    raise PaymentUnverified('Invoice or business reference is already present')
                conn.execute(text('INSERT INTO aevum_journal_invoice VALUES(:id,:reference,:actor,:invoice)'),
                             {'id': invoice.id, 'reference': business_reference, 'actor': invoice.actor,
                              'invoice': _json(asdict(invoice))})
        except IntegrityError as exc:
            raise PaymentUnverified('Invoice or business reference is already present') from exc

    def reserve(self, invoice_id, actor_id, *, expected_epoch: int) -> dict:
        _epoch(expected_epoch)
        with self.engine.begin() as conn:
            _verify_schema(conn)
            head = _head(conn)
            if head != expected_epoch or not head:
                raise PaymentUnverified('Stale or unavailable policy epoch')
            policy, enabled = _policy(conn, head)
            if not enabled:
                raise PaymentUnverified('Router policy is paused')
            invoice = _invoice(conn, invoice_id, actor_id)
            if conn.execute(text('SELECT 1 FROM aevum_journal_observation WHERE invoice_id=:id'),
                            {'id': invoice_id}).first():
                raise PaymentUnverified('Invoice observation already exists; review required')
            plan = payment_plan(invoice, policy, now=int(self.clock()))
            reservation = conn.execute(text('SELECT * FROM aevum_journal_reservation WHERE invoice_id=:id'),
                                       {'id': invoice_id}).mappings().one_or_none()
            if reservation:
                if reservation['policy_epoch'] != head or reservation['plan_json'] != _json(plan):
                    raise PaymentUnverified('Existing reservation requires review')
            else:
                conn.execute(text('INSERT INTO aevum_journal_reservation VALUES(:id,:epoch,:plan)'),
                             {'id': invoice_id, 'epoch': head, 'plan': _json(plan)})
            return plan

    def inspect(self, invoice_id, actor_id) -> dict:
        with self.engine.begin() as conn:
            _verify_schema(conn)
            head = _head(conn)
            invoice = _invoice(conn, invoice_id, actor_id)
            reservation = conn.execute(text('SELECT * FROM aevum_journal_reservation WHERE invoice_id=:id'),
                                       {'id': invoice_id}).mappings().one_or_none()
            reference = conn.execute(text('SELECT business_reference FROM aevum_journal_invoice WHERE invoice_id=:id'),
                                     {'id': invoice_id}).scalar_one()
            if reservation is None:
                return {'invoice_id': invoice_id, 'business_reference': reference, 'state': 'created',
                        'current_epoch': head, 'observation_journaled': False,
                        'fresh_chain_check': False, 'settlement_journaled': False}
            policy, enabled = _policy(conn, reservation['policy_epoch'])
            plan = _plan(invoice, policy)
            if _json(plan) != reservation['plan_json']:
                raise PaymentUnverified('Reservation terms are inconsistent')
            observation = conn.execute(text('SELECT * FROM aevum_journal_observation WHERE invoice_id=:id'),
                                       {'id': invoice_id}).mappings().one_or_none()
            if observation:
                _retained_observation(invoice, policy, observation)
            return {'invoice_id': invoice_id, 'business_reference': reference, 'state': 'reserved',
                    'commitment': plan['commitment'],
                    'policy_epoch': reservation['policy_epoch'], 'current_epoch': head,
                    'requires_review': head != reservation['policy_epoch'] or not enabled or bool(observation and observation['requires_review']),
                    'observation_journaled': observation is not None,
                    'fresh_chain_check': False,
                    'settlement_journaled': False}

    def observe(self, invoice_id, actor_id, tx_hash, rpc) -> dict:
        try:
            tx_hash = _bytes(tx_hash, 32)
        except ValueError as exc:
            raise PaymentUnverified('Invalid transaction hash') from exc
        with self.engine.begin() as conn:
            _verify_schema(conn)
            _head(conn)
            invoice = _invoice(conn, invoice_id, actor_id)
            reservation = conn.execute(text('SELECT * FROM aevum_journal_reservation WHERE invoice_id=:id'),
                                       {'id': invoice_id}).mappings().one_or_none()
            if reservation is None:
                raise PaymentUnverified('Reservation is unavailable')
            epoch = reservation['policy_epoch']
            policy, enabled = _policy(conn, epoch)
            if _json(_plan(invoice, policy)) != reservation['plan_json']:
                raise PaymentUnverified('Reservation terms are inconsistent')
        proof = verify_router_payment(invoice, tx_hash, policy, rpc)
        evidence = _json(proof)
        digest = hashlib.sha256(evidence.encode()).hexdigest()
        try:
            with self.engine.begin() as conn:
                _verify_schema(conn)
                head = _head(conn)
                current = _invoice(conn, invoice_id, actor_id)
                if current != invoice:
                    raise PaymentUnverified('Invoice changed during verification')
                existing = conn.execute(text('SELECT * FROM aevum_journal_observation WHERE invoice_id=:id'),
                                        {'id': invoice_id}).mappings().one_or_none()
                requires_review = head != epoch or not enabled
                if existing:
                    original = _retained_observation(invoice, policy, existing)
                    if existing['tx_hash'] != tx_hash or existing['block_hash'] != proof['block_hash']:
                        raise PaymentUnverified('Observation changed; review required')
                    try:
                        if any(original[key] != proof[key] for key in
                               ('invoice_id', 'transaction_hash', 'commitment', 'amount_atomic', 'block_hash', 'block_number')):
                            raise ValueError('Observation identity differs')
                        if any(original['rpc_results'][key] != proof['rpc_results'][key]
                               for key in ('receipt', 'transaction', 'block')):
                            raise ValueError('Canonical chain evidence differs')
                    except (KeyError, TypeError, ValueError) as exc:
                        raise PaymentUnverified('Observation changed; review required') from exc
                    requires_review = requires_review or existing['requires_review']
                else:
                    conn.execute(text('INSERT INTO aevum_journal_observation VALUES(:id,44005,:tx,:block,:evidence,:digest,:review)'),
                                 {'id': invoice_id, 'tx': tx_hash, 'block': proof['block_hash'],
                                  'evidence': evidence, 'digest': digest, 'review': requires_review})
            return {'invoice_id': invoice_id, 'transaction_hash': tx_hash, 'block_hash': proof['block_hash'],
                    'commitment': proof['commitment'], 'status': 'requires_review' if requires_review else 'verified_observation',
                    'requires_review': requires_review, 'observation_journaled': True,
                    'settlement_journaled': False}
        except IntegrityError as exc:
            raise DuplicatePayment('Transaction already belongs to another invoice') from exc
