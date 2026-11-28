"""Actual isolated PostgreSQL transactions; chain/provider evidence is synthetic."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

from integrations.aevum.bound_invoices import Invoice
from integrations.aevum.errors import DuplicatePayment, PaymentUnverified
from integrations.aevum.invoice_protocol import RouterPolicy
from integrations.aevum.journal import AevumJournal, migrate_journal
from tests.commerce.test_aevum_bound_invoices import (
    BLOCK, MERCHANT, OTHER, OTHER_BLOCK, PAYER, TX, FakeRPC,
)
from tests.commerce.test_aevum_invoice_protocol import CODE_HASH, ROUTER, observation


@pytest.fixture
def pg_engine():
    raw = os.environ.get('TEST_POSTGRES_URL', '')
    if not raw:
        pytest.skip('TEST_POSTGRES_URL required for genuine local PostgreSQL checks')
    url = make_url(raw)
    if url.get_backend_name() != 'postgresql' or url.database != 'dealpilot_test':
        pytest.fail('Only expendable dealpilot_test PostgreSQL is permitted')
    schema = 'qday_journal_test_' + uuid4().hex
    admin = create_engine(url, hide_parameters=True)
    engine = create_engine(url.update_query_dict({'options': '-csearch_path=' + schema}), hide_parameters=True)
    with admin.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA {schema}')
    try:
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
        admin.dispose()


@pytest.fixture
def journal(pg_engine):
    migrate_journal(pg_engine)
    return AevumJournal(pg_engine, clock=lambda: 1000)


def terms(number='invoice-one'):
    return Invoice(number, MERCHANT, PAYER, 'buyer', 100, 44005, 1000, 1100, 'pending', None)


def policy():
    return RouterPolicy(ROUTER, CODE_HASH, CODE_HASH, 12)


def issued(journal):
    assert journal.publish_policy(policy(), expected_epoch=0) == 1
    invoice = terms()
    journal.create_invoice(invoice, business_reference='commerce/order-one', expected_epoch=1)
    return invoice


def test_explicit_migration_is_repeatable_and_constructor_never_migrates(pg_engine):
    with pytest.raises((RuntimeError, PaymentUnverified)):
        AevumJournal(pg_engine)
    migrate_journal(pg_engine)
    migrate_journal(pg_engine)
    journal = AevumJournal(pg_engine, clock=lambda: 1000)
    assert journal.publish_policy(policy(), expected_epoch=0) == 1


def test_sqlite_is_not_a_hosted_journal_fallback(tmp_path):
    engine = create_engine('sqlite:///' + str(tmp_path / 'wrong.sqlite'))
    try:
        with pytest.raises((ValueError, RuntimeError)):
            migrate_journal(engine)
        with pytest.raises((ValueError, RuntimeError)):
            AevumJournal(engine)
    finally:
        engine.dispose()


def test_canonical_plan_persists_and_reopens_with_actor_isolation(journal):
    invoice = issued(journal)
    original = journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    reopened = AevumJournal(journal.engine, clock=lambda: 1000)
    assert reopened.reserve(invoice.id, 'buyer', expected_epoch=1) == original
    metadata = reopened.inspect(invoice.id, 'buyer')
    assert metadata['business_reference'] == 'commerce/order-one'
    assert metadata['policy_epoch'] == 1
    assert metadata['state'] == 'reserved'
    assert metadata['fresh_chain_check'] is False
    assert metadata['settlement_journaled'] is False
    for actor in ['other', '', ' ', '\t', None]:
        with pytest.raises(PaymentUnverified):
            reopened.reserve(invoice.id, actor, expected_epoch=1)
        with pytest.raises(PaymentUnverified):
            reopened.inspect(invoice.id, actor)


def test_business_reference_prevents_second_server_invoice(journal):
    invoice = issued(journal)
    journal.create_invoice(invoice, business_reference='commerce/order-one', expected_epoch=1)
    for alternative, reference in [
        (replace(invoice, id='alternate'), 'commerce/order-one'),
        (replace(invoice, amount=101), 'commerce/order-one'),
        (invoice, 'commerce/order-two'),
    ]:
        with pytest.raises(PaymentUnverified):
            journal.create_invoice(alternative, business_reference=reference, expected_epoch=1)
    assert journal.reserve(invoice.id, 'buyer', expected_epoch=1)['amount_atomic'] == '100'


@pytest.mark.parametrize('change', [
    {'status': 'paid'}, {'status': 'requires_review'}, {'historical_status': 'paid'},
    {'tx_hash': TX}, {'actor': '\t'}, {'actor': ''}, {'amount': True}, {'chain': 1},
    {'expires_at': 999}, {'payer': MERCHANT},
])
def test_unpayable_or_invalid_history_never_enters_journal(journal, change):
    journal.publish_policy(policy(), expected_epoch=0)
    with pytest.raises((ValueError, PaymentUnverified)):
        journal.create_invoice(replace(terms(), **change), business_reference='order-one', expected_epoch=1)


def test_global_policy_epoch_fences_stale_and_restarted_workers(journal):
    invoice = issued(journal)
    plan = journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    stale = AevumJournal(journal.engine, clock=lambda: 1000)
    assert journal.publish_policy(replace(policy(), min_confirmations=24), expected_epoch=1) == 2
    for current in [journal, stale, AevumJournal(journal.engine, clock=lambda: 1000)]:
        with pytest.raises(PaymentUnverified):
            current.reserve(invoice.id, 'buyer', expected_epoch=1)
        with pytest.raises(PaymentUnverified):
            current.reserve(invoice.id, 'buyer', expected_epoch=2)
        assert current.inspect(invoice.id, 'buyer')['policy_epoch'] == 1
    assert plan['requires_buyer_approval'] is True
    with pytest.raises(PaymentUnverified):
        journal.publish_policy(policy(), expected_epoch=2)


def test_pause_is_versioned_and_does_not_release_existing_plan(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    assert journal.publish_policy(policy(), expected_epoch=1, enabled=False) == 2
    with pytest.raises(PaymentUnverified):
        journal.reserve(invoice.id, 'buyer', expected_epoch=2)
    assert journal.inspect(invoice.id, 'buyer')['state'] == 'reserved'
    assert journal.publish_policy(policy(), expected_epoch=2, enabled=True) == 3
    with pytest.raises(PaymentUnverified):
        journal.reserve(invoice.id, 'buyer', expected_epoch=3)


def test_expiry_retains_plan_without_new_calldata(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    expired = AevumJournal(journal.engine, clock=lambda: 1101)
    with pytest.raises(PaymentUnverified):
        expired.reserve(invoice.id, 'buyer', expected_epoch=1)
    assert expired.inspect(invoice.id, 'buyer')['state'] == 'reserved'


def test_concurrent_identical_reservations_are_idempotent(journal):
    invoice = issued(journal)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: journal.reserve(invoice.id, 'buyer', expected_epoch=1), range(4)))
    assert all(plan == results[0] for plan in results)
    with journal.engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM aevum_journal_reservation')).scalar_one() == 1


def test_concurrent_policy_updates_have_exactly_one_cas_winner(journal):
    issued(journal)
    def publish(router):
        try:
            return journal.publish_policy(replace(policy(), router=router), expected_epoch=1)
        except PaymentUnverified:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(publish, [OTHER, '0x' + '55' * 20]))
    assert results.count(2) == 1 and results.count(None) == 1


def test_verified_observation_is_journaled_but_never_paid(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    rpc = FakeRPC(observation(invoice, policy()))
    result = journal.observe(invoice.id, 'buyer', TX, rpc)
    assert result['status'] == 'verified_observation'
    assert result['observation_journaled'] is True and result['settlement_journaled'] is False
    reopened = AevumJournal(journal.engine, clock=lambda: 5000)
    repeated = reopened.observe(invoice.id, 'buyer', TX, FakeRPC(observation(invoice, policy())))
    assert repeated['block_hash'] == result['block_hash'] == BLOCK
    with pytest.raises(PaymentUnverified):
        reopened.reserve(invoice.id, 'buyer', expected_epoch=1)


def test_observation_requires_original_actor_and_dispatch_before_rpc(journal):
    invoice = issued(journal)
    for actor in ['buyer', 'other']:
        rpc = FakeRPC({})
        with pytest.raises(PaymentUnverified):
            journal.observe(invoice.id, actor, TX, rpc)
        assert rpc.calls == []


def test_policy_change_during_rpc_retains_evidence_for_review(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    class ChangingRPC(FakeRPC):
        changed = False
        def call(self, method, params):
            if not self.changed:
                self.changed = True
                journal.publish_policy(policy(), expected_epoch=1, enabled=False)
            return super().call(method, params)
    result = journal.observe(invoice.id, 'buyer', TX, ChangingRPC(observation(invoice, policy())))
    assert result['status'] == 'requires_review'
    assert result['observation_journaled'] is True and result['settlement_journaled'] is False


def test_reorg_does_not_replace_first_observation(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    journal.observe(invoice.id, 'buyer', TX, FakeRPC(observation(invoice, policy())))
    changed = observation(invoice, policy())
    changed['eth_getTransactionReceipt']['blockHash'] = OTHER_BLOCK
    changed['eth_getTransactionByHash']['blockHash'] = OTHER_BLOCK
    changed['eth_getBlockByNumber']['hash'] = OTHER_BLOCK
    for log in changed['eth_getTransactionReceipt']['logs']:
        log['blockHash'] = OTHER_BLOCK
    with pytest.raises(PaymentUnverified):
        journal.observe(invoice.id, 'buyer', TX, FakeRPC(changed))
    with journal.engine.connect() as connection:
        assert connection.execute(text('SELECT block_hash FROM aevum_journal_observation')).scalar_one() == BLOCK
    # Inspection checks retained history, never attests current chain finality.
    assert journal.inspect(invoice.id, 'buyer')['fresh_chain_check'] is False


def test_concurrent_observation_keeps_one_immutable_receipt(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda _: journal.observe(invoice.id, 'buyer', TX,
            FakeRPC(observation(invoice, policy()))), range(3)))
    assert all(item['observation_journaled'] and not item['settlement_journaled'] for item in results)
    with journal.engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM aevum_journal_observation')).scalar_one() == 1


def test_invalid_receipt_does_not_create_evidence(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    data = deepcopy(observation(invoice, policy()))
    data['eth_getTransactionReceipt']['status'] = '0x0'
    with pytest.raises(PaymentUnverified):
        journal.observe(invoice.id, 'buyer', TX, FakeRPC(data))
    with journal.engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM aevum_journal_observation')).scalar_one() == 0


def test_database_history_rejects_update_delete_and_truncate(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    journal.observe(invoice.id, 'buyer', TX, FakeRPC(observation(invoice, policy())))
    for table, column in [('aevum_journal_policy', 'epoch'), ('aevum_journal_invoice', 'invoice_id'),
            ('aevum_journal_reservation', 'invoice_id'), ('aevum_journal_observation', 'invoice_id')]:
        for sql in [f'UPDATE {table} SET {column}={column}', f'DELETE FROM {table}', f'TRUNCATE {table} CASCADE']:
            with pytest.raises(DBAPIError):
                with journal.engine.begin() as connection:
                    connection.execute(text(sql))


def test_bad_migration_checksum_is_not_repaired_silently(journal):
    with pytest.raises(DBAPIError):
        with journal.engine.begin() as connection:
            connection.execute(text("UPDATE aevum_journal_migration SET checksum='invalid'"))
    # Simulate privileged corruption only inside this test's disposable schema.
    # The application must never disable a financial history guard itself.
    with journal.engine.begin() as connection:
        connection.execute(text('ALTER TABLE aevum_journal_migration DISABLE TRIGGER aevum_journal_migration_immutable'))
        connection.execute(text("UPDATE aevum_journal_migration SET checksum='invalid'"))
        connection.execute(text('ALTER TABLE aevum_journal_migration ENABLE TRIGGER aevum_journal_migration_immutable'))
    for operation in [lambda: AevumJournal(journal.engine), lambda: migrate_journal(journal.engine)]:
        with pytest.raises((RuntimeError, PaymentUnverified)):
            operation()


@pytest.mark.parametrize('state', ['DISABLE', 'ENABLE REPLICA'])
def test_missing_or_inactive_guard_fails_closed(journal, state):
    invoice = issued(journal)
    with journal.engine.begin() as connection:
        connection.exec_driver_sql(f'ALTER TABLE aevum_journal_invoice {state} TRIGGER aevum_journal_invoice_immutable')
    for operation in [
        lambda: AevumJournal(journal.engine),
        lambda: migrate_journal(journal.engine),
        lambda: journal.reserve(invoice.id, 'buyer', expected_epoch=1),
    ]:
        with pytest.raises(PaymentUnverified):
            operation()


def test_partial_schema_is_rejected_without_repair(pg_engine):
    with pg_engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE aevum_journal_invoice (invoice_id TEXT)')
    with pytest.raises(PaymentUnverified):
        migrate_journal(pg_engine)
    with pg_engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_schema=current_schema()")).scalar_one() == 1


def test_concurrent_business_reference_claim_has_one_winner(journal):
    journal.publish_policy(policy(), expected_epoch=0)
    def claim(number):
        try:
            journal.create_invoice(terms(number), business_reference='commerce/order-one', expected_epoch=1)
            return number
        except PaymentUnverified:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, ['first', 'second']))
    assert results.count(None) == 1
    with journal.engine.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM aevum_journal_invoice')).scalar_one() == 1


def test_same_block_changed_transaction_evidence_does_not_replace_receipt(journal):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    journal.observe(invoice.id, 'buyer', TX, FakeRPC(observation(invoice, policy())))
    changed = observation(invoice, policy())
    # Still satisfies payment fields, but is not the originally retained receipt.
    changed['eth_getTransactionReceipt']['gasUsed'] = '0xffff'
    with pytest.raises(PaymentUnverified):
        journal.observe(invoice.id, 'buyer', TX, FakeRPC(changed))
    with journal.engine.connect() as connection:
        evidence = connection.execute(text('SELECT evidence_json FROM aevum_journal_observation')).scalar_one()
        assert 'gasUsed' not in evidence


def test_one_transaction_cannot_be_observed_for_two_invoices(journal):
    first = issued(journal)
    second = terms('invoice-two')
    journal.create_invoice(second, business_reference='commerce/order-two', expected_epoch=1)
    for invoice in [first, second]:
        journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    journal.observe(first.id, 'buyer', TX, FakeRPC(observation(first, policy())))
    # Even a faulty node presenting a different valid-looking payload for the
    # same hash cannot defeat the journal's chain/transaction unique constraint.
    with pytest.raises(DuplicatePayment):
        journal.observe(second.id, 'buyer', TX, FakeRPC(observation(second, policy())))
    with journal.engine.connect() as connection:
        assert connection.execute(text('SELECT invoice_id FROM aevum_journal_observation')).scalar_one() == first.id


def test_committed_plan_survives_abrupt_worker_exit_and_policy_fence(journal):
    invoice = issued(journal)
    program = '''
import os
from sqlalchemy import create_engine
from integrations.aevum.journal import AevumJournal
engine = create_engine(os.environ['JOURNAL_TEST_URL'], hide_parameters=True)
AevumJournal(engine, clock=lambda: 1000).reserve('invoice-one', 'buyer', expected_epoch=1)
os._exit(0)
'''
    result = subprocess.run(
        [sys.executable, '-c', program], cwd=Path(__file__).resolve().parents[2],
        env={**os.environ, 'PYTHON_DOTENV_DISABLED': '1',
             'JOURNAL_TEST_URL': journal.engine.url.render_as_string(hide_password=False)},
        capture_output=True, check=True, timeout=20,
    )
    assert result.stdout == b''
    restarted = AevumJournal(journal.engine, clock=lambda: 1000)
    original = restarted.reserve(invoice.id, 'buyer', expected_epoch=1)
    assert restarted.inspect(invoice.id, 'buyer')['commitment'] == original['commitment']
    journal.publish_policy(policy(), expected_epoch=1, enabled=False)
    with pytest.raises(PaymentUnverified):
        restarted.reserve(invoice.id, 'buyer', expected_epoch=1)
    assert restarted.inspect(invoice.id, 'buyer')['requires_review'] is True


def test_concurrent_first_migration_has_one_consistent_schema(pg_engine):
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: migrate_journal(pg_engine), range(2)))
    journal = AevumJournal(pg_engine)
    assert journal.publish_policy(policy(), expected_epoch=0) == 1


@pytest.mark.parametrize('change', ['empty_proof', 'wrong_invoice', 'wrong_row_transaction'])
def test_inspection_rejects_corrupt_evidence_even_with_matching_digest(journal, change):
    invoice = issued(journal)
    journal.reserve(invoice.id, 'buyer', expected_epoch=1)
    journal.observe(invoice.id, 'buyer', TX, FakeRPC(observation(invoice, policy())))
    # Model an existing corrupted database, never an application write path.
    with journal.engine.begin() as connection:
        evidence = json.loads(connection.execute(text('SELECT evidence_json FROM aevum_journal_observation')).scalar_one())
        if change == 'empty_proof':
            evidence = {}
        elif change == 'wrong_invoice':
            evidence['invoice_id'] = 'unrelated'
        canonical = json.dumps(evidence, sort_keys=True, separators=(',', ':'), allow_nan=False)
        connection.execute(text('ALTER TABLE aevum_journal_observation DISABLE TRIGGER aevum_journal_observation_immutable'))
        connection.execute(text('UPDATE aevum_journal_observation SET evidence_json=:proof,evidence_sha256=:digest'),
                           {'proof': canonical, 'digest': hashlib.sha256(canonical.encode()).hexdigest()})
        if change == 'wrong_row_transaction':
            connection.execute(text('UPDATE aevum_journal_observation SET tx_hash=:tx'), {'tx': '0x' + 'ee' * 32})
        connection.execute(text('ALTER TABLE aevum_journal_observation ENABLE TRIGGER aevum_journal_observation_immutable'))
    with pytest.raises(PaymentUnverified):
        journal.inspect(invoice.id, 'buyer')
    with pytest.raises(PaymentUnverified):
        journal.observe(invoice.id, 'buyer', TX, FakeRPC(observation(invoice, policy())))


def test_lost_transaction_unique_constraint_is_schema_drift(journal):
    issued(journal)
    with journal.engine.begin() as connection:
        connection.execute(text('ALTER TABLE aevum_journal_observation DROP CONSTRAINT aevum_journal_observation_chain_id_tx_hash_key'))
    for operation in [lambda: AevumJournal(journal.engine), lambda: migrate_journal(journal.engine)]:
        with pytest.raises(PaymentUnverified):
            operation()


def test_same_name_noop_trigger_function_is_schema_drift(journal):
    invoice = issued(journal)
    with journal.engine.begin() as connection:
        connection.exec_driver_sql('''CREATE OR REPLACE FUNCTION aevum_journal_reject_mutation()
            RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NULL; END $$''')
    for operation in [lambda: AevumJournal(journal.engine), lambda: migrate_journal(journal.engine),
                      lambda: journal.reserve(invoice.id, 'buyer', expected_epoch=1)]:
        with pytest.raises(PaymentUnverified):
            operation()


@pytest.mark.parametrize('guard', ['WHEN (false)', "ARGS"])
def test_conditional_or_argument_bearing_history_guard_is_schema_drift(journal, guard):
    invoice = issued(journal)
    with journal.engine.begin() as connection:
        connection.exec_driver_sql('DROP TRIGGER aevum_journal_invoice_immutable ON aevum_journal_invoice')
        when = guard if guard != 'ARGS' else ''
        args = "'unexpected'" if guard == 'ARGS' else ''
        connection.exec_driver_sql(f'''CREATE TRIGGER aevum_journal_invoice_immutable
            BEFORE UPDATE OR DELETE OR TRUNCATE ON aevum_journal_invoice
            FOR EACH STATEMENT {when} EXECUTE FUNCTION aevum_journal_reject_mutation({args})''')
    for operation in [lambda: AevumJournal(journal.engine), lambda: migrate_journal(journal.engine),
                      lambda: journal.reserve(invoice.id, 'buyer', expected_epoch=1)]:
        with pytest.raises(PaymentUnverified):
            operation()
