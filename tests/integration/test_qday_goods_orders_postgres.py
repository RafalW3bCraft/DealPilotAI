"""Local PostgreSQL and signatures; all RPC settlement data are synthetic."""
import pytest
from sqlalchemy import select, text

pytest.importorskip('eth_account', reason='Install requirements-qday.txt for wallet cryptography')

from commerce.qday_orders import MerchantTokenTerms, QDayOrders, _CHECKS, _canonical_check, migrate_qday_orders
from commerce.tenant_orders import TenantOrders
from commerce.tenant_reservations import tenant_orders
from integrations.aevum.errors import ChainMismatch, PaymentUnverified
from integrations.aevum.invoice_protocol import RouterPolicy
from integrations.aevum.journal import AevumJournal, migrate_journal
from tests.commerce.test_aevum_invoice_protocol import CODE, CODE_HASH, ROUTER
from tests.commerce.test_aevum_bound_invoices import MERCHANT, TX, FakeRPC, evidence, topic
from tests.commerce.test_tenant_orders import SandboxGateway
from tests.integration.test_aevum_wallet_proofs_postgres import ReadRPC, SESSION
from tests.integration.test_quote_wallet_proofs_postgres import binding, held  # noqa: F401
from tests.integration.test_tenant_reservations_postgres import postgres_inventory  # noqa: F401


@pytest.fixture
def checkout(binding):
    directory, catalog, reservations, bridge, quote, wallet, now = binding
    migrate_journal(directory.engine)
    policy = RouterPolicy(ROUTER, CODE_HASH, CODE_HASH, 12)
    AevumJournal(directory.engine).publish_policy(policy, expected_epoch=0)
    migrate_qday_orders(directory.engine)
    challenge, signature = held(binding)
    bridge.verify('buyer', SESSION, quote['id'], challenge['id'], signature, ReadRPC())
    terms = {quote['organization_id']: {'SKU-1': MerchantTokenTerms(MERCHANT, 2_000_000, 1)}}
    service = QDayOrders(reservations, bridge, policy=policy, merchant_terms=terms)
    return service, quote, challenge, binding


def prepare(checkout):
    service, quote, challenge, _ = checkout
    return service.prepare('buyer', SESSION, quote['id'], challenge['id'])


def test_qday_conversion_is_atomic_exclusive_and_separate_from_usd_price(checkout):
    service, quote, _, binding = checkout
    directory, catalog, reservations, *_ = binding
    order = prepare(checkout)
    assert order['amount_atomic'] == '2000000'  # explicit test token terms, not USD conversion
    assert order['catalog_total'] == '12.50'
    assert order['payment_status'] == 'PREPARED' and order['requires_buyer_consent']
    assert 'approval' not in order and 'payment' not in order
    assert directory.published_products('pg-store')[0].stock == 0
    assert catalog.products('merchant')[0].stock == 1
    with directory.engine.connect() as connection:
        assert len(connection.execute(select(tenant_orders)).all()) == 1
    paypal = TenantOrders(reservations, gateway=SandboxGateway(), recipients={quote['organization_id']: 'MERCHANT12345'})
    with pytest.raises((ValueError, PermissionError)):
        paypal.prepare('buyer', quote['id'])
    with pytest.raises(PermissionError):
        paypal.get('buyer', order['id'])
    assert paypal.list_for('buyer') == []
    with pytest.raises(ValueError):
        reservations.cancel('buyer', quote['id'])


def test_consent_is_bound_to_buyer_session_and_exact_displayed_terms(checkout):
    service, _, _, binding = checkout
    order = prepare(checkout)
    for actor, session, digest in [('other', SESSION, order['consent_digest']),
                                   ('buyer', 'ef'*32, order['consent_digest']),
                                   ('buyer', SESSION, '00'*32)]:
        with pytest.raises((ValueError, PermissionError, PaymentUnverified)):
            service.authorize(actor, session, order['id'], digest)
    assert service.get('buyer', order['id'])['payment_status'] == 'PREPARED'
    plan = service.authorize('buyer', SESSION, order['id'], order['consent_digest'])
    assert plan['amount_atomic'] == '2000000' and plan['broadcast'] is False
    assert plan['requires_buyer_approval'] is True
    assert plan == service.authorize('buyer', SESSION, order['id'], order['consent_digest'])
    binding[-1][0] = order['expires_at'] + 1
    assert binding[0].published_products('pg-store')[0].stock == 0
    assert service.expire_prepared() == 0  # calldata might already have been submitted
    with pytest.raises(ValueError):
        service.cancel_prepared('buyer', order['id'])


def test_expiring_unsent_order_never_releases_an_authorized_payment(checkout):
    service, _, _, binding = checkout
    order = prepare(checkout)
    binding[-1][0] = order['expires_at']
    assert service.expire_prepared() == 1
    assert service.expire_prepared() == 0
    assert binding[0].published_products('pg-store')[0].stock == 1
    with pytest.raises(ValueError):
        service.authorize('buyer', SESSION, order['id'], order['consent_digest'])


def test_migration_repeat_and_reopen_preserve_retained_terms(checkout):
    service, _, _, binding = checkout
    order = prepare(checkout)
    migrate_qday_orders(service.engine)
    reopened = QDayOrders(binding[2], binding[3], policy=service.policy, merchant_terms={})
    assert reopened.get('buyer', order['id']) == order
    assert prepare(checkout) == order


def test_two_payment_rails_compete_for_one_quote(checkout):
    from concurrent.futures import ThreadPoolExecutor
    service, quote, _, binding = checkout
    paypal = TenantOrders(binding[2], gateway=SandboxGateway(), recipients={quote['organization_id']: 'MERCHANT12345'})
    def run(rail):
        try:
            return (prepare(checkout) if rail == 'qday' else paypal.prepare('buyer', quote['id']))['id']
        except (ValueError, PermissionError, PaymentUnverified):
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, ['qday', 'paypal']))
    assert sum(value is not None for value in results) == 1
    with service.engine.connect() as connection:
        assert len(connection.execute(select(tenant_orders)).all()) == 1


def test_qday_requires_explicit_terms_and_current_wallet_binding(checkout):
    service, quote, challenge, binding = checkout
    empty = QDayOrders(binding[2], binding[3], policy=service.policy, merchant_terms={})
    with pytest.raises(ValueError):
        empty.prepare('buyer', SESSION, quote['id'], challenge['id'])
    with pytest.raises(PaymentUnverified):
        service.prepare('buyer', 'ef'*32, quote['id'], challenge['id'])
    binding[3].proofs.revoke(challenge['id'], actor='buyer')
    with pytest.raises(PaymentUnverified):
        prepare(checkout)


@pytest.mark.parametrize('amount', [0, -1, True, 1.5, '100', 2**256])
def test_token_terms_reject_unsafe_amounts(amount):
    with pytest.raises(ValueError):
        MerchantTokenTerms(MERCHANT, amount, 1)


def authorized(checkout):
    service, *_ = checkout
    order = prepare(checkout)
    plan = service.authorize('buyer', SESSION, order['id'], order['consent_digest'])
    return order, plan


def payment_rpc(order, plan):
    from copy import deepcopy
    from integrations.aevum.invoice_protocol import INVOICE_PAID_TOPIC
    result = evidence(amount=int(plan['amount_atomic']))
    result['eth_getTransactionByHash'].update({'from': plan['payer'], 'to': plan['payment']['to'],
        'value': '0x0', 'input': plan['payment']['data']})
    result['eth_getBlockByNumber']['timestamp'] = hex(order['expires_at'] - 1)
    transfer = result['eth_getTransactionReceipt']['logs'][0]
    transfer['topics'] = [transfer['topics'][0], topic(plan['payer']), topic(plan['merchant'])]
    paid = deepcopy(transfer)
    paid.update(address=ROUTER, topics=[INVOICE_PAID_TOPIC, plan['commitment'], plan['nonce'], topic(plan['payer'])],
        data='0x'+topic(plan['merchant'])[2:]+format(int(plan['amount_atomic']), '064x')+format(plan['deadline'], '064x'),
        logIndex='0x1')
    result['eth_getTransactionReceipt']['logs'].append(paid)
    result['eth_getCode'] = CODE
    return FakeRPC(result)


def test_fresh_verification_settles_once_after_restart_and_deadline(checkout):
    service, _, _, binding = checkout
    order, plan = authorized(checkout)
    binding[-1][0] = order['expires_at'] + 100
    reopened = QDayOrders(binding[2], binding[3], policy=service.policy, merchant_terms={})
    paid = reopened.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    assert paid['payment_status'] == 'PAID' and paid['transaction_hash'] == TX
    assert paid['fresh_chain_check'] is False  # get is historical, not a new chain check
    assert binding[1].products('merchant')[0].stock == 0
    assert reopened.reconcile('buyer', order['id'], TX, payment_rpc(order, plan)) == paid
    assert binding[1].products('merchant')[0].stock == 0
    assert reopened.allowed_fulfillment('merchant', order['id']) == ['PROCESSING']
    assert reopened.allowed_fulfillment('buyer', order['id']) == []


def test_parallel_settlement_debits_and_audits_once(checkout):
    from concurrent.futures import ThreadPoolExecutor
    from commerce.merchant_directory import platform_audit
    service, *_ = checkout
    order, plan = authorized(checkout)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan)), range(3)))
    assert all(row['payment_status'] == 'PAID' for row in results)
    with service.engine.connect() as conn:
        assert len(conn.execute(select(platform_audit).where(platform_audit.c.operation == 'qday_payment_verified')).all()) == 1


def test_historical_read_and_concurrent_settlement_use_one_snapshot(checkout):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event, current_thread
    from sqlalchemy import event
    service, *_ = checkout
    order, plan = authorized(checkout)
    selected, committed = Event(), Event()
    def pause_reader(conn, cursor, statement, parameters, context, executemany):
        if (current_thread().name.startswith('qday-historical-reader')
                and 'tenant_goods_orders' in statement and not selected.is_set()):
            # The SELECT snapshot exists; make settlement commit before Python
            # consumes it. Separate subsequent SELECTs would see newer terms.
            selected.set()
            assert committed.wait(15), 'Settlement must not wait for a historical read lock'
    event.listen(service.engine, 'after_cursor_execute', pause_reader)
    try:
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix='qday-historical-reader') as pool:
            reader = pool.submit(service.get, 'buyer', order['id'])
            try:
                assert selected.wait(15)
                service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
            finally:
                committed.set()
            historical = reader.result(timeout=15)
            assert historical['payment_status'] == 'CAPTURE_PENDING'
            assert historical['transaction_hash'] is None
    finally:
        event.remove(service.engine, 'after_cursor_execute', pause_reader)
    assert service.get('buyer', order['id'])['payment_status'] == 'PAID'


@pytest.mark.parametrize('change', ['amount', 'recipient', 'revert', 'pending', 'network', 'runtime', 'confirmations'])
def test_invalid_or_unavailable_payment_retains_stock_without_paid_state(checkout, change):
    service, _, _, binding = checkout
    order, plan = authorized(checkout)
    rpc = payment_rpc(order, plan)
    if change == 'amount': rpc.values['eth_getTransactionReceipt']['logs'][0]['data'] = '0x1'
    elif change == 'recipient': rpc.values['eth_getTransactionByHash']['to'] = MERCHANT
    elif change == 'revert': rpc.values['eth_getTransactionReceipt']['status'] = '0x0'
    elif change == 'pending': rpc.values['eth_getTransactionReceipt'] = None
    elif change == 'network': rpc.values['eth_chainId'] = '0x1'
    elif change == 'runtime': rpc.values['eth_getCode'] = '0x6001'
    else: rpc.values['eth_blockNumber'] = '0x7'
    with pytest.raises((PaymentUnverified, ChainMismatch)):
        service.reconcile('buyer', order['id'], TX, rpc)
    binding[-1][0] = order['expires_at'] + 1
    assert service.get('buyer', order['id'])['payment_status'] == 'CAPTURE_PENDING'
    assert binding[0].published_products('pg-store')[0].stock == 0
    assert binding[1].products('merchant')[0].stock == 1


def test_policy_pause_during_rpc_fences_settlement_and_retains_order(checkout):
    service, *_ = checkout
    order, plan = authorized(checkout)
    rpc = payment_rpc(order, plan)
    original = rpc.call
    def call(method, params):
        if method == 'eth_chainId':
            service.journal.publish_policy(service.policy, expected_epoch=1, enabled=False)
        return original(method, params)
    rpc.call = call
    with pytest.raises(PaymentUnverified):
        service.reconcile('buyer', order['id'], TX, rpc)
    assert service.get('buyer', order['id'])['payment_status'] == 'CAPTURE_PENDING'


def test_failed_settlement_commit_rolls_back_receipt_and_stock(checkout, monkeypatch):
    service, _, _, binding = checkout
    order, plan = authorized(checkout)
    original = service.directory._audit
    def fail(*args):
        if args[3] == 'qday_payment_verified':
            raise RuntimeError('Simulated process failure before commit')
        return original(*args)
    monkeypatch.setattr(service.directory, '_audit', fail)
    with pytest.raises(RuntimeError):
        service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    assert service.get('buyer', order['id'])['payment_status'] == 'CAPTURE_PENDING'
    assert binding[1].products('merchant')[0].stock == 1
    monkeypatch.setattr(service.directory, '_audit', original)
    assert service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))['payment_status'] == 'PAID'


def test_all_paypal_actions_and_cleanup_reject_foreign_rail(checkout):
    service, quote, _, binding = checkout
    order, plan = authorized(checkout)
    paypal = TenantOrders(binding[2], gateway=SandboxGateway(), recipients={quote['organization_id']: 'MERCHANT12345'})
    for action in [lambda: paypal.dispatch('buyer', order['id']), lambda: paypal.capture('buyer', order['id']),
                   lambda: paypal.cancel_prepared('buyer', order['id']), lambda: paypal.reconcile('buyer', order['id']),
                   lambda: paypal.fulfill('merchant', order['id'], 'PROCESSING', 1, 'test')]:
        with pytest.raises(PermissionError): action()
    binding[-1][0] = order['expires_at']+1
    assert paypal.expire_prepared() == 0
    assert service.get('buyer', order['id'])['payment_status'] == 'CAPTURE_PENDING'


def test_corrupt_retained_receipt_even_with_matching_digest_is_rejected(checkout):
    import hashlib
    from sqlalchemy.exc import DBAPIError
    service, *_ = checkout
    order, plan = authorized(checkout)
    service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    with pytest.raises(DBAPIError):
        with service.engine.begin() as conn:
            conn.execute(text("UPDATE qday_goods_terms SET receipt_json='{}'"))
    # Exercise read validation even if an offline repair operator bypasses guards.
    with service.engine.begin() as conn:
        conn.exec_driver_sql('ALTER TABLE qday_goods_terms DISABLE TRIGGER qday_goods_terms_immutable')
        conn.execute(text("UPDATE qday_goods_terms SET receipt_json='{}', receipt_sha256=:digest"),
                     {'digest': hashlib.sha256(b'{}').hexdigest()})
        conn.exec_driver_sql('ALTER TABLE qday_goods_terms ENABLE TRIGGER qday_goods_terms_immutable')
    with pytest.raises(PaymentUnverified): service.get('buyer', order['id'])
    with pytest.raises(PaymentUnverified): service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))


def test_consent_commit_failure_never_exposes_calldata_or_retains_false_consent(checkout, monkeypatch):
    service, *_ = checkout
    order = prepare(checkout)
    def fail(*args): raise RuntimeError('Simulated commit failure')
    monkeypatch.setattr(service.directory, '_audit', fail)
    with pytest.raises(RuntimeError):
        service.authorize('buyer', SESSION, order['id'], order['consent_digest'])
    assert service.get('buyer', order['id'])['requires_buyer_consent'] is True
    assert service.get('buyer', order['id'])['payment_status'] == 'PREPARED'


def test_fresh_reorg_identity_is_rejected_without_overwriting_first_receipt(checkout):
    from copy import deepcopy
    service, *_ = checkout
    order, plan = authorized(checkout)
    service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    rpc = payment_rpc(order, plan)
    rpc.values['eth_blockNumber'] = '0x22'  # natural confirmation increase is fine
    assert service.reconcile('buyer', order['id'], TX, rpc)['payment_status'] == 'PAID'
    changed = deepcopy(rpc.values)
    for obj in [changed['eth_getTransactionByHash'], changed['eth_getTransactionReceipt'],
                *changed['eth_getTransactionReceipt']['logs']]:
        obj['blockHash'] = '0x'+'de'*32
    changed['eth_getBlockByNumber']['hash'] = '0x'+'de'*32
    with pytest.raises(PaymentUnverified, match='Canonical'):
        service.reconcile('buyer', order['id'], TX, FakeRPC(changed))
    assert service.get('buyer', order['id'])['requires_manual_review'] is True
    with pytest.raises(PermissionError, match='review'):
        service.fulfill('merchant', order['id'], 'PROCESSING', service.get('buyer', order['id'])['version'], 'Delivery')
    with service.engine.connect() as conn:
        receipt = conn.execute(text('SELECT receipt_json FROM qday_goods_terms WHERE order_id=:id'), {'id': order['id']}).scalar_one()
    assert '0x'+'de'*32 not in receipt


def test_historical_terms_remain_readable_after_stricter_policy_rotation(checkout):
    from dataclasses import replace
    service, *_ = checkout
    order, plan = authorized(checkout)
    stronger = replace(service.policy, min_confirmations=20)
    service.journal.publish_policy(stronger, expected_epoch=1)
    reopened = QDayOrders(service.reservations, service.proofs, policy=stronger, merchant_terms={})
    assert reopened.get('buyer', order['id']) == service.get('buyer', order['id'])
    with pytest.raises(PaymentUnverified):
        reopened.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))


def test_failed_conversion_rolls_back_order_and_preserves_original_hold(checkout, monkeypatch):
    service, quote, _, binding = checkout
    original = service.directory._audit
    def fail(*args): raise RuntimeError('Simulated transaction interruption')
    monkeypatch.setattr(service.directory, '_audit', fail)
    with pytest.raises(RuntimeError): prepare(checkout)
    with service.engine.connect() as conn:
        assert conn.execute(select(tenant_orders)).all() == []
        assert conn.execute(text('SELECT * FROM qday_goods_terms')).all() == []
    assert binding[2].get('buyer', quote['id'])['status'] == 'HELD'
    monkeypatch.setattr(service.directory, '_audit', original)
    assert prepare(checkout)['payment_status'] == 'PREPARED'


def test_cancel_and_consent_compete_without_releasing_dispatched_stock(checkout):
    from concurrent.futures import ThreadPoolExecutor
    service, *_ = checkout
    order = prepare(checkout)
    def run(operation):
        try:
            if operation == 'consent':
                service.authorize('buyer', SESSION, order['id'], order['consent_digest'])
            else:
                service.cancel_prepared('buyer', order['id'])
            return operation
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, ['consent', 'cancel']))
    assert len([value for value in results if value]) == 1
    assert service.get('buyer', order['id'])['payment_status'] in {'CAPTURE_PENDING', 'CANCELED'}


def test_manual_fulfillment_requires_real_paid_state_tenant_and_role(checkout):
    service, *_ = checkout
    order, plan = authorized(checkout)
    with pytest.raises(PermissionError):
        service.fulfill('merchant', order['id'], 'PROCESSING', 2, 'Manual acceptance')
    paid = service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    with pytest.raises(PermissionError):
        service.fulfill('other', order['id'], 'PROCESSING', paid['version'], 'Other tenant')
    with pytest.raises(PermissionError):
        service.fulfill('buyer', order['id'], 'PROCESSING', paid['version'], 'Buyer cannot fulfill')
    result = service.fulfill('merchant', order['id'], 'PROCESSING', paid['version'], 'Merchant accepted order')
    with pytest.raises(ValueError):
        service.fulfill('merchant', order['id'], 'READY', paid['version'], 'Stale version')
    result = service.fulfill('merchant', order['id'], 'READY', result['version'], 'Ready for delivery')
    result = service.fulfill('merchant', order['id'], 'DELIVERED', result['version'], 'Delivery recorded by merchant')
    result = service.fulfill('buyer', order['id'], 'COMPLETED', result['version'], 'Buyer confirms delivery')
    assert result['fulfillment_state'] == 'COMPLETED'


def test_deadline_crossed_during_final_proof_check_does_not_commit_consent(checkout, monkeypatch):
    service, _, _, binding = checkout
    order = prepare(checkout)
    original = service.proofs.proofs.require
    def expiring(*args, **kwargs):
        result = original(*args, **kwargs)
        binding[-1][0] = order['expires_at']
        return result
    monkeypatch.setattr(service.proofs.proofs, 'require', expiring)
    with pytest.raises(ValueError, match='expired'):
        service.authorize('buyer', SESSION, order['id'], order['consent_digest'])
    assert service.get('buyer', order['id'])['payment_status'] == 'PREPARED'
    assert service.get('buyer', order['id'])['requires_buyer_consent'] is True
    assert service.expire_prepared() == 1


@pytest.mark.parametrize('change', ['trigger', 'guard', 'when-false', 'check', 'unvalidated-check', 'foreign-key', 'unique-tx', 'nullable-review'])
def test_constructor_rejects_schema_drift_without_repairing_it(checkout, change):
    service, *_ = checkout
    with service.engine.begin() as conn:
        if change == 'trigger':
            conn.exec_driver_sql('ALTER TABLE qday_goods_terms DISABLE TRIGGER qday_goods_terms_immutable')
        elif change == 'guard':
            conn.exec_driver_sql('''CREATE OR REPLACE FUNCTION qday_goods_terms_guard() RETURNS trigger
                LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END; $$''')
        elif change == 'when-false':
            conn.exec_driver_sql('DROP TRIGGER qday_goods_terms_immutable ON qday_goods_terms')
            conn.exec_driver_sql('''CREATE TRIGGER qday_goods_terms_immutable BEFORE UPDATE OR DELETE ON qday_goods_terms
                FOR EACH ROW WHEN(FALSE) EXECUTE FUNCTION qday_goods_terms_guard()''')
        elif change in {'check', 'unvalidated-check'}:
            conn.exec_driver_sql('ALTER TABLE tenant_goods_orders DROP CONSTRAINT tenant_goods_orders_rail_check')
            definition = 'CHECK(TRUE)' if change == 'check' else _CHECKS['tenant_goods_orders_rail_check']+' NOT VALID'
            conn.exec_driver_sql('ALTER TABLE tenant_goods_orders ADD CONSTRAINT tenant_goods_orders_rail_check '+definition)
        elif change == 'foreign-key':
            conn.exec_driver_sql('ALTER TABLE qday_goods_terms DROP CONSTRAINT qday_goods_terms_order_id_fkey')
        elif change == 'nullable-review':
            conn.exec_driver_sql('ALTER TABLE qday_goods_terms ALTER COLUMN review_required DROP NOT NULL')
        else:
            conn.exec_driver_sql('ALTER TABLE qday_goods_terms DROP CONSTRAINT qday_goods_terms_tx_hash_key')
    with pytest.raises(PaymentUnverified):
        QDayOrders(service.reservations, service.proofs, policy=service.policy, merchant_terms={})
    with pytest.raises(PaymentUnverified):
        migrate_qday_orders(service.engine)


def test_sqlite_cannot_enable_optional_financial_schema(tmp_path):
    from sqlalchemy import create_engine
    engine = create_engine('sqlite:///'+str(tmp_path/'wrong.sqlite'))
    try:
        with pytest.raises(ValueError): migrate_qday_orders(engine)
    finally:
        engine.dispose()


@pytest.mark.parametrize('change', ['revoke', 'session', 'proof-expired', 'paused-policy'])
def test_first_consent_requires_fresh_original_wallet_and_active_policy(checkout, change):
    service, _, challenge, binding = checkout
    order = prepare(checkout)
    session = SESSION
    if change == 'revoke': service.proofs.proofs.revoke(challenge['id'], actor='buyer')
    elif change == 'session': session = 'ef'*32
    elif change == 'proof-expired': binding[-1][0] = challenge['expires_at']
    else: service.journal.publish_policy(service.policy, expected_epoch=1, enabled=False)
    with pytest.raises((ValueError, PaymentUnverified)):
        service.authorize('buyer', session, order['id'], order['consent_digest'])
    assert service.get('buyer', order['id'])['requires_buyer_consent'] is True


def test_optional_migration_preserves_existing_paypal_order_and_stock(binding):
    directory, catalog, reservations, _, quote, *_ = binding
    held(binding)
    paypal = TenantOrders(reservations, gateway=SandboxGateway(), recipients={quote['organization_id']: 'MERCHANT12345'})
    original = paypal.prepare('buyer', quote['id'])
    migrate_journal(directory.engine)
    migrate_qday_orders(directory.engine)
    migrate_qday_orders(directory.engine)
    assert paypal.get('buyer', original['id']) == original
    assert catalog.products('merchant')[0].stock == 1
    assert directory.published_products('pg-store')[0].stock == 0
    assert paypal.cancel_prepared('buyer', original['id'])['payment_status'] == 'CANCELED'


def test_local_dump_restore_retains_paid_order_and_prevents_second_stock_debit(checkout, tmp_path):
    import os
    import re
    import subprocess
    service, _, _, binding = checkout
    order, plan = authorized(checkout)
    paid = service.reconcile('buyer', order['id'], TX, payment_rpc(order, plan))
    url = service.engine.url
    with service.engine.connect() as conn:
        schema = conn.execute(text('SELECT current_schema()')).scalar_one()
    assert re.fullmatch('holds_test_[a-f0-9]{32}', schema)
    container = os.environ.get('QDAY_TEST_PG_CONTAINER', '')
    args = ['--host', '127.0.0.1' if container else url.host, '--port', '5432' if container else str(url.port),
            '--username', url.username, '--dbname', url.database]
    env = {**os.environ, 'PGPASSWORD': url.password}
    dump = tmp_path/'isolated-qday.sql'
    prefix = ['docker', 'exec', '--env', 'PGPASSWORD', container] if container else []
    result = subprocess.run([*prefix, 'pg_dump', *args, '--schema', schema, '--no-owner', '--no-privileges'],
                            env=env, check=True, capture_output=True, timeout=30)
    dump.write_bytes(result.stdout)
    with service.engine.begin() as conn:
        conn.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
    service.engine.dispose()
    prefix = ['docker', 'exec', '--interactive', '--env', 'PGPASSWORD', container] if container else []
    subprocess.run([*prefix, 'psql', *args, '--no-psqlrc', '--set', 'ON_ERROR_STOP=1'],
                   input=dump.read_bytes(), env=env, check=True, capture_output=True, timeout=30)
    with service.engine.connect() as conn:
        restored_checks = {row[0]: row[1] for row in conn.execute(text('''SELECT conname,pg_get_constraintdef(oid)
            FROM pg_constraint WHERE connamespace=current_schema()::regnamespace''')) if row[0] in _CHECKS}
    assert {key: _canonical_check(value) for key, value in restored_checks.items()} == {
        key: _canonical_check(value) for key, value in _CHECKS.items()}
    reopened = QDayOrders(binding[2], binding[3], policy=service.policy, merchant_terms={})
    assert reopened.get('buyer', order['id']) == paid
    assert reopened.reconcile('buyer', order['id'], TX, payment_rpc(order, plan)) == paid
    assert binding[1].products('merchant')[0].stock == 0
