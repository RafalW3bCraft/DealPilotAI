"""PostgreSQL QDay goods orders. No signing or broadcasting in this module.

Trusted callers authenticate/recheck sessions and CSRF before every action.
Merchant token terms are separately approved integer prices, never USD rates.
Optional migration and shared policy publication are explicit operator actions.
Existing experimental invoice journals are not silently imported/settled here.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType
from uuid import uuid4

from sqlalchemy import bindparam, inspect, insert, select, text, update
from sqlalchemy.exc import IntegrityError

from commerce.merchant_catalog import MerchantCatalog, tenant_products
from commerce.tenant_orders import TenantOrders
from commerce.tenant_reservations import inventory_holds, inventory_transaction, tenant_orders
from integrations.aevum.bound_invoices import Invoice
from integrations.aevum.config import AEVUM_CHAIN_ID, TUSD8, TUSD8_DECIMALS
from integrations.aevum.errors import PaymentUnverified
from integrations.aevum.invoice_protocol import RouterPolicy, _address, _plan, payment_plan, verify_router_payment
from integrations.aevum.journal import AevumJournal, _head, _policy, _retained_observation

_MIGRATION = Path(__file__).resolve().parents[1] / 'migrations' / '013_qday_goods_orders.sql'
# PostgreSQL's canonical CHECK definitions for the reviewed optional migration.
# Check bodies as well as their names: CHECK(TRUE)/NOT VALID is not equivalent.
_CHECKS = {
    'qday_goods_terms_check': 'CHECK ((((tx_hash IS NULL) AND (receipt_json IS NULL) AND (receipt_sha256 IS NULL)) OR '
        '((tx_hash IS NOT NULL) AND (receipt_json IS NOT NULL) AND (receipt_sha256 IS NOT NULL))))',
    'qday_goods_terms_check1': 'CHECK (((receipt_json IS NULL) OR (consent_at IS NOT NULL)))',
    'qday_goods_terms_check2': 'CHECK (((NOT review_required) OR (receipt_json IS NOT NULL)))',
    'tenant_goods_orders_provider_check': "CHECK (((provider)::text = ANY ((ARRAY['paypal_sandbox'::character varying, "
        "'qday_testnet'::character varying])::text[])))",
    'tenant_goods_orders_rail_check': "CHECK (((((provider)::text = 'paypal_sandbox'::text) AND "
        "((recipient)::text ~ '^[A-Z0-9]{13}$'::text)) OR (((provider)::text = 'qday_testnet'::text) AND "
        "((recipient)::text ~ '^0x[0-9a-f]{40}$'::text) AND ((state)::text = ANY ((ARRAY['PREPARED'::character varying, "
        "'CAPTURE_PENDING'::character varying, 'REQUIRES_REVIEW'::character varying, 'PAID'::character varying, "
        "'CANCELED'::character varying])::text[])) AND (approval_url IS NULL))))",
}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _canonical_check(definition):
    # pg_dump/restore reparses text-array coercions as per-element coercions.
    # Normalize only these equivalent literal casts, preserving boolean groups,
    # operators, functions and every accepted value (never strip all parentheses).
    definition = re.sub(r'\(ARRAY\[(.*?)\]\)::text\[\]', r'ARRAY[\1]', definition)
    definition = re.sub(r"\('([^']*)'::character varying\)::text", r"'\1'", definition)
    return re.sub(r"'([^']*)'::character varying", r"'\1'", definition)


def _verify_schema(conn):
    if conn.dialect.name != 'postgresql':
        raise ValueError('QDay goods orders require PostgreSQL')
    tables = set(inspect(conn).get_table_names())
    if not {'qday_goods_schema', 'qday_goods_terms'} <= tables:
        raise PaymentUnverified('Explicit QDay goods migration required')
    rows = conn.execute(text('SELECT version,checksum FROM qday_goods_schema')).all()
    if rows != [(1, hashlib.sha256(_MIGRATION.read_bytes()).hexdigest())]:
        raise PaymentUnverified('QDay goods schema checksum mismatch')
    inspector = inspect(conn)
    required = {'order_id', 'session_hash', 'proof_id', 'policy_epoch', 'invoice_json', 'consent_digest', 'review_required'}
    columns = {row['name']: row for row in inspector.get_columns('qday_goods_terms')}
    if not required <= columns.keys() or any(columns[name]['nullable'] for name in required):
        raise PaymentUnverified('Required QDay terms cannot be nullable or missing')
    if (inspector.get_pk_constraint('qday_goods_terms')['constrained_columns'] != ['order_id']
            or ['tx_hash'] not in [row['column_names'] for row in inspector.get_unique_constraints('qday_goods_terms')]
            or ['quote_id'] not in [row['column_names'] for row in inspector.get_unique_constraints('tenant_goods_orders')]
            or next(row for row in inspector.get_columns('tenant_goods_orders') if row['name'] == 'recipient')['type'].length != 42):
        raise PaymentUnverified('QDay order keys or recipient schema are inconsistent')
    checks = conn.execute(text('''SELECT x.conname,pg_get_constraintdef(x.oid),x.convalidated
        FROM pg_constraint x WHERE x.connamespace=current_schema()::regnamespace
          AND x.conrelid IN ('qday_goods_terms'::regclass,'tenant_goods_orders'::regclass)
          AND x.conname IN :names''').bindparams(bindparam('names', expanding=True)),
          {'names': list(_CHECKS)}).all()
    if ({name: _canonical_check(definition) for name, definition, _ in checks}
            != {name: _canonical_check(definition) for name, definition in _CHECKS.items()}
            or any(not valid for _, _, valid in checks)):
        raise PaymentUnverified('QDay rail checks are missing, unvalidated or changed')
    expected_fks = {(('order_id',), 'tenant_goods_orders', ('id',)),
                    (('proof_id',), 'aevum_wallet_challenges', ('id',)),
                    (('policy_epoch',), 'aevum_journal_policy', ('epoch',))}
    fks = inspector.get_foreign_keys('qday_goods_terms')
    if {(tuple(f['constrained_columns']), f['referred_table'], tuple(f['referred_columns'])) for f in fks} != expected_fks:
        raise PaymentUnverified('QDay order foreign keys are missing or changed')
    unsafe_keys = conn.execute(text('''SELECT count(*) FROM pg_constraint x
        LEFT JOIN pg_class target ON target.oid=x.confrelid
        LEFT JOIN pg_namespace target_ns ON target_ns.oid=target.relnamespace
        WHERE x.connamespace=current_schema()::regnamespace
          AND x.conrelid IN ('qday_goods_terms'::regclass,'tenant_goods_orders'::regclass)
          AND x.contype IN ('p','u','f') AND
            (NOT x.convalidated OR x.condeferrable OR
             (x.contype='f' AND target_ns.nspname<>current_schema()))''')).scalar_one()
    if unsafe_keys:
        raise PaymentUnverified('QDay order keys are deferred, unvalidated or cross-schema')
    body = re.search(r'AS \$\$(.*?)\$\$;', _MIGRATION.read_text(), re.DOTALL).group(1)
    guards = conn.execute(text('''SELECT t.tgtype,p.prosrc,t.tgqual,t.tgnargs,t.tgenabled,p.prosecdef,p.proconfig
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_proc p ON p.oid=t.tgfoid
        WHERE n.nspname=current_schema() AND p.pronamespace=n.oid AND c.relname='qday_goods_terms'
          AND t.tgname='qday_goods_terms_immutable' AND p.proname='qday_goods_terms_guard' ''')).all()
    if len(guards) != 1 or guards[0] != (27, body, None, 0, 'O', False, None):
        raise PaymentUnverified('QDay immutable terms guard is missing or changed')


def migrate_qday_orders(engine):
    """Explicit optional migration; no hosted startup mutation or SQLite fallback.

    All pre-rail workers must be stopped before applying; do not roll back to
    an old binary while QDay rows exist. Back up and test restore first.
    """
    if engine.dialect.name != 'postgresql':
        raise ValueError('QDay goods orders require PostgreSQL')
    with engine.begin() as conn:
        conn.execute(text('SELECT pg_advisory_xact_lock(873459919)'))
        tables = set(inspect(conn).get_table_names())
        if {'qday_goods_schema', 'qday_goods_terms'} & tables:
            _verify_schema(conn)
            return
        if not {'tenant_goods_orders', 'aevum_wallet_challenges', 'aevum_journal_policy'} <= tables:
            raise PaymentUnverified('Platform, wallet and policy migrations required')
        source = _MIGRATION.read_text()
        conn.exec_driver_sql(source)
        conn.execute(text('INSERT INTO qday_goods_schema VALUES(1,:checksum)'),
                     {'checksum': hashlib.sha256(source.encode()).hexdigest()})


@dataclass(frozen=True)
class MerchantTokenTerms:
    recipient: str
    unit_amount: int
    product_version: int

    def __post_init__(self):
        object.__setattr__(self, 'recipient', _address(self.recipient))
        if (type(self.unit_amount) is not int or not 0 < self.unit_amount < 2**256
                or type(self.product_version) is not int or self.product_version < 1):
            raise ValueError('Approved atomic token price and catalog version required')


class QDayOrders:
    def __init__(self, reservations, proofs, *, policy, merchant_terms):
        if reservations is not proofs.reservations or not isinstance(policy, RouterPolicy):
            raise ValueError('Shared quote authority and reviewed router policy required')
        self.reservations, self.proofs = reservations, proofs
        self.directory, self.engine, self.policy = reservations.directory, reservations.engine, policy
        self.journal = AevumJournal(self.engine)  # read-only schema verification; policy source only
        self.merchant_terms = MappingProxyType({org: MappingProxyType(dict(items))
                                                for org, items in merchant_terms.items()})
        if any(not isinstance(item, MerchantTokenTerms) for items in self.merchant_terms.values() for item in items.values()):
            raise ValueError('Approved merchant token terms required')
        with self.engine.connect() as conn:
            _verify_schema(conn)

    def _policy(self, conn, expected_epoch=None):
        epoch = _head(conn)
        policy, enabled = _policy(conn, epoch)
        if not enabled or policy != self.policy or expected_epoch is not None and epoch != expected_epoch:
            raise PaymentUnverified('Router policy changed or paused; manual reconciliation required')
        return epoch

    def _row(self, conn, actor, identifier):
        actor = self.reservations._actor(actor)
        if not isinstance(identifier, str) or re.fullmatch('[a-f0-9]{32}', identifier) is None:
            raise PermissionError('Order unavailable')
        # READ COMMITTED may observe a settlement commit between statements.
        # Read financial state and immutable/receipt terms in one MVCC snapshot;
        # this historical read must not lock stock or span network operations.
        row = conn.execute(text('''SELECT o.*, t.* FROM tenant_goods_orders AS o
            JOIN qday_goods_terms AS t ON t.order_id=o.id
            WHERE o.id=:id AND o.provider='qday_testnet' '''), {'id': identifier}).mappings().first()
        if row is None or row['shopper_actor'] != actor:
            raise PermissionError('Buyer order unavailable')
        terms = row
        if type(terms['review_required']) is not bool:
            raise PaymentUnverified('Retained review state is invalid')
        invoice = Invoice(**json.loads(terms['invoice_json']))
        if (_json(asdict(invoice)) != terms['invoice_json'] or invoice.id != row['id']
                or invoice.actor != actor or invoice.merchant != row['recipient']
                or invoice.chain != AEVUM_CHAIN_ID or invoice.created_at != row['created_at']
                or invoice.expires_at != row['expires_at'] or invoice.status != 'pending'
                or invoice.tx_hash is not None or invoice.historical_status is not None):
            raise PaymentUnverified('Retained order terms are inconsistent')
        retained_policy, _ = _policy(conn, terms['policy_epoch'])
        plan = _plan(invoice, retained_policy)
        digest = self._digest(row, terms['session_hash'], terms['policy_epoch'], plan)
        if digest != terms['consent_digest']:
            raise PaymentUnverified('Retained consent terms are inconsistent')
        if terms['consent_at'] is not None:
            if (not invoice.created_at <= terms['consent_at'] < invoice.expires_at
                    or row['provider_order_id'] != plan['commitment'][2:]
                    or row['state'] not in {'CAPTURE_PENDING', 'REQUIRES_REVIEW', 'PAID'}):
                raise PaymentUnverified('Retained consent state is inconsistent')
        elif row['state'] not in {'PREPARED', 'CANCELED'} or row['provider_order_id'] is not None:
            raise PaymentUnverified('Order has no matching buyer consent')
        if row['state'] == 'PAID':
            try:
                retained = json.loads(terms['receipt_json'])
                _retained_observation(invoice, retained_policy, dict(evidence_json=terms['receipt_json'],
                    evidence_sha256=terms['receipt_sha256'], chain_id=AEVUM_CHAIN_ID,
                    tx_hash=terms['tx_hash'], invoice_id=invoice.id, block_hash=retained['block_hash']))
                if row['capture_id'] != terms['tx_hash'][2:]:
                    raise ValueError('Capture reference differs')
            except (KeyError, TypeError, ValueError) as exc:
                raise PaymentUnverified('Retained settlement is inconsistent') from exc
        elif any(terms[key] is not None for key in ('receipt_json', 'receipt_sha256', 'tx_hash')) or row['capture_id'] is not None:
            raise PaymentUnverified('Nonpaid order carries inconsistent settlement evidence')
        return row, terms, invoice, plan

    @staticmethod
    def _digest(row, session_hash, epoch, plan):
        return hashlib.sha256(_json(dict(order_id=row['id'], quote_id=row['quote_id'],
            buyer=row['shopper_actor'], organization_id=row['organization_id'], snapshot=row['snapshot'],
            session_hash=session_hash, policy_epoch=epoch, plan=plan)).encode()).hexdigest()

    @staticmethod
    def _view(row, terms, invoice, plan):
        return dict(id=row['id'], quote_id=row['quote_id'], provider='qday_testnet',
            payment_status=row['state'], fulfillment_state=row['fulfillment_state'], version=row['version'],
            catalog_total=row['snapshot']['total'], catalog_currency=row['snapshot']['currency'],
            amount_atomic=str(invoice.amount), payer=invoice.payer, recipient=invoice.merchant,
            asset_contract_address=TUSD8.lower(), asset_decimals=TUSD8_DECIMALS,
            router=plan['payment']['to'], policy_epoch=terms['policy_epoch'],
            chain_id=AEVUM_CHAIN_ID, expires_at=invoice.expires_at,
            consent_digest=terms['consent_digest'], requires_buyer_consent=terms['consent_at'] is None,
            requires_manual_review=terms['review_required'],
            transaction_hash=terms['tx_hash'], fresh_chain_check=False)

    def get(self, actor, identifier):
        with self.engine.connect() as conn:
            row, terms, invoice, plan = self._row(conn, actor, identifier)
            return self._view(row, terms, invoice, plan)

    def fulfillment_orders(self, actor):
        """Bounded current-member/buyer projection, without wallet proof or consent.

        Historical receipts are validated, but listing never queries the chain.
        A review flag remains visible while denying fulfillment transitions.
        """
        actor = self.reservations._actor(actor)
        orgs = [m['organization_id'] for m in self.directory.memberships(actor)
                if m['status'] not in {'suspended', 'rejected'}]
        with self.engine.connect() as conn:
            rows = conn.execute(select(tenant_orders).where(tenant_orders.c.provider == 'qday_testnet',
                (tenant_orders.c.shopper_actor == actor) | tenant_orders.c.organization_id.in_(orgs))
                .order_by(tenant_orders.c.created_at.desc(), tenant_orders.c.id).limit(100)).mappings().all()
            result = []
            for row in rows:
                role = 'shopper' if row['shopper_actor'] == actor else self.directory.identity(actor, row['organization_id'])['role']
                validated, terms, invoice, _ = self._row(conn, row['shopper_actor'], row['id'])
                row = validated
                result.append(dict(id=row['id'], title=row['snapshot']['title'], sku=row['sku'], quantity=row['quantity'],
                    payment_status=row['state'], fulfillment_state=row['fulfillment_state'], version=row['version'],
                    amount_atomic=str(invoice.amount), review_required=terms['review_required'],
                    buyer_view=row['shopper_actor'] == actor,
                    allowed_fulfillment=[] if terms['review_required'] else sorted(TenantOrders._allowed(role, validated))))
            return result

    def review_count(self, actor):
        if not self.directory.is_platform_owner(actor):
            raise PermissionError('Platform owner access required')
        with self.engine.connect() as conn:
            return conn.execute(text('SELECT count(*) FROM qday_goods_terms WHERE review_required IS TRUE')).scalar_one()

    def _approved_terms(self, organization, snapshot):
        approved = self.merchant_terms.get(organization, {}).get(snapshot['sku'])
        if approved is None or approved.product_version != snapshot['product_version']:
            raise ValueError('Explicit current merchant token price and recipient required')
        amount = approved.unit_amount * snapshot['quantity']
        if amount >= 2**256 or approved.recipient == self.policy.router:
            raise ValueError('Invalid token invoice terms')
        return approved, amount

    def quote_supported(self, quote):
        """Display hint only; preview and preparation independently recheck authority."""
        try:
            self._approved_terms(quote['organization_id'], quote)
            return bool(quote['can_prepare'])
        except (KeyError, ValueError):
            return False

    def preview(self, actor, quote_id, *, payer=None):
        """Reject unsupported quotes before requesting a readable wallet signature."""
        with inventory_transaction(self.engine) as conn:
            self._policy(conn)
            self.proofs._scope(actor, quote_id, connection=conn)
            quote = self.reservations._row(conn, quote_id)
            approved, amount = self._approved_terms(quote['organization_id'], quote['snapshot'])
            if payer is not None and _address(payer) in {approved.recipient, self.policy.router}:
                raise ValueError('Payer must differ from recipient and router')
            return dict(amount_atomic=str(amount), recipient=approved.recipient)

    def prepare(self, actor, session_hash, quote_id, proof_id):
        """One transaction transfers an unpaid hold to a unique cross-rail order."""
        with inventory_transaction(self.engine) as conn:
            epoch = self._policy(conn)
            quote = self.reservations._row(conn, quote_id)
            if actor != quote['shopper_actor']:
                raise PermissionError('Only the buyer may prepare payment')
            self.reservations._store(conn, organization=quote['organization_id'])
            product = self.reservations._product(conn, quote['organization_id'], quote['snapshot']['sku'])
            existing = conn.execute(select(tenant_orders).where(tenant_orders.c.quote_id == quote_id)).mappings().first()
            if existing:
                row, terms, invoice, plan = self._row(conn, actor, existing['id'])
                if terms['session_hash'] != session_hash or terms['proof_id'] != proof_id:
                    raise PaymentUnverified('Order binding differs')
                return self._view(row, terms, invoice, plan)
            wallet = self.proofs.require(actor, session_hash, quote_id, proof_id, connection=conn)
            approved, amount = self._approved_terms(quote['organization_id'], quote['snapshot'])
            now = int(self.reservations.clock())
            invoice = Invoice(uuid4().hex, approved.recipient, wallet['wallet_address'], actor,
                amount, AEVUM_CHAIN_ID, now, quote['expires_at'], 'pending', None)
            plan = payment_plan(invoice, self.policy, now=now)
            row = dict(id=invoice.id, quote_id=quote_id, organization_id=quote['organization_id'],
                shopper_actor=actor, sku=product.sku, quantity=quote['snapshot']['quantity'],
                snapshot=dict(quote['snapshot']), recipient=approved.recipient, provider='qday_testnet',
                state='PREPARED', fulfillment_state='UNFULFILLED', version=1,
                created_at=now, expires_at=quote['expires_at'])
            conn.execute(insert(tenant_orders).values(**row))
            digest = self._digest(row, session_hash, epoch, plan)
            conn.execute(text('''INSERT INTO qday_goods_terms
                (order_id,session_hash,proof_id,policy_epoch,invoice_json,consent_digest)
                VALUES(:id,:session,:proof,:epoch,:invoice,:digest)'''),
                dict(id=invoice.id, session=session_hash, proof=proof_id, epoch=epoch,
                     invoice=_json(asdict(invoice)), digest=digest))
            conn.execute(update(inventory_holds).where(inventory_holds.c.quote_id == quote_id).values(state='CANCELED'))
            self.directory._audit(conn, actor, row['organization_id'], 'qday_hold_converted', invoice.id)
        return self.get(actor, invoice.id)

    def authorize(self, actor, session_hash, identifier, consent_digest):
        """Caller must obtain an explicit consent action. Wallet still approves each TX.

        CAPTURE_PENDING is durable *before* calldata is returned. Lost responses
        retain stock indefinitely for reconciliation; this method never sends TXs.
        """
        with inventory_transaction(self.engine) as conn:
            epoch = self._policy(conn)
            row, terms, invoice, plan = self._row(conn, actor, identifier)
            self.reservations._store(conn, organization=row['organization_id'])
            product = self.reservations._product(conn, row['organization_id'], row['sku'])
            row, terms, invoice, plan = self._row(conn, actor, identifier)
            if (terms['session_hash'] != session_hash or terms['consent_digest'] != consent_digest
                    or terms['policy_epoch'] != epoch or row['state'] not in {'PREPARED', 'CAPTURE_PENDING'}
                    or int(self.reservations.clock()) >= invoice.expires_at):
                raise ValueError('Current buyer consent, session and unexpired order required')
            # Once released, immutable terms stay authoritative; catalog changes
            # cannot silently rewrite the invoice or free its uncertain stock.
            if row['state'] == 'PREPARED':
                if product.version != row['snapshot']['product_version']:
                    raise ValueError('Catalog changed before consent')
                wallet = self.proofs.proofs.require(terms['proof_id'], actor=actor, session_hash=session_hash,
                    connection=conn, **self.proofs._scope_for_order_quote(conn, row))
                consent_at = int(self.reservations.clock())
                if not invoice.created_at <= consent_at < min(invoice.expires_at, wallet['expires_at']):
                    raise ValueError('Order or wallet proof expired before consent committed')
                conn.execute(text('UPDATE qday_goods_terms SET consent_at=:now WHERE order_id=:id'),
                             {'id': identifier, 'now': consent_at})
                conn.execute(update(tenant_orders).where(tenant_orders.c.id == identifier,
                    tenant_orders.c.provider == 'qday_testnet').values(
                        state='CAPTURE_PENDING', provider_order_id=plan['commitment'][2:], version=row['version']+1))
                self.directory._audit(conn, actor, row['organization_id'], 'qday_wallet_plan_authorized', identifier)
        return plan

    def _cancel_prepared(self, actor, identifier, *, expired_only=False):
        with inventory_transaction(self.engine) as conn:
            row, _, _, _ = self._row(conn, actor, identifier)
            if expired_only and row['expires_at'] > int(self.reservations.clock()):
                return False
            conn.execute(select(tenant_products).where(tenant_products.c.organization_id == row['organization_id'],
                tenant_products.c.sku == row['sku']).with_for_update()).first()
            row, _, _, _ = self._row(conn, actor, identifier)
            if row['state'] not in {'PREPARED', 'CANCELED'}:
                raise ValueError('Wallet payment may exist; retain inventory and reconcile')
            if row['state'] == 'PREPARED':
                conn.execute(update(tenant_orders).where(tenant_orders.c.id == identifier,
                    tenant_orders.c.provider == 'qday_testnet').values(state='CANCELED', version=row['version']+1))
                self.directory._audit(conn, actor, row['organization_id'], 'qday_unsent_canceled', identifier)
                return True
            return False

    def cancel_prepared(self, actor, identifier):
        self._cancel_prepared(actor, identifier)
        return self.get(actor, identifier)

    def expire_prepared(self):
        with self.engine.connect() as conn:
            candidates = conn.execute(select(tenant_orders).where(tenant_orders.c.provider == 'qday_testnet',
                tenant_orders.c.state == 'PREPARED', tenant_orders.c.expires_at <= int(self.reservations.clock()))
                .order_by(tenant_orders.c.expires_at, tenant_orders.c.id).limit(1000)).mappings().all()
        count = 0
        for row in candidates:
            try:
                count += self._cancel_prepared(row['shopper_actor'], row['id'], expired_only=True)
            except ValueError:
                pass  # Concurrent consent wins; never release an uncertain order.
        return count

    def reconcile(self, actor, identifier, tx_hash, rpc):
        """Fresh pinned router verification, one receipt, one stock debit, one commit."""
        with self.engine.begin() as conn:
            row, terms, invoice, _ = self._row(conn, actor, identifier)
            self._policy(conn, terms['policy_epoch'])
            if terms['consent_at'] is None or row['state'] not in {'CAPTURE_PENDING', 'REQUIRES_REVIEW', 'PAID'}:
                raise ValueError('Explicit buyer consent is required before settlement')
            if terms['review_required']:
                raise PaymentUnverified('Settlement requires manual review')
        # No DB lock across network IO. Failure never releases stock or changes PAID.
        observation = verify_router_payment(invoice, tx_hash, self.policy, rpc)
        review_detected = False
        try:
            with inventory_transaction(self.engine) as conn:
                self._policy(conn, terms['policy_epoch'])
                product = conn.execute(select(tenant_products).where(
                    tenant_products.c.organization_id == row['organization_id'], tenant_products.c.sku == row['sku'])
                    .with_for_update()).mappings().one()
                current, retained, _, plan = self._row(conn, actor, identifier)
                if retained['consent_at'] != terms['consent_at'] or current['state'] not in {'CAPTURE_PENDING', 'REQUIRES_REVIEW', 'PAID'}:
                    raise PaymentUnverified('Order changed during verification')
                if current['state'] == 'PAID':
                    if retained['tx_hash'] != observation['transaction_hash']:
                        raise PaymentUnverified('Conflicting settlement')
                    historical = json.loads(retained['receipt_json'])
                    for key in ('block_hash', 'block_number', 'commitment', 'amount_atomic'):
                        if historical[key] != observation[key]:
                            review_detected = True
                    for key in ('receipt', 'transaction', 'block'):
                        if historical['rpc_results'][key] != observation['rpc_results'][key]:
                            review_detected = True
                    if review_detected:
                        conn.execute(text('UPDATE qday_goods_terms SET review_required=TRUE WHERE order_id=:id'), {'id': identifier})
                        conn.execute(update(tenant_orders).where(tenant_orders.c.id == identifier,
                            tenant_orders.c.provider == 'qday_testnet').values(version=tenant_orders.c.version+1))
                        self.directory._audit(conn, 'qday-verifier', row['organization_id'], 'qday_canonical_review', identifier)
                    else:
                        return self._view(current, retained, invoice, plan)
                elif product['stock'] < current['quantity']:
                    raise PaymentUnverified('Stock requires manual reconciliation')
                if not review_detected:
                    raw = _json(observation)
                    conn.execute(text('''UPDATE qday_goods_terms SET tx_hash=:tx,receipt_json=:receipt,
                        receipt_sha256=:digest WHERE order_id=:id'''),
                        {'id': identifier, 'tx': observation['transaction_hash'], 'receipt': raw,
                         'digest': hashlib.sha256(raw.encode()).hexdigest()})
                    after, version = product['stock'] - current['quantity'], product['version'] + 1
                    conn.execute(update(tenant_products).where(tenant_products.c.organization_id == row['organization_id'],
                        tenant_products.c.sku == row['sku']).values(stock=after, version=version))
                    conn.execute(update(tenant_orders).where(tenant_orders.c.id == identifier,
                        tenant_orders.c.provider == 'qday_testnet').values(state='PAID',
                            capture_id=observation['transaction_hash'][2:], version=current['version']+1))
                    MerchantCatalog._audit(conn, {'organization_id': row['organization_id'], 'user_id': 'qday-verifier'},
                        row['sku'], product['stock'], after, version, 'Verified QDay order '+identifier, 'sale')
                    self.directory._audit(conn, 'qday-verifier', row['organization_id'], 'qday_payment_verified', identifier)
        except IntegrityError as exc:
            raise PaymentUnverified('Transaction already consumed or settlement conflict') from exc
        if review_detected:
            raise PaymentUnverified('Canonical payment evidence changed; manual review required')
        return self.get(actor, identifier)

    def _fulfillment_row(self, conn, actor, identifier):
        actor = self.reservations._actor(actor)
        row = conn.execute(select(tenant_orders).where(tenant_orders.c.id == identifier,
            tenant_orders.c.provider == 'qday_testnet')).mappings().first()
        if row is None:
            raise PermissionError('Order unavailable')
        role = 'shopper' if actor == row['shopper_actor'] else self.directory.identity(actor, row['organization_id'])['role']
        # Revalidate retained payment evidence for staff too, before fulfillment.
        validated, terms, _, _ = self._row(conn, row['shopper_actor'], identifier)
        if terms['review_required']:
            raise PermissionError('Settlement requires manual review before fulfillment')
        return validated, role

    def allowed_fulfillment(self, actor, identifier):
        with self.engine.connect() as conn:
            row, role = self._fulfillment_row(conn, actor, identifier)
            return sorted(TenantOrders._allowed(role, row))

    def fulfill(self, actor, identifier, state, version, reason):
        """Explicit staff delivery records; never automatic shipping or payment."""
        if (type(version) is not int or version < 1 or not isinstance(state, str)
                or not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 500):
            raise ValueError('State, version and non-sensitive fulfillment note required')
        with inventory_transaction(self.engine) as conn:
            row, role = self._fulfillment_row(conn, actor, identifier)
            conn.execute(select(tenant_products.c.sku).where(
                tenant_products.c.organization_id == row['organization_id'], tenant_products.c.sku == row['sku'])
                .with_for_update()).first()
            row, role = self._fulfillment_row(conn, actor, identifier)
            if state not in TenantOrders._allowed(role, row):
                raise PermissionError('Fulfillment transition denied')
            changed = conn.execute(update(tenant_orders).where(tenant_orders.c.id == identifier,
                tenant_orders.c.provider == 'qday_testnet', tenant_orders.c.state == 'PAID',
                tenant_orders.c.version == version, tenant_orders.c.fulfillment_state == row['fulfillment_state'])
                .values(fulfillment_state=state, version=version+1))
            if changed.rowcount != 1:
                raise ValueError('Order changed; reload')
            self.directory._audit(conn, actor, row['organization_id'], 'qday_goods_'+state.lower(),
                                  identifier+': '+reason.strip()[:465])
        # Return a minimal staff-safe result; no buyer session/proof is exposed.
        return dict(id=identifier, fulfillment_state=state, version=version+1)
