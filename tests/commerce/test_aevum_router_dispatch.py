"""Local reservation tests; no on-chain transaction or provider calls."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from integrations.aevum.bound_invoices import BoundInvoiceStore
from integrations.aevum.errors import PaymentUnverified
from integrations.aevum.invoices import InvoiceStore
from integrations.aevum.invoice_protocol import RouterPolicy
from integrations.aevum.router_dispatch import RouterDispatchReservations
from tests.commerce.test_aevum_bound_invoices import FakeRPC, MERCHANT, PAYER, TX


@pytest.fixture
def context(tmp_path):
    path = tmp_path / 'qday.sqlite'
    InvoiceStore(path)
    bound = BoundInvoiceStore(str(path), clock=lambda: 1000)
    invoice = bound.create(merchant=MERCHANT, payer=PAYER, actor_id='buyer', amount=100)
    policy = RouterPolicy('0x' + '44' * 20, 'aa' * 32, 'bb' * 32, 12)
    return bound, invoice, policy


def test_reservation_survives_restart_and_prevents_bound_direct_payment(context):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    plan = reservations.reserve(invoice.id, 'buyer', policy)
    restarted = RouterDispatchReservations(BoundInvoiceStore(store.path, clock=lambda: 1000))
    assert restarted.reserve(invoice.id, 'buyer', policy) == plan
    assert restarted.inspect(invoice.id, 'buyer')['settlement_journaled'] is False
    rpc = FakeRPC()
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, 'buyer', TX, rpc)
    assert rpc.calls == []
    assert store.get(invoice.id, 'buyer').status == 'pending'


def test_committed_reservation_survives_abrupt_process_exit(context):
    store, invoice, policy = context
    # Exit without returning calldata to model an interrupted response after
    # commit. A fresh process/connection must retain the ambiguous reservation.
    program = '''
import os, sys
from integrations.aevum.bound_invoices import BoundInvoiceStore
from integrations.aevum.invoice_protocol import RouterPolicy
from integrations.aevum.router_dispatch import RouterDispatchReservations
store = BoundInvoiceStore(sys.argv[1], clock=lambda: 1000)
policy = RouterPolicy('0x' + '44' * 20, 'aa' * 32, 'bb' * 32, 12)
RouterDispatchReservations(store).reserve(sys.argv[2], 'buyer', policy)
os._exit(0)
'''
    result = subprocess.run(
        [sys.executable, '-c', program, store.path, invoice.id],
        cwd=Path(__file__).resolve().parents[2],
        env={**os.environ, 'PYTHON_DOTENV_DISABLED': '1'},
        capture_output=True, check=True, timeout=15,
    )
    assert result.stdout == b''
    restarted = RouterDispatchReservations(BoundInvoiceStore(store.path, clock=lambda: 1000))
    assert restarted.inspect(invoice.id, 'buyer')['state'] == 'reserved'
    assert restarted.reserve(invoice.id, 'buyer', policy)['commitment'] == restarted.inspect(
        invoice.id, 'buyer')['commitment']
    with pytest.raises(PaymentUnverified):
        restarted.reserve(invoice.id, 'buyer', replace(policy, router='0x' + '55' * 20))


@pytest.mark.parametrize('change', [
    {'router': '0x' + '55' * 20}, {'runtime_sha256': 'cc' * 32},
    {'token_runtime_sha256': 'dd' * 32}, {'min_confirmations': 13},
])
def test_changed_policy_cannot_issue_second_plan(context, change):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    plan = reservations.reserve(invoice.id, 'buyer', policy)
    with pytest.raises(PaymentUnverified):
        reservations.reserve(invoice.id, 'buyer', replace(policy, **change))
    assert reservations.reserve(invoice.id, 'buyer', policy) == plan


def test_unauthorized_attempt_rolls_back_and_leaves_no_schema(context):
    store, invoice, policy = context
    with pytest.raises(PaymentUnverified):
        RouterDispatchReservations(store).reserve(invoice.id, 'other', policy)
    with closing(store._connect()) as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='aevum_router_reservations'").fetchone()


@pytest.mark.parametrize('actor', [None, '', ' ', '\t', '\n', '\r\n', '\u2003'])
def test_blank_actor_never_reads_or_prepares_a_reservation(context, actor):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    for operation in (
        lambda: reservations.reserve(invoice.id, actor, policy),
        lambda: reservations.inspect(invoice.id, actor),
    ):
        with pytest.raises(PaymentUnverified, match='nonblank actor'):
            operation()


def test_historical_tab_actor_cannot_receive_calldata(context):
    store, invoice, policy = context
    # SQLite trim() does not strip tabs. A historical writer can therefore have
    # inserted this row despite the original CHECK, unlike modern create().
    with closing(store._connect()) as db:
        db.execute('''INSERT INTO bound_invoices
            SELECT ?,merchant,payer,?,amount,chain,created_at,expires_at,status,tx_hash
            FROM bound_invoices WHERE id=?''', ('old-blank-actor', '\t', invoice.id))
    reservations = RouterDispatchReservations(store)
    with pytest.raises(PaymentUnverified, match='nonblank actor'):
        reservations.reserve('old-blank-actor', '\t', policy)
    assert store.get(invoice.id, 'buyer').status == 'pending'


def test_concurrent_competing_policies_have_one_winner(context):
    store, invoice, policy = context
    other = replace(policy, router='0x' + '55' * 20)
    def attempt(item):
        try:
            return RouterDispatchReservations(store).reserve(invoice.id, 'buyer', item)['payment']['to']
        except PaymentUnverified:
            return 'conflict'
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [policy, other]))
    assert results.count('conflict') == 1
    assert next(value for value in results if value != 'conflict') in (policy.router, other.router)


def test_concurrent_identical_requests_return_same_plan(context):
    store, invoice, policy = context
    with ThreadPoolExecutor(max_workers=2) as pool:
        plans = list(pool.map(lambda _: RouterDispatchReservations(store).reserve(
            invoice.id, 'buyer', policy), range(2)))
    assert plans[0] == plans[1]
    with closing(store._connect()) as db:
        assert db.execute('SELECT COUNT(*) FROM aevum_router_reservations').fetchone()[0] == 1


def test_concurrent_direct_observation_and_reservation_are_exclusive(context):
    store, invoice, policy = context
    def reserve():
        try:
            RouterDispatchReservations(store).reserve(invoice.id, 'buyer', policy)
            return 'reserved'
        except PaymentUnverified:
            return 'blocked'
    def observe():
        try:
            return store.settle(invoice.id, 'buyer', TX, FakeRPC()).status
        except PaymentUnverified:
            return 'blocked'
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = (pool.submit(reserve), pool.submit(observe))
        outcomes = [item.result() for item in result]
    assert outcomes in (['reserved', 'blocked'], ['blocked', 'requires_review'])


def test_expiry_never_releases_reservation(context):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    reservations.reserve(invoice.id, 'buyer', policy)
    expired = RouterDispatchReservations(BoundInvoiceStore(store.path, clock=lambda: invoice.expires_at + 1))
    with pytest.raises(PaymentUnverified):
        expired.reserve(invoice.id, 'buyer', policy)
    assert expired.inspect(invoice.id, 'buyer')['state'] == 'reserved'


def test_policy_below_store_floor_never_reserves(context):
    store, invoice, policy = context
    with pytest.raises(PaymentUnverified, match='confirmation floor'):
        RouterDispatchReservations(store).reserve(invoice.id, 'buyer', replace(policy, min_confirmations=1))
    with closing(store._connect()) as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='aevum_router_reservations'").fetchone()


def test_increased_confirmation_floor_blocks_retry_without_releasing_lock(context):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    original = reservations.reserve(invoice.id, 'buyer', policy)
    store.min_confirmations = 24
    with pytest.raises(PaymentUnverified, match='confirmation floor'):
        reservations.reserve(invoice.id, 'buyer', policy)
    stricter = RouterDispatchReservations(BoundInvoiceStore(store.path, clock=lambda: 1000, min_confirmations=24))
    for _ in range(2):
        with pytest.raises(PaymentUnverified, match='confirmation floor'):
            stricter.reserve(invoice.id, 'buyer', policy)
    with pytest.raises(PaymentUnverified, match='conflicts'):
        stricter.reserve(invoice.id, 'buyer', replace(policy, min_confirmations=24))
    retained = stricter.inspect(invoice.id, 'buyer')
    assert retained['policy']['min_confirmations'] == 12
    assert retained['commitment'] == original['commitment']
    assert retained['state'] == 'reserved'
    store.min_confirmations = 12
    assert reservations.reserve(invoice.id, 'buyer', policy) == original


def test_existing_payment_and_legacy_collision_fail_closed(context):
    store, invoice, policy = context
    store.settle(invoice.id, 'buyer', TX, FakeRPC())
    with pytest.raises(PaymentUnverified):
        RouterDispatchReservations(store).reserve(invoice.id, 'buyer', policy)
    other = store.create(merchant=MERCHANT, payer=PAYER, actor_id='buyer', amount=100)
    with closing(store._connect()) as db:
        db.execute('INSERT INTO aevum_invoices VALUES (?,?,?,?,NULL)', (other.id, MERCHANT, 100, 'awaiting_payment'))
    with pytest.raises(PaymentUnverified):
        RouterDispatchReservations(store).reserve(other.id, 'buyer', policy)


def test_database_guards_block_old_writers_and_replace(context):
    store, invoice, policy = context
    RouterDispatchReservations(store).reserve(invoice.id, 'buyer', policy)
    with closing(store._connect()) as db:
        row = db.execute('SELECT rowid,* FROM bound_invoices WHERE id=?', (invoice.id,)).fetchone()
        for sql, args in [
            ('UPDATE bound_invoices SET status=?,tx_hash=? WHERE id=?', ('requires_review', TX, invoice.id)),
            ('DELETE FROM bound_invoices WHERE id=?', (invoice.id,)),
            ('INSERT OR REPLACE INTO aevum_invoices VALUES (?,?,?,?,?)', (invoice.id, MERCHANT, 100, 'requires_review', TX)),
            ('INSERT OR REPLACE INTO bound_invoices (rowid,id,merchant,payer,actor,amount,chain,created_at,expires_at,status,tx_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
             (row['rowid'], 'different', row['merchant'], row['payer'], row['actor'], row['amount'], row['chain'], row['created_at'], row['expires_at'], 'pending', None)),
            ('DELETE FROM aevum_router_reservations WHERE invoice_id=?', (invoice.id,)),
            ('UPDATE aevum_router_reservations SET actor=? WHERE invoice_id=?', ('other', invoice.id)),
            ('INSERT OR REPLACE INTO aevum_router_reservations SELECT * FROM aevum_router_reservations WHERE invoice_id=?', (invoice.id,)),
        ]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(sql, args)
    assert store.get(invoice.id, 'buyer').status == 'pending'


def test_missing_legacy_or_incompatible_schema_fails_without_plan(tmp_path):
    store = BoundInvoiceStore(str(tmp_path / 'qday.sqlite'), clock=lambda: 1000)
    invoice = store.create(merchant=MERCHANT, payer=PAYER, actor_id='buyer', amount=100)
    policy = RouterPolicy('0x' + '44' * 20, 'aa' * 32, 'bb' * 32)
    with pytest.raises(PaymentUnverified):
        RouterDispatchReservations(store).reserve(invoice.id, 'buyer', policy)
    InvoiceStore(store.path)
    with closing(store._connect()) as db:
        db.execute('CREATE TABLE aevum_router_reservations (invoice_id TEXT)')
    with pytest.raises(PaymentUnverified):
        RouterDispatchReservations(store).reserve(invoice.id, 'buyer', policy)


def test_missing_guard_and_wrong_actor_cannot_read_or_repeat(context):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    reservations.reserve(invoice.id, 'buyer', policy)
    with pytest.raises(PaymentUnverified):
        reservations.inspect(invoice.id, 'other')
    with closing(store._connect()) as db:
        db.execute('DROP TRIGGER aevum_router_guard_bound_invoices_update')
    with pytest.raises(PaymentUnverified):
        reservations.reserve(invoice.id, 'buyer', policy)
    with pytest.raises(PaymentUnverified):
        reservations.inspect(invoice.id, 'buyer')


def test_same_column_schema_without_identity_primary_key_is_rejected(tmp_path):
    path = tmp_path / 'bad.sqlite'
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('''CREATE TABLE bound_invoices (
            id TEXT, merchant TEXT, payer TEXT, actor TEXT, amount TEXT,
            chain INTEGER, created_at INTEGER, expires_at INTEGER, status TEXT, tx_hash TEXT)''')
        row = ('duplicate', MERCHANT, PAYER, 'buyer', '100', 44005, 1000, 1100, 'pending', None)
        db.executemany('INSERT INTO bound_invoices VALUES (?,?,?,?,?,?,?,?,?,?)', [row, row])
    InvoiceStore(path)
    store = BoundInvoiceStore(str(path), clock=lambda: 1000)
    policy = RouterPolicy('0x' + '44' * 20, 'aa' * 32, 'bb' * 32)
    with pytest.raises(PaymentUnverified):
        RouterDispatchReservations(store).reserve('duplicate', 'buyer', policy)


def test_historical_null_identity_blocks_reservation(context):
    store, invoice, policy = context
    with closing(store._connect()) as db:
        db.execute('INSERT INTO aevum_invoices VALUES (NULL,?,?,?,NULL)', (MERCHANT, 1, 'awaiting_payment'))
    with pytest.raises(PaymentUnverified, match='identifiers'):
        RouterDispatchReservations(store).reserve(invoice.id, 'buyer', policy)


@pytest.mark.parametrize('column,value', [
    ('policy_json', '{'), ('policy_json', '{}'), ('policy_json', '[]'),
    ('plan_json', '{}'), ('plan_json', '{'), ('actor', 'different'),
])
def test_corrupt_retained_reservation_cannot_be_inspected(context, column, value):
    store, invoice, policy = context
    reservations = RouterDispatchReservations(store)
    reservations.reserve(invoice.id, 'buyer', policy)
    with closing(store._connect()) as db:
        trigger = db.execute("SELECT sql FROM sqlite_master WHERE name='aevum_router_reservation_no_update'").fetchone()[0]
        db.execute('DROP TRIGGER aevum_router_reservation_no_update')
        db.execute(f'UPDATE aevum_router_reservations SET {column}=? WHERE invoice_id=?', (value, invoice.id))
        db.execute(trigger)
    with pytest.raises(PaymentUnverified):
        reservations.inspect(invoice.id, 'buyer')
