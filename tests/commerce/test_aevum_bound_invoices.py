from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import sqlite3
from threading import Barrier

import pytest

from integrations.aevum.bound_invoices import BoundInvoiceStore
from integrations.aevum.config import AEVUM_CHAIN_HEX, TRANSFER_TOPIC, TUSD8
from integrations.aevum.errors import (
    ChainMismatch, DuplicatePayment, InvoiceNotFound, PaymentUnverified,
)

PAYER = "0x" + "11" * 20
MERCHANT = "0x" + "22" * 20
OTHER = "0x" + "33" * 20
TX = "0x" + "aa" * 32
SECOND_TX = "0x" + "cc" * 32
BLOCK = "0x" + "bb" * 32
OTHER_BLOCK = "0x" + "dd" * 32


def topic(address):
    return "0x" + "0" * 24 + address[2:]


def evidence(tx_hash=TX, amount=100):
    return {
        "eth_chainId": AEVUM_CHAIN_HEX,
        "eth_getTransactionReceipt": {
            "transactionHash": tx_hash, "status": "0x1",
            "blockHash": BLOCK, "blockNumber": "0x7", "transactionIndex": "0x0",
            "logs": [{
                "address": TUSD8,
                "topics": [TRANSFER_TOPIC, topic(PAYER), topic(MERCHANT)],
                "data": "0x" + format(amount, "064x"),
                "blockHash": BLOCK, "blockNumber": "0x7",
                "transactionHash": tx_hash, "transactionIndex": "0x0",
                "logIndex": "0x0", "removed": False,
            }],
        },
        "eth_getTransactionByHash": {
            "hash": tx_hash, "from": PAYER, "to": TUSD8,
            "blockHash": BLOCK, "blockNumber": "0x7", "transactionIndex": "0x0",
        },
        "eth_getBlockByNumber": {
            "hash": BLOCK, "number": "0x7", "timestamp": hex(1001),
            "transactions": [tx_hash],
        },
        "eth_blockNumber": "0x12",
    }


class FakeRPC:
    def __init__(self, values=None, barrier=None):
        self.values = evidence() if values is None else values
        self.barrier = barrier
        self.calls = []

    def call(self, method, params):
        self.calls.append((method, params))
        if method == "eth_chainId" and self.barrier:
            self.barrier.wait(timeout=10)
        return deepcopy(self.values[method])


@pytest.fixture
def store(tmp_path):
    return BoundInvoiceStore(
        str(tmp_path / "bound.sqlite"), clock=lambda: 1000,
    )


def create(store):
    return store.create(
        merchant=MERCHANT, payer=PAYER, actor_id="buyer",
        amount=100, ttl_seconds=100,
    )


def test_matching_transfer_does_not_prove_which_invoice_was_paid(store):
    first, second = create(store), create(store)
    result = store.settle(first.id, 'buyer', TX, FakeRPC())
    assert result.status == 'requires_review'
    assert store.evidence(first.id, 'buyer')['matched_amount'] == '100'
    with pytest.raises(DuplicatePayment):
        store.settle(second.id, 'buyer', TX, FakeRPC())
    assert store.get(second.id, 'buyer').status == 'pending'


def attempt(store, invoice, rpc, tx_hash=TX):
    try:
        return store.settle(invoice.id, "buyer", tx_hash, rpc)
    except DuplicatePayment as exc:
        return exc


def test_payment_persists_and_retries_without_rpc(store):
    invoice = create(store)
    paid = store.settle(invoice.id, "buyer", TX, FakeRPC())
    assert paid.status == "requires_review"
    restarted = BoundInvoiceStore(store.path, clock=lambda: 5000)
    rpc = FakeRPC({})
    assert restarted.settle(invoice.id, "buyer", TX, rpc) == paid
    assert rpc.calls == []
    with pytest.raises(DuplicatePayment):
        restarted.settle(invoice.id, "buyer", SECOND_TX, rpc)
    assert restarted.get(invoice.id, "buyer") == paid


@pytest.mark.parametrize("amount", [0, -1, True, 1.0, "100", 2**256])
def test_amount_must_be_exact_positive_uint256(store, amount):
    with pytest.raises(ValueError):
        store.create(
            merchant=MERCHANT, payer=PAYER, actor_id="buyer", amount=amount,
        )


@pytest.mark.parametrize(
    "field,value",
    [("merchant", "0x1234"), ("payer", "not-address"), ("actor_id", "   ")],
)
def test_creation_binding_validation(store, field, value):
    args = dict(merchant=MERCHANT, payer=PAYER, actor_id="buyer", amount=100)
    args[field] = value
    with pytest.raises(ValueError):
        store.create(**args)


@pytest.mark.parametrize("floor", [0, -1, True, 1.5])
def test_confirmation_floor_validation(tmp_path, floor):
    with pytest.raises(ValueError):
        BoundInvoiceStore(str(tmp_path / "bad.sqlite"), min_confirmations=floor)


def test_actor_checked_before_rpc_including_terminal(store):
    invoice = create(store)
    rpc = FakeRPC({})
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "another-buyer", TX, rpc)
    assert rpc.calls == []
    store.settle(invoice.id, "buyer", TX, FakeRPC())
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "another-buyer", TX, rpc)
    assert rpc.calls == []


def test_unknown_or_old_unbound_id_is_not_claimable(store):
    with sqlite3.connect(store.path) as db:
        db.execute("CREATE TABLE legacy_invoices (id TEXT)")
        db.execute("INSERT INTO legacy_invoices VALUES ('legacy')")
    rpc = FakeRPC({})
    with pytest.raises(InvoiceNotFound):
        store.settle("legacy", "buyer", TX, rpc)
    assert rpc.calls == []


@pytest.mark.parametrize("timestamp", [999, 1101])
def test_payment_outside_bound_window_is_rejected(store, timestamp):
    invoice = create(store)
    values = evidence()
    values["eth_getBlockByNumber"]["timestamp"] = hex(timestamp)
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    assert store.get(invoice.id, "buyer").status == "pending"


@pytest.mark.parametrize("timestamp", [1000, 1100])
def test_window_boundaries_are_inclusive(store, timestamp):
    invoice = create(store)
    values = evidence()
    values["eth_getBlockByNumber"]["timestamp"] = hex(timestamp)
    assert store.settle(invoice.id, "buyer", TX, FakeRPC(values)).status == "requires_review"


@pytest.mark.parametrize(
    "section,key,value",
    [
        ("eth_getTransactionReceipt", "transactionHash", SECOND_TX),
        ("eth_getTransactionReceipt", "status", "0x0"),
        ("eth_getTransactionReceipt", "blockHash", OTHER_BLOCK),
        ("eth_getTransactionByHash", "hash", SECOND_TX),
        ("eth_getTransactionByHash", "from", OTHER),
        ("eth_getTransactionByHash", "to", OTHER),
        ("eth_getTransactionByHash", "blockHash", OTHER_BLOCK),
        ("eth_getTransactionByHash", "blockNumber", "0x8"),
        ("eth_getTransactionByHash", "transactionIndex", "0x1"),
        ("eth_getBlockByNumber", "hash", OTHER_BLOCK),
        ("eth_getBlockByNumber", "number", "0x8"),
        ("eth_getBlockByNumber", "transactions", [SECOND_TX]),
    ],
)
def test_transaction_and_block_binding(store, section, key, value):
    invoice = create(store)
    values = evidence()
    values[section][key] = value
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    assert store.get(invoice.id, "buyer").status == "pending"


@pytest.mark.parametrize(
    "key,value",
    [
        ("address", OTHER),
        ("blockHash", OTHER_BLOCK),
        ("blockNumber", "0x8"),
        ("transactionHash", SECOND_TX),
        ("transactionIndex", "0x1"),
        ("removed", True),
        ("removed", None),
        ("data", "0x01"),
        ("topics", [TRANSFER_TOPIC, topic(OTHER), topic(MERCHANT)]),
        ("topics", [TRANSFER_TOPIC, topic(PAYER), topic(OTHER)]),
        ("topics", [TRANSFER_TOPIC, topic(PAYER)]),
        ("topics", [
            TRANSFER_TOPIC, "0x" + "ff" * 12 + PAYER[2:], topic(MERCHANT),
        ]),
    ],
)
def test_transfer_provenance_is_required(store, key, value):
    invoice = create(store)
    values = evidence()
    values["eth_getTransactionReceipt"]["logs"][0][key] = value
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    assert store.get(invoice.id, "buyer").status == "pending"


def test_duplicate_log_cannot_inflate_payment(store):
    invoice = create(store)
    values = evidence(amount=50)
    logs = values["eth_getTransactionReceipt"]["logs"]
    logs.append(deepcopy(logs[0]))
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    assert store.get(invoice.id, "buyer").status == "pending"


def test_distinct_matching_logs_are_summed(store):
    invoice = create(store)
    values = evidence(amount=50)
    logs = values["eth_getTransactionReceipt"]["logs"]
    second = deepcopy(logs[0])
    second["logIndex"] = "0x1"
    logs.append(second)
    assert store.settle(invoice.id, "buyer", TX, FakeRPC(values)).status == "requires_review"


@pytest.mark.parametrize("amount", [0, 99])
def test_underpayment_does_not_settle(store, amount):
    invoice = create(store)
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(evidence(amount=amount)))
    assert store.get(invoice.id, "buyer").tx_hash is None


def test_overpayment_is_terminal_review_and_claims_transaction(store):
    first, second = create(store), create(store)
    review = store.settle(first.id, "buyer", TX, FakeRPC(evidence(amount=101)))
    assert review.status == "requires_review"
    assert store.settle(first.id, "buyer", TX, FakeRPC({})) == review
    with pytest.raises(DuplicatePayment):
        store.settle(second.id, "buyer", TX, FakeRPC())
    assert store.get(second.id, "buyer").status == "pending"


def test_chain_and_confirmation_requirements(store):
    invoice = create(store)
    values = evidence()
    values["eth_chainId"] = "0x1"
    with pytest.raises(ChainMismatch):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    values = evidence()
    values["eth_blockNumber"] = "0x11"
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    assert store.get(invoice.id, "buyer").status == "pending"
    assert store.settle(invoice.id, "buyer", TX, FakeRPC()).status == "requires_review"


def test_explicit_confirmation_policy(tmp_path):
    store = BoundInvoiceStore(
        str(tmp_path / "one.sqlite"), clock=lambda: 1000, min_confirmations=1,
    )
    invoice = create(store)
    values = evidence()
    values["eth_blockNumber"] = "0x7"
    assert store.settle(invoice.id, "buyer", TX, FakeRPC(values)).status == "requires_review"


@pytest.mark.parametrize("missing", [
    "eth_getTransactionReceipt", "eth_getTransactionByHash", "eth_getBlockByNumber",
])
def test_missing_rpc_evidence_fails_closed(store, missing):
    invoice = create(store)
    values = evidence()
    values[missing] = None
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(values))
    assert store.get(invoice.id, "buyer").status == "pending"


def test_rpc_failure_does_not_settle(store):
    invoice = create(store)
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC({}))
    assert store.get(invoice.id, "buyer").status == "pending"


def test_concurrent_same_invoice_same_transaction_is_idempotent(store):
    invoice = create(store)
    barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(attempt, store, invoice, FakeRPC(barrier=barrier))
            for _ in range(2)
        ]
        results = [future.result(timeout=15) for future in futures]
    assert results[0] == results[1]
    assert results[0].status == "requires_review"


def test_concurrent_replay_across_invoices_has_one_winner(store):
    invoices = [create(store), create(store)]
    barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(attempt, store, invoice, FakeRPC(barrier=barrier))
            for invoice in invoices
        ]
        results = [future.result(timeout=15) for future in futures]
    assert sum(isinstance(result, DuplicatePayment) for result in results) == 1
    assert sorted(store.get(i.id, "buyer").status for i in invoices) == [
        "pending", "requires_review",
    ]


def test_concurrent_different_transactions_cannot_replace_winner(store):
    invoice = create(store)
    barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(
                attempt, store, invoice, FakeRPC(evidence(tx), barrier), tx,
            )
            for tx in [TX, SECOND_TX]
        ]
        results = [future.result(timeout=15) for future in futures]
    assert sum(isinstance(result, DuplicatePayment) for result in results) == 1
    winner = next(r for r in results if not isinstance(r, DuplicatePayment))
    assert store.get(invoice.id, "buyer") == winner


def test_database_prevents_rebinding_regression_and_claim_deletion(store):
    invoice = create(store)
    with sqlite3.connect(store.path) as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "UPDATE bound_invoices SET payer = ? WHERE id = ?",
                (OTHER, invoice.id),
            )
    paid = store.settle(invoice.id, "buyer", TX, FakeRPC())
    with sqlite3.connect(store.path) as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """UPDATE bound_invoices SET status = 'pending', tx_hash = NULL
                WHERE id = ?""", (invoice.id,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("DELETE FROM bound_invoices WHERE id = ?", (invoice.id,))
    assert store.get(invoice.id, "buyer") == paid


def test_large_exact_integer_amount_round_trips(store):
    amount = 2**200
    invoice = store.create(
        merchant=MERCHANT, payer=PAYER, actor_id="buyer", amount=amount,
    )
    assert store.get(invoice.id, "buyer").amount == amount
    assert store.settle(
        invoice.id, "buyer", TX, FakeRPC(evidence(amount=amount)),
    ).status == "requires_review"


def test_verification_evidence_survives_restart(store):
    invoice = create(store)
    expected = evidence()
    store.settle(invoice.id, "buyer", TX, FakeRPC(expected))
    restarted = BoundInvoiceStore(store.path, clock=lambda: 9000)
    retained = restarted.evidence(invoice.id, "buyer")
    assert retained["schema_version"] == 1
    assert retained["invoice_id"] == invoice.id
    assert retained["transaction_hash"] == TX
    assert retained["verified_at"] == 1000
    assert retained["policy"]["min_confirmations"] == 12
    assert retained["observed_confirmations"] == 12
    assert retained["matched_amount"] == "100"
    assert retained["rpc_results"] == expected


def test_recheck_confirms_original_block_after_restart(store):
    invoice = create(store)
    store.settle(invoice.id, "buyer", TX, FakeRPC())
    restarted = BoundInvoiceStore(store.path, clock=lambda: 9000)
    result = restarted.recheck(invoice.id, "buyer", FakeRPC())
    assert result["transaction_hash"] == TX
    assert result["original_block_hash"] == BLOCK
    assert result["observed_confirmations"] == 12
    assert restarted.get(invoice.id, "buyer").status == "requires_review"


def test_recheck_rejects_reorganized_transaction_without_rewriting_history(store):
    invoice = create(store)
    store.settle(invoice.id, "buyer", TX, FakeRPC())
    original = store.evidence(invoice.id, "buyer")
    reorganized = evidence()
    reorganized["eth_getTransactionReceipt"]["blockHash"] = OTHER_BLOCK
    reorganized["eth_getTransactionReceipt"]["logs"][0]["blockHash"] = OTHER_BLOCK
    reorganized["eth_getTransactionByHash"]["blockHash"] = OTHER_BLOCK
    reorganized["eth_getBlockByNumber"]["hash"] = OTHER_BLOCK
    with pytest.raises(PaymentUnverified, match="block changed"):
        store.recheck(invoice.id, "buyer", FakeRPC(reorganized))
    assert store.evidence(invoice.id, "buyer") == original
    assert store.get(invoice.id, "buyer").status == "requires_review"


def test_recheck_fails_closed_for_pending_wrong_actor_and_unavailable_rpc(store):
    invoice = create(store)
    rpc = FakeRPC({})
    with pytest.raises(PaymentUnverified):
        store.recheck(invoice.id, "buyer", rpc)
    assert rpc.calls == []
    store.settle(invoice.id, "buyer", TX, FakeRPC())
    with pytest.raises(PaymentUnverified):
        store.recheck(invoice.id, "other", rpc)
    assert rpc.calls == []
    with pytest.raises(PaymentUnverified):
        store.recheck(invoice.id, "buyer", rpc)


def test_evidence_requires_invoice_actor(store):
    invoice = create(store)
    store.settle(invoice.id, "buyer", TX, FakeRPC())
    with pytest.raises(PaymentUnverified):
        store.evidence(invoice.id, "another-buyer")


def test_failed_verification_leaves_no_evidence(store):
    invoice = create(store)
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC(evidence(amount=99)))
    with sqlite3.connect(store.path) as db:
        assert db.execute(
            "SELECT count(*) FROM bound_invoice_evidence"
        ).fetchone()[0] == 0
    assert store.get(invoice.id, "buyer").status == "pending"


def test_evidence_write_failure_rolls_back_payment_claim(store):
    invoice = create(store)
    with sqlite3.connect(store.path) as db:
        db.executescript("""
            CREATE TRIGGER reject_test_evidence
            BEFORE INSERT ON bound_invoice_evidence
            BEGIN
                SELECT RAISE(ABORT, 'Injected evidence failure');
            END;
        """)
    with pytest.raises(PaymentUnverified):
        store.settle(invoice.id, "buyer", TX, FakeRPC())
    pending = store.get(invoice.id, "buyer")
    assert pending.status == "pending"
    assert pending.tx_hash is None
    with sqlite3.connect(store.path) as db:
        assert db.execute(
            "SELECT count(*) FROM bound_invoice_evidence"
        ).fetchone()[0] == 0
        db.execute("DROP TRIGGER reject_test_evidence")
    assert store.settle(invoice.id, "buyer", TX, FakeRPC()).status == "requires_review"


def test_evidence_is_immutable_and_retry_preserves_original_observation(store):
    invoice = create(store)
    store.settle(invoice.id, "buyer", TX, FakeRPC())
    original = store.evidence(invoice.id, "buyer")
    restarted = BoundInvoiceStore(
        store.path, clock=lambda: 2000, min_confirmations=20,
    )
    restarted.settle(invoice.id, "buyer", TX, FakeRPC({}))
    assert restarted.evidence(invoice.id, "buyer") == original
    with sqlite3.connect(store.path) as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """UPDATE bound_invoice_evidence SET evidence_json = '{}'
                WHERE invoice_id = ?""", (invoice.id,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "DELETE FROM bound_invoice_evidence WHERE invoice_id = ?",
                (invoice.id,),
            )


def test_preexisting_terminal_without_evidence_is_not_silently_backfilled(store):
    invoice = create(store)
    # Simulate a terminal row created by the earlier implementation.
    with sqlite3.connect(store.path) as db:
        db.execute(
            "UPDATE bound_invoices SET status = 'paid', tx_hash = ? WHERE id = ?",
            (TX, invoice.id),
        )
    rpc = FakeRPC()
    with pytest.raises(PaymentUnverified, match="Historical"):
        store.settle(invoice.id, "buyer", TX, rpc)
    with pytest.raises(PaymentUnverified, match="Historical"):
        store.recheck(invoice.id, "buyer", rpc)
    assert rpc.calls == []
    historical = store.get(invoice.id, "buyer")
    assert historical.status == "requires_review"
    assert historical.historical_status == "paid"
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT status FROM bound_invoices WHERE id=?', (invoice.id,)).fetchone()[0] == 'paid'


def test_historical_paid_with_retained_evidence_still_requires_review(store):
    import hashlib
    import json
    invoice = create(store)
    raw = json.dumps({'schema_version': 1, 'invoice_id': invoice.id, 'transaction_hash': TX})
    digest = hashlib.sha256(raw.encode()).hexdigest()
    with sqlite3.connect(store.path) as db:
        db.execute("UPDATE bound_invoices SET status='paid',tx_hash=? WHERE id=?", (TX, invoice.id))
        db.execute('INSERT INTO bound_invoice_evidence VALUES (?,?,?,?)', (invoice.id, TX, raw, digest))
    assert store.evidence(invoice.id, 'buyer')['transaction_hash'] == TX
    assert store.get(invoice.id, 'buyer').status == 'requires_review'
    with pytest.raises(PaymentUnverified, match='Historical'):
        store.settle(invoice.id, 'buyer', TX, FakeRPC({}))


def test_concurrent_claim_retains_only_winner_evidence(store):
    invoice = create(store)
    barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(
                attempt, store, invoice, FakeRPC(evidence(tx), barrier), tx,
            )
            for tx in [TX, SECOND_TX]
        ]
        results = [future.result(timeout=15) for future in futures]
    assert sum(isinstance(r, DuplicatePayment) for r in results) == 1
    winner = store.get(invoice.id, "buyer")
    retained = store.evidence(invoice.id, "buyer")
    assert retained["transaction_hash"] == winner.tx_hash
    assert (
        retained["rpc_results"]["eth_getTransactionReceipt"]["transactionHash"]
        == winner.tx_hash
    )
    with sqlite3.connect(store.path) as db:
        assert db.execute(
            "SELECT count(*) FROM bound_invoice_evidence"
        ).fetchone()[0] == 1


def test_review_settlement_also_retains_evidence(store):
    invoice = create(store)
    result = store.settle(
        invoice.id, "buyer", TX, FakeRPC(evidence(amount=101)),
    )
    assert result.status == "requires_review"
    assert store.evidence(invoice.id, "buyer")["matched_amount"] == "101"
