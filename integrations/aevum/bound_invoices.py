"""Actor-bound QDay testnet invoices. No transaction signing or broadcasting."""
from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3
import time
from typing import Callable, Protocol
from uuid import uuid4

from .config import AEVUM_CHAIN_HEX, TRANSFER_TOPIC, TUSD8
from .errors import ChainMismatch, DuplicatePayment, InvoiceNotFound, PaymentUnverified
from .replay import CROSS_STORE_CONFLICT, install_replay_guards


class RPC(Protocol):
    def call(self, method: str, params: list) -> object: ...


@dataclass(frozen=True)
class Invoice:
    id: str
    merchant: str
    payer: str
    actor: str
    amount: int
    chain: int
    created_at: int
    expires_at: int
    status: str
    tx_hash: str | None
    historical_status: str | None = None


def _bytes(value: object, size: int) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        rf"0x[0-9a-fA-F]{{{size * 2}}}", value
    ):
        raise ValueError(f"Expected {size}-byte hexadecimal value")
    return value.lower()


def _quantity(value: object) -> int:
    if not isinstance(value, str) or not re.fullmatch(
        r"0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)", value
    ):
        raise ValueError("Expected hexadecimal quantity")
    return int(value, 16)


def _actor(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Actor must be nonempty")
    return value


class BoundInvoiceStore:
    def __init__(
        self,
        path: str,
        *,
        clock: Callable[[], float] = time.time,
        min_confirmations: int = 12,
    ):
        if type(min_confirmations) is not int or min_confirmations < 1:
            raise ValueError("min_confirmations must be a positive integer")
        if str(path) == ":memory:":
            raise ValueError("A persistent database path is required")
        self.path = str(path)
        self.clock = clock
        self.min_confirmations = min_confirmations
        if _quantity(AEVUM_CHAIN_HEX) != 44005:
            raise ValueError("Unexpected configured QDay chain")
        self.token = _bytes(TUSD8, 20)
        self.transfer_topic = _bytes(TRANSFER_TOPIC, 32)
        with closing(self._connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS bound_invoices (
                    id TEXT PRIMARY KEY,
                    merchant TEXT NOT NULL,
                    payer TEXT NOT NULL,
                    actor TEXT NOT NULL CHECK(length(trim(actor)) > 0),
                    amount TEXT NOT NULL,
                    chain INTEGER NOT NULL CHECK(chain = 44005),
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL CHECK(expires_at > created_at),
                    status TEXT NOT NULL DEFAULT 'pending'
                        CHECK(status IN ('pending', 'paid', 'requires_review')),
                    tx_hash TEXT UNIQUE,
                    CHECK(
                        (status = 'pending' AND tx_hash IS NULL) OR
                        (status != 'pending' AND tx_hash IS NOT NULL)
                    )
                );
                CREATE TRIGGER IF NOT EXISTS bound_invoice_terminal_immutable
                BEFORE UPDATE ON bound_invoices
                WHEN OLD.status != 'pending'
                BEGIN
                    SELECT RAISE(ABORT, 'Terminal invoice is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS bound_invoice_binding_immutable
                BEFORE UPDATE ON bound_invoices
                WHEN NEW.id IS NOT OLD.id OR
                     NEW.merchant IS NOT OLD.merchant OR
                     NEW.payer IS NOT OLD.payer OR
                     NEW.actor IS NOT OLD.actor OR
                     NEW.amount IS NOT OLD.amount OR
                     NEW.chain IS NOT OLD.chain OR
                     NEW.created_at IS NOT OLD.created_at OR
                     NEW.expires_at IS NOT OLD.expires_at
                BEGIN
                    SELECT RAISE(ABORT, 'Invoice binding is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS bound_invoice_no_delete
                BEFORE DELETE ON bound_invoices
                BEGIN
                    SELECT RAISE(ABORT, 'Invoice deletion is forbidden');
                END;
                CREATE TABLE IF NOT EXISTS bound_invoice_evidence (
                    invoice_id TEXT PRIMARY KEY
                        REFERENCES bound_invoices(id),
                    tx_hash TEXT NOT NULL UNIQUE,
                    evidence_json TEXT NOT NULL,
                    evidence_sha256 TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS bound_evidence_no_update
                BEFORE UPDATE ON bound_invoice_evidence
                BEGIN
                    SELECT RAISE(ABORT, 'Payment evidence is immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS bound_evidence_no_delete
                BEFORE DELETE ON bound_invoice_evidence
                BEGIN
                    SELECT RAISE(ABORT, 'Payment evidence deletion is forbidden');
                END;
            """)
            install_replay_guards(db)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @staticmethod
    def _retained_evidence(db, invoice: Invoice) -> dict:
        row = db.execute(
            "SELECT * FROM bound_invoice_evidence WHERE invoice_id = ?",
            (invoice.id,),
        ).fetchone()
        if row is None:
            raise PaymentUnverified("Settlement has no retained verification evidence")
        digest = hashlib.sha256(row["evidence_json"].encode("utf-8")).hexdigest()
        if row["tx_hash"] != invoice.tx_hash or digest != row["evidence_sha256"]:
            raise PaymentUnverified("Retained verification evidence is inconsistent")
        try:
            evidence = json.loads(row["evidence_json"])
            if (
                evidence["schema_version"] != 1
                or evidence["invoice_id"] != invoice.id
                or evidence["transaction_hash"] != invoice.tx_hash
            ):
                raise ValueError("Evidence identity mismatch")
        except (ValueError, TypeError, KeyError) as exc:
            raise PaymentUnverified("Retained verification evidence is malformed") from exc
        return evidence

    def evidence(self, invoice_id: str, actor_id: str) -> dict:
        invoice = self.get(invoice_id, actor_id)
        with closing(self._connect()) as db:
            return self._retained_evidence(db, invoice)

    def recheck(self, invoice_id: str, actor_id: str, rpc: RPC) -> dict:
        """Recheck a terminal observation against the current RPC chain view.

        This leaves the historical invoice and evidence unchanged on failure.
        Callers must treat failure as requiring review, not proof of nonpayment.
        """
        invoice = self.get(invoice_id, actor_id)
        if invoice.status == "pending" or invoice.tx_hash is None:
            raise PaymentUnverified("No terminal payment is available to recheck")
        if invoice.historical_status == "paid":
            raise PaymentUnverified("Historical paid claim lacks invoice-specific binding; review required")
        retained = self.evidence(invoice.id, actor_id)
        try:
            original_receipt = retained["rpc_results"]["eth_getTransactionReceipt"]
            original_block = _bytes(original_receipt["blockHash"], 32)
            original_number = _quantity(original_receipt["blockNumber"])
            original_amount = int(retained["matched_amount"])
            amount, current = self._verify(invoice, invoice.tx_hash, rpc)
            receipt = current["rpc_results"]["eth_getTransactionReceipt"]
            if (_bytes(receipt["blockHash"], 32) != original_block
                    or _quantity(receipt["blockNumber"]) != original_number):
                raise PaymentUnverified("Original transaction block changed; review required")
            if amount != original_amount:
                raise PaymentUnverified("Observed transfer amount changed; review required")
            return {
                "invoice_id": invoice.id,
                "transaction_hash": invoice.tx_hash,
                "original_block_hash": original_block,
                "observed_confirmations": current["observed_confirmations"],
                "checked_at": int(self.clock()),
            }
        except (PaymentUnverified, ChainMismatch):
            raise
        except Exception as exc:
            raise PaymentUnverified("Payment recheck is unavailable or malformed") from exc

    @staticmethod
    def _invoice(row) -> Invoice:
        if row is None:
            raise InvoiceNotFound("Bound invoice not found")
        values = dict(row)
        values["amount"] = int(values["amount"])
        if values['status'] == 'paid':
            values['status'] = 'requires_review'
            values['historical_status'] = 'paid'
        return Invoice(**values)

    def get(self, invoice_id: str, actor_id: str) -> Invoice:
        with closing(self._connect()) as db:
            invoice = self._invoice(
                db.execute(
                    "SELECT * FROM bound_invoices WHERE id = ?", (invoice_id,)
                ).fetchone()
            )
        self._authorize(invoice, actor_id)
        return invoice

    @staticmethod
    def _authorize(invoice: Invoice, actor_id: str):
        if not isinstance(actor_id, str) or invoice.actor != actor_id:
            raise PaymentUnverified("Invoice actor does not match")

    def create(
        self, *, merchant: str, payer: str, actor_id: str,
        amount: int, ttl_seconds: int = 3600,
    ) -> Invoice:
        merchant, payer = _bytes(merchant, 20), _bytes(payer, 20)
        actor = _actor(actor_id)
        if type(amount) is not int or not 0 < amount < 2**256:
            raise ValueError("Amount must be a positive uint256 integer")
        if type(ttl_seconds) is not int or ttl_seconds < 1:
            raise ValueError("TTL must be a positive integer")
        created_at = int(self.clock())
        if created_at < 0:
            raise ValueError("Clock must supply a nonnegative Unix timestamp")
        invoice = Invoice(
            uuid4().hex, merchant, payer, actor, amount, 44005,
            created_at, created_at + ttl_seconds, "pending", None,
        )
        with closing(self._connect()) as db:
            db.execute(
                """INSERT INTO bound_invoices
                (id,merchant,payer,actor,amount,chain,created_at,expires_at,status,tx_hash)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    invoice.id, merchant, payer, actor, str(amount), invoice.chain,
                    invoice.created_at, invoice.expires_at, invoice.status, None,
                ),
            )
        return invoice

    @staticmethod
    def _terminal(invoice: Invoice, tx_hash: str) -> bool:
        if invoice.status == "pending":
            return False
        if invoice.tx_hash != tx_hash:
            raise DuplicatePayment("Invoice already has a different transaction")
        return True

    def settle(
        self, invoice_id: str, actor_id: str, tx_hash: str, rpc: RPC,
    ) -> Invoice:
        invoice = self.get(invoice_id, actor_id)
        try:
            tx_hash = _bytes(tx_hash, 32)
        except ValueError as exc:
            raise PaymentUnverified("Invalid transaction hash") from exc
        # This early check avoids unnecessary RPC. The reservation's persistent
        # write trigger is still required to close the race after this read.
        with closing(self._connect()) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='aevum_router_reservations'").fetchone():
                if db.execute('SELECT 1 FROM aevum_router_reservations WHERE invoice_id=?', (invoice_id,)).fetchone():
                    raise PaymentUnverified('Invoice has a router reservation; alternate payment requires review')
        if invoice.historical_status == "paid":
            raise PaymentUnverified("Historical paid claim lacks invoice-specific binding; review required")
        if self._terminal(invoice, tx_hash):
            self.evidence(invoice.id, actor_id)
            return invoice
        try:
            _amount, evidence = self._verify(invoice, tx_hash, rpc)
            evidence_json = json.dumps(
                evidence, sort_keys=True, separators=(",", ":"), allow_nan=False,
            )
            evidence_sha256 = hashlib.sha256(
                evidence_json.encode("utf-8")
            ).hexdigest()
        except (PaymentUnverified, ChainMismatch):
            raise
        except Exception as exc:
            raise PaymentUnverified("Payment evidence is unavailable or malformed") from exc
        # A direct ERC-20 transfer does not carry an invoice identifier. Even an
        # exact match can belong to another invoice with the same payment terms.
        status = "requires_review"
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                current = self._invoice(
                    db.execute(
                        "SELECT * FROM bound_invoices WHERE id = ?", (invoice_id,)
                    ).fetchone()
                )
                self._authorize(current, actor_id)
                if current.historical_status == "paid":
                    raise PaymentUnverified("Historical paid claim lacks invoice-specific binding; review required")
                if self._terminal(current, tx_hash):
                    self._retained_evidence(db, current)
                    db.commit()
                    return current
                changed = db.execute(
                    """UPDATE bound_invoices SET status = ?, tx_hash = ?
                    WHERE id = ? AND status = 'pending' AND tx_hash IS NULL""",
                    (status, tx_hash, invoice_id),
                ).rowcount
                if changed != 1:
                    raise DuplicatePayment("Invoice was settled concurrently")
                db.execute(
                    """INSERT INTO bound_invoice_evidence
                    (invoice_id, tx_hash, evidence_json, evidence_sha256)
                    VALUES (?, ?, ?, ?)""",
                    (invoice_id, tx_hash, evidence_json, evidence_sha256),
                )
                result = self._invoice(
                    db.execute(
                        "SELECT * FROM bound_invoices WHERE id = ?", (invoice_id,)
                    ).fetchone()
                )
                db.commit()
                return result
            except sqlite3.IntegrityError as exc:
                db.rollback()
                if str(exc) == CROSS_STORE_CONFLICT:
                    raise DuplicatePayment('Transaction is already claimed') from exc
                claimed = db.execute(
                    """SELECT id FROM bound_invoices
                    WHERE tx_hash = ? AND id != ?""",
                    (tx_hash, invoice_id),
                ).fetchone()
                if claimed is not None:
                    raise DuplicatePayment("Transaction is already claimed") from exc
                raise PaymentUnverified("Atomic payment evidence persistence failed") from exc
            except Exception:
                db.rollback()
                raise

    def _verify(self, invoice: Invoice, tx_hash: str, rpc: RPC) -> tuple[int, dict]:
        chain_result = rpc.call("eth_chainId", [])
        if _quantity(chain_result) != invoice.chain:
            raise ChainMismatch("RPC is not on the invoice chain")
        receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
        tx = rpc.call("eth_getTransactionByHash", [tx_hash])
        if not isinstance(receipt, dict) or not isinstance(tx, dict):
            raise PaymentUnverified("Mined transaction evidence is required")
        block_hash = _bytes(receipt["blockHash"], 32)
        number = _quantity(receipt["blockNumber"])
        index = _quantity(receipt["transactionIndex"])
        if (
            _bytes(receipt["transactionHash"], 32) != tx_hash
            or _quantity(receipt["status"]) != 1
            or _bytes(tx["hash"], 32) != tx_hash
            or _bytes(tx["from"], 20) != invoice.payer
            or _bytes(tx["to"], 20) != self.token
            or _bytes(tx["blockHash"], 32) != block_hash
            or _quantity(tx["blockNumber"]) != number
            or _quantity(tx["transactionIndex"]) != index
        ):
            raise PaymentUnverified("Transaction does not match the invoice")
        block = rpc.call("eth_getBlockByNumber", [hex(number), False])
        if not isinstance(block, dict):
            raise PaymentUnverified("Canonical block is unavailable")
        timestamp = _quantity(block["timestamp"])
        transactions = block["transactions"]
        if (
            _bytes(block["hash"], 32) != block_hash
            or _quantity(block["number"]) != number
            or not invoice.created_at <= timestamp <= invoice.expires_at
            or not isinstance(transactions, list)
            or index >= len(transactions)
            or _bytes(transactions[index], 32) != tx_hash
        ):
            raise PaymentUnverified("Transaction block or payment time is invalid")
        head_result = rpc.call("eth_blockNumber", [])
        head = _quantity(head_result)
        if head - number + 1 < self.min_confirmations:
            raise PaymentUnverified("Configured confirmation requirement is unmet")
        logs = receipt["logs"]
        if not isinstance(logs, list):
            raise PaymentUnverified("Receipt logs are unavailable")
        total, seen = 0, set()
        for log in logs:
            if not isinstance(log, dict):
                raise PaymentUnverified("Malformed receipt log")
            if _bytes(log["address"], 20) != self.token:
                continue
            topics = log["topics"]
            if not isinstance(topics, list) or not topics:
                raise PaymentUnverified("Malformed token log")
            if _bytes(topics[0], 32) != self.transfer_topic:
                continue
            log_index = _quantity(log["logIndex"])
            if (
                len(topics) != 3 or log.get("removed") is not False
                or _bytes(log["blockHash"], 32) != block_hash
                or _quantity(log["blockNumber"]) != number
                or _bytes(log["transactionHash"], 32) != tx_hash
                or _quantity(log["transactionIndex"]) != index
                or log_index in seen
            ):
                raise PaymentUnverified("Transfer log provenance is invalid")
            seen.add(log_index)
            sender, recipient = _bytes(topics[1], 32), _bytes(topics[2], 32)
            if sender[2:26] != "0" * 24 or recipient[2:26] != "0" * 24:
                raise PaymentUnverified("Malformed indexed transfer address")
            value = int(_bytes(log["data"], 32), 16)
            if (
                "0x" + sender[26:] == invoice.payer
                and "0x" + recipient[26:] == invoice.merchant
            ):
                total += value
        if total < invoice.amount:
            raise PaymentUnverified("Matching transfer amount is insufficient")
        return total, {
            "schema_version": 1,
            "invoice_id": invoice.id,
            "transaction_hash": tx_hash,
            "verified_at": int(self.clock()),
            "policy": {
                "min_confirmations": self.min_confirmations,
                "token": self.token,
                "transfer_topic": self.transfer_topic,
            },
            "observed_confirmations": head - number + 1,
            "matched_amount": str(total),
            "rpc_results": {
                "eth_chainId": chain_result,
                "eth_getTransactionReceipt": receipt,
                "eth_getTransactionByHash": tx,
                "eth_getBlockByNumber": block,
                "eth_blockNumber": head_result,
            },
        }
