"""Minimal JSON-RPC client. A missing or wrong chain id is not a payment."""

from __future__ import annotations

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import AEVUM_CHAIN_HEX
from .errors import ChainMismatch, PaymentUnverified


class JsonRpc:
    def __init__(self, url: str, timeout: float = 20, *, max_response_bytes: int | None = None):
        self.url = url
        self.timeout = timeout
        if max_response_bytes is not None and (type(max_response_bytes) is not int or not 1 <= max_response_bytes <= 2_097_152):
            raise ValueError('A bounded positive response limit is required')
        self.max_response_bytes = max_response_bytes

    def call(self, method: str, params: list) -> object:
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        request = Request(
            self.url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "DealPilotAI/aevum",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read() if self.max_response_bytes is None else response.read(self.max_response_bytes + 1)
                if self.max_response_bytes is not None and len(raw) > self.max_response_bytes:
                    raise PaymentUnverified('Aevum RPC response exceeded the configured limit')
                payload = json.loads(raw.decode())
        except (HTTPError, URLError, TimeoutError, UnicodeError, json.JSONDecodeError) as exc:
            raise PaymentUnverified("Aevum RPC did not return a readable result") from exc
        if not isinstance(payload, dict) or payload.get("error"):
            raise PaymentUnverified("Aevum RPC returned an error")
        return payload.get("result")


class ReadBudget:
    """Soft per-operation read budget; never share between requests.

    Check elapsed time before and after calls. Socket inactivity timeouts are
    not wall-clock deadlines: hosting request/worker limits remain necessary
    against slow responses. Late results are rejected, never accepted as paid.
    """
    ALLOWED = frozenset({'eth_chainId', 'eth_getCode', 'eth_getTransactionReceipt',
        'eth_getTransactionByHash', 'eth_getBlockByNumber', 'eth_blockNumber'})

    def __init__(self, rpc, *, clock=time.monotonic):
        self.rpc, self.clock, self.deadline, self.calls = rpc, clock, clock() + 20, 0

    def call(self, method, params):
        if method not in self.ALLOWED or self.calls >= 12 or self.clock() >= self.deadline:
            raise PaymentUnverified('QDay read-only verification budget exceeded')
        self.calls += 1
        result = self.rpc.call(method, params)
        if self.clock() >= self.deadline:
            raise PaymentUnverified('QDay read-only verification budget exceeded')
        return result


def require_aevum_chain(rpc: JsonRpc) -> str:
    chain_id = rpc.call("eth_chainId", [])
    if not isinstance(chain_id, str) or chain_id.lower() != AEVUM_CHAIN_HEX:
        raise ChainMismatch(f"expected {AEVUM_CHAIN_HEX}")
    return chain_id.lower()
