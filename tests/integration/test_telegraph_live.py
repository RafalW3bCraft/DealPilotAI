"""Live Telegraph dev-node checks.

These hit the public dev node and are skipped unless TELEGRAPH_LIVE=1.
An unpaid ask must stay unpaid. This file does not claim a completed purchase.
"""

import json
import os
from pathlib import Path

import pytest

from integrations.telegraph.client import RequestsTransport, TelegraphClient, parse_payment_options
from integrations.telegraph.purchasing import _challenge_document

pytestmark = pytest.mark.skipif(
    os.getenv("TELEGRAPH_LIVE") != "1",
    reason="set TELEGRAPH_LIVE=1 to contact the Telegraph dev node",
)


def test_live_discovery_and_unpaid_ask_returns_402():
    client = TelegraphClient("https://devnode.telegraphprotocol.com", RequestsTransport(), timeout=30)
    offerings = client.discover(intent="CRYPTO_PRICE_USD", limit=5)
    assert any("CRYPTO_PRICE_USD" in item.intents for item in offerings)
    response = client.ask("CRYPTO_PRICE_USD", {"symbol": "BTC"})
    assert response.status == 402
    challenge = _challenge_document(response)
    options = parse_payment_options(challenge)
    networks = sorted({item.network for item in options})
    assert "eip155:11155111" in networks
    evidence = {
        "environment": "https://devnode.telegraphprotocol.com",
        "intent": "CRYPTO_PRICE_USD",
        "paid": False,
        "outcome": "HTTP 402 payment required",
        "networks": networks,
        "x402_version": challenge.get("x402Version"),
    }
    destination = os.getenv("TELEGRAPH_EVIDENCE_PATH")
    if destination:
        Path(destination).write_text(json.dumps(evidence, indent=2), encoding="utf-8")
