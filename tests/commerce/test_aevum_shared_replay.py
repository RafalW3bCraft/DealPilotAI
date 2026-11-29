"""Same-file QDay replay boundaries; all chain observations are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3
from threading import Barrier, Event

import pytest

from integrations.aevum.bound_invoices import BoundInvoiceStore
from integrations.aevum.errors import DuplicatePayment, PaymentUnverified
from integrations.aevum.invoices import InvoiceStore
from tests.commerce.test_aevum_bound_invoices import MERCHANT, PAYER, TX, FakeRPC


def stores(path, *, bound_first=False):
    if bound_first:
        bound = BoundInvoiceStore(path, clock=lambda: 1000)
        return InvoiceStore(path), bound
    legacy = InvoiceStore(path)
    bound = BoundInvoiceStore(path, clock=lambda: 1000)
    return legacy, bound


def invoices(legacy, bound):
    return legacy.create(MERCHANT, 100), bound.create(
        merchant=MERCHANT, payer=PAYER, actor_id='buyer', amount=100)


@pytest.mark.parametrize('first', ['legacy', 'bound'])
@pytest.mark.parametrize('bound_first', [False, True])
def test_transfer_cannot_be_claimed_by_both_invoice_stores(tmp_path, first, bound_first):
    path = tmp_path / 'qday.sqlite'
    legacy, bound = stores(path, bound_first=bound_first)
    old, new = invoices(legacy, bound)
    if first == 'legacy':
        legacy.mark(old.invoice_id, 'requires_review', TX)
        with pytest.raises(DuplicatePayment):
            bound.settle(new.id, 'buyer', TX, FakeRPC())
        assert bound.get(new.id, 'buyer').status == 'pending'
    else:
        bound.settle(new.id, 'buyer', TX, FakeRPC())
        with pytest.raises(DuplicatePayment):
            legacy.mark(old.invoice_id, 'requires_review', TX)
        assert legacy.get(old.invoice_id).tx_hash is None
    restarted_legacy, restarted_bound = stores(path)
    assert restarted_legacy.get(old.invoice_id).tx_hash == legacy.get(old.invoice_id).tx_hash
    assert restarted_bound.get(new.id, 'buyer').tx_hash == bound.get(new.id, 'buyer').tx_hash


def test_competing_cross_store_claims_have_one_winner(tmp_path):
    legacy, bound = stores(tmp_path / 'qday.sqlite')
    old, new = invoices(legacy, bound)
    barrier = Barrier(2)

    def claim(kind):
        barrier.wait(timeout=10)
        try:
            if kind == 'legacy':
                return legacy.mark(old.invoice_id, 'requires_review', TX).status
            return bound.settle(new.id, 'buyer', TX, FakeRPC()).status
        except DuplicatePayment:
            return 'duplicate'

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(claim, ['legacy', 'bound'])) == ['duplicate', 'requires_review']


def test_legacy_transaction_binding_cannot_be_removed_by_old_sql(tmp_path):
    legacy, _ = stores(tmp_path / 'qday.sqlite')
    invoice = legacy.create(MERCHANT, 100)
    legacy.mark(invoice.invoice_id, 'requires_review', TX)
    with closing(sqlite3.connect(legacy.path)) as db, db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('UPDATE aevum_invoices SET tx_hash=NULL WHERE invoice_id=?', (invoice.invoice_id,))
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('DELETE FROM aevum_invoices WHERE invoice_id=?', (invoice.invoice_id,))


def test_existing_cross_store_conflict_blocks_upgrade_without_rewriting_history(tmp_path):
    path = tmp_path / 'qday.sqlite'
    legacy, bound = stores(path)
    old, new = invoices(legacy, bound)
    # Reconstruct the earlier schema's missing cross-store guards only in this
    # disposable database, then retain both conflicting historical claims.
    with closing(sqlite3.connect(path)) as db, db:
        names = db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'aevum_replay_%'").fetchall()
        for (name,) in names:
            db.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
    legacy.mark(old.invoice_id, 'requires_review', TX)
    bound.settle(new.id, 'buyer', TX, FakeRPC())
    with pytest.raises(PaymentUnverified):
        BoundInvoiceStore(path, clock=lambda: 1000)
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute('SELECT tx_hash FROM aevum_invoices WHERE invoice_id=?', (old.invoice_id,)).fetchone()[0] == TX
        assert db.execute('SELECT tx_hash FROM bound_invoices WHERE id=?', (new.id,)).fetchone()[0] == TX
        assert db.execute('SELECT count(*) FROM bound_invoice_evidence').fetchone()[0] == 1


def test_cross_store_hash_matching_is_case_insensitive(tmp_path):
    path = tmp_path / 'qday.sqlite'
    legacy, bound = stores(path)
    old, new = invoices(legacy, bound)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE aevum_invoices SET status='requires_review',tx_hash=? WHERE invoice_id=?",
                   (TX[:2] + TX[2:].upper(), old.invoice_id))
    with pytest.raises(DuplicatePayment):
        bound.settle(new.id, 'buyer', TX, FakeRPC())
    assert bound.get(new.id, 'buyer').tx_hash is None


def test_cross_store_insert_guard_also_blocks_old_writer(tmp_path):
    path = tmp_path / 'qday.sqlite'
    _legacy, bound = stores(path)
    invoice = bound.create(merchant=MERCHANT, payer=PAYER, actor_id='buyer', amount=100)
    bound.settle(invoice.id, 'buyer', TX, FakeRPC())
    with closing(sqlite3.connect(path)) as db, db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('''INSERT INTO aevum_invoices
                (invoice_id,merchant,amount_atomic,status,tx_hash) VALUES (?,?,?,?,?)''',
                ('old-writer', MERCHANT, 100, 'requires_review', TX))


def test_historical_case_duplicate_blocks_normalized_index_upgrade(tmp_path):
    path = tmp_path / 'qday.sqlite'
    legacy = InvoiceStore(path)
    first, second = legacy.create(MERCHANT, 100), legacy.create(MERCHANT, 100)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('DROP INDEX aevum_replay_aevum_invoices_hash')
        names = db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'aevum_replay_%'").fetchall()
        for (name,) in names:
            db.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
        db.execute('UPDATE aevum_invoices SET tx_hash=? WHERE invoice_id=?', (TX, first.invoice_id))
        db.execute('UPDATE aevum_invoices SET tx_hash=? WHERE invoice_id=?',
                   (TX[:2] + TX[2:].upper(), second.invoice_id))
    with pytest.raises(PaymentUnverified):
        InvoiceStore(path)
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute('SELECT count(*) FROM aevum_invoices WHERE tx_hash IS NOT NULL').fetchone()[0] == 2


@pytest.mark.parametrize('table,id_column', [('aevum_invoices', 'invoice_id'), ('bound_invoices', 'id')])
@pytest.mark.parametrize('operation', ['insert-id', 'insert-rowid', 'insert-hash', 'update-id', 'update-rowid'])
def test_old_replace_statements_cannot_delete_or_reassign_claims(tmp_path, table, id_column, operation):
    path = tmp_path / 'qday.sqlite'
    legacy, bound = stores(path)
    if table == 'aevum_invoices':
        victim, pending = legacy.create(MERCHANT, 100), legacy.create(MERCHANT, 100)
        victim_id, pending_id = victim.invoice_id, pending.invoice_id
        legacy.mark(victim_id, 'requires_review', TX)
    else:
        victim, pending = invoices(legacy, bound)[1], invoices(legacy, bound)[1]
        victim_id, pending_id = victim.id, pending.id
        bound.settle(victim_id, 'buyer', TX, FakeRPC())
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('PRAGMA recursive_triggers=OFF')
        db.row_factory = sqlite3.Row
        original = db.execute(f'SELECT rowid,* FROM {table} WHERE {id_column}=?', (victim_id,)).fetchone()
        if operation.startswith('insert'):
            values = dict(db.execute(f'SELECT rowid,* FROM {table} WHERE {id_column}=?', (pending_id,)).fetchone())
            if operation == 'insert-id':
                values.pop('rowid')
                values[id_column] = victim_id
            elif operation == 'insert-rowid':
                values['rowid'] = original['rowid']
            else:
                values.pop('rowid')
                values['tx_hash'], values['status'] = TX, 'requires_review'
            columns = ','.join(values)
            statement = f'INSERT OR REPLACE INTO {table} ({columns}) VALUES ({",".join("?" for _ in values)})'
            parameters = tuple(values.values())
        else:
            column = id_column if operation == 'update-id' else 'rowid'
            replacement = victim_id if operation == 'update-id' else original['rowid']
            statement = f'UPDATE OR REPLACE {table} SET {column}=? WHERE {id_column}=?'
            parameters = (replacement, pending_id)
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(statement, parameters)
        retained = db.execute(f'SELECT rowid,* FROM {table} WHERE {id_column}=?', (victim_id,)).fetchone()
        assert dict(retained) == dict(original)


@pytest.mark.parametrize('column,value', [('invoice_id', 'different-id'), ('merchant', PAYER),
                                         ('amount_atomic', 1), ('status', 'awaiting_payment')])
def test_old_sql_cannot_rewrite_retained_legacy_invoice_terms(tmp_path, column, value):
    legacy, _ = stores(tmp_path / 'qday.sqlite')
    invoice = legacy.create(MERCHANT, 100)
    legacy.mark(invoice.invoice_id, 'requires_review', TX)
    with closing(sqlite3.connect(legacy.path)) as db, db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(f'UPDATE aevum_invoices SET {column}=? WHERE invoice_id=?', (value, invoice.invoice_id))
    assert legacy.get(invoice.invoice_id).tx_hash == TX


@pytest.mark.parametrize('collision', ['id', 'rowid', 'hash'])
def test_old_replace_cannot_overwrite_retained_verification_evidence(tmp_path, collision):
    path = tmp_path / 'qday.sqlite'
    legacy, bound = stores(path)
    first, second = invoices(legacy, bound)[1], invoices(legacy, bound)[1]
    bound.settle(first.id, 'buyer', TX, FakeRPC())
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('PRAGMA recursive_triggers=OFF')
        db.row_factory = sqlite3.Row
        original = dict(db.execute('SELECT rowid,* FROM bound_invoice_evidence WHERE invoice_id=?',
                                   (first.id,)).fetchone())
        replacement = dict(original, evidence_json='{}', evidence_sha256='0' * 64)
        if collision != 'id':
            replacement['invoice_id'] = second.id
        if collision != 'hash':
            replacement['tx_hash'] = '0x' + 'cc' * 32
        if collision != 'rowid':
            replacement.pop('rowid')
        statement = ('INSERT OR REPLACE INTO bound_invoice_evidence (' + ','.join(replacement)
                     + ') VALUES (' + ','.join('?' for _ in replacement) + ')')
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(statement, tuple(replacement.values()))
        assert dict(db.execute('SELECT rowid,* FROM bound_invoice_evidence WHERE invoice_id=?',
                               (first.id,)).fetchone()) == original


def test_schema_install_waits_for_old_writer_and_audits_its_committed_claim(tmp_path):
    path = tmp_path / 'qday.sqlite'
    legacy, bound = stores(path)
    old, new = invoices(legacy, bound)
    bound.settle(new.id, 'buyer', TX, FakeRPC())
    with closing(sqlite3.connect(path)) as db, db:
        names = db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'aevum_replay_%'").fetchall()
        for (name,) in names:
            db.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
    entered = Event()

    def initialize():
        entered.set()
        return BoundInvoiceStore(path, clock=lambda: 1000)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with closing(sqlite3.connect(path)) as writer, writer:
            writer.execute('BEGIN IMMEDIATE')
            writer.execute("UPDATE aevum_invoices SET status='requires_review',tx_hash=? WHERE invoice_id=?",
                           (TX, old.invoice_id))
            future = pool.submit(initialize)
            assert entered.wait(timeout=5)
            writer.commit()
        with pytest.raises(PaymentUnverified):
            future.result(timeout=10)
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute('SELECT count(*) FROM bound_invoice_evidence').fetchone()[0] == 1
        assert db.execute('SELECT tx_hash FROM aevum_invoices WHERE invoice_id=?', (old.invoice_id,)).fetchone()[0] == TX


def test_initialization_does_not_commit_a_callers_existing_transaction(tmp_path):
    from integrations.aevum.replay import install_replay_guards
    with closing(sqlite3.connect(tmp_path / 'outer.sqlite')) as db, db:
        db.execute('CREATE TABLE operator_data (value TEXT)')
        db.execute("INSERT INTO operator_data VALUES ('pending')")
        with pytest.raises(PaymentUnverified):
            install_replay_guards(db)
        assert db.in_transaction
        assert db.execute('SELECT count(*) FROM operator_data').fetchone()[0] == 1
        db.rollback()
        assert db.execute('SELECT count(*) FROM operator_data').fetchone()[0] == 0
