"""BCH observation from a chain document. No seed, no broadcast, no completed checkout."""

from pathlib import Path

import pytest

from integrations.bch.errors import PaymentUnverified
from integrations.bch.verify import BchObserver, from_blockchair

TXID = "ab" * 32
MERCHANT = "bitcoincash:qpm2qsznhks23z7629mms6s4cwef74vcwvy22gdx6a"
OTHER = "bitcoincash:qr95sy3j9xwd2ap32xkykttr4cvcu7as4y0qverfuy"


def _document(value=10_000, confirmations=1, address=MERCHANT, txid=TXID):
    return {
        "txid": txid,
        "confirmations": confirmations,
        "outputs": [
            {"address": address, "value_sats": value},
            {"address": OTHER, "value_sats": 500},
        ],
    }


def test_exact_confirmed_output_matches_and_does_not_complete_checkout():
    result = BchObserver(MERCHANT).observe(TXID.upper(), 10_000, _document())
    assert result["status"] == "matched"
    assert result["checkout_complete"] is False
    assert result["funds_moved"] is False
    assert result["network"] == "mainnet"
    assert result["txid"] == TXID


def test_hash_alone_underpayment_and_zero_confirmations_stay_unpaid():
    observer = BchObserver(MERCHANT)
    with pytest.raises(PaymentUnverified):
        observer.observe(TXID, 10_000, {"txid": TXID})
    with pytest.raises(PaymentUnverified):
        observer.observe(TXID, 10_000, {"txid": "cd" * 32, "confirmations": 1, "outputs": []})
    assert observer.observe(TXID, 10_000, _document(value=9_000))["status"] == "awaiting_payment"
    assert observer.observe(TXID, 10_000, _document(confirmations=0))["status"] == "awaiting_payment"
    review = observer.observe(TXID, 10_000, _document(value=10_001))
    assert review["status"] == "requires_review"
    assert review["checkout_complete"] is False


def test_blockchair_payload_is_checked_before_it_can_match():
    payload = {
        "data": {
            TXID: {
                "transaction": {"hash": TXID, "block_id": 100},
                "outputs": [{"recipient": MERCHANT, "value": 10_000}],
            }
        },
        "context": {"state": 100},
    }
    document = from_blockchair(payload, TXID)
    assert BchObserver(MERCHANT).observe(TXID, 10_000, document)["status"] == "matched"
    unconfirmed = {
        "data": {TXID: {"transaction": {"hash": TXID, "block_id": -1}, "outputs": []}},
        "context": {"state": 100},
    }
    assert from_blockchair(unconfirmed, TXID)["confirmations"] == 0
    with pytest.raises(PaymentUnverified):
        from_blockchair({"data": {}}, TXID)


def test_chipnet_address_is_separate_and_the_module_has_no_signing_path():
    # The network prefix participates in the checksum; this is a published vector.
    chipnet = "bchtest:pr6m7j9njldwwzlg9v7v53unlr4jkmx6eyvwc0uz5t"
    result = BchObserver(chipnet, network="chipnet").observe(TXID, 1, _document(value=1, address=chipnet))
    assert result["network"] == "chipnet"
    assert result["checkout_complete"] is False
    with pytest.raises(ValueError):
        BchObserver(MERCHANT, network="chipnet")
    source = Path("integrations/bch/verify.py").read_text().lower()
    for banned in ("seed", "mnemonic", "private_key", "wif", "paypal"):
        assert banned not in source


@pytest.mark.parametrize("address", [
    MERCHANT[:-1] + "q",  # one-character checksum corruption
    "bitcoincash:q",
    "bitcoincash:Qpm2qsznhks23z7629mms6s4cwef74vcwvy22gdx6a",
    "bitcoincash:pr6m7j9njldwwzlg9v7v53unlr4jkmx6eyvwc0uz5t",
    # Valid checksum but unsupported 24-byte P2PKH from the format test vectors.
    "bitcoincash:q9adhakpwzztepkpwp5z0dq62m6u5v5xtyj7j3h2ws4mr9g0",
])
def test_rejects_invalid_cashaddr(address):
    with pytest.raises(ValueError):
        BchObserver(address)


def test_accepts_specification_cashaddr_and_uniform_uppercase():
    address = "bitcoincash:qqs3kax2g6r0s8ha54jpwelusnh3dkh7pvu23rzrru"
    assert BchObserver(address.upper()).merchant == address
    p2sh32 = "bchtest:pvch8mmxy0rtfrlarg7ucrxxfzds5pamg73h7370aa87d80gyhqxq7fqng6m6"
    assert BchObserver(p2sh32, network="chipnet").merchant == p2sh32
