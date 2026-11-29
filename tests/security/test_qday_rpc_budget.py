"""Bounded verification transport; no network or transaction execution."""
from io import BytesIO

import pytest

from integrations.aevum.errors import PaymentUnverified
from integrations.aevum.rpc import JsonRpc, ReadBudget


def test_budget_blocks_writes_excess_calls_and_elapsed_results():
    now = [0]
    class RPC:
        calls = 0
        def call(self, method, params):
            self.calls += 1
            return '0xabe5'
    rpc = RPC()
    budget = ReadBudget(rpc, clock=lambda: now[0])
    with pytest.raises(PaymentUnverified): budget.call('eth_sendRawTransaction', ['secret'])
    assert rpc.calls == 0
    for _ in range(12): assert budget.call('eth_chainId', []) == '0xabe5'
    with pytest.raises(PaymentUnverified): budget.call('eth_chainId', [])
    assert rpc.calls == 12
    budget = ReadBudget(rpc, clock=lambda: now[0])
    now[0] = 20
    with pytest.raises(PaymentUnverified): budget.call('eth_chainId', [])
    assert rpc.calls == 12
    class Slow:
        def call(self, method, params):
            now[0] += 21
            return 'too late'
    with pytest.raises(PaymentUnverified): ReadBudget(Slow(), clock=lambda: now[0]).call('eth_chainId', [])


@pytest.mark.parametrize('body', [b'x'*101, b'\xff', b'{', b'[]', b'{"error":{"code":1}}'])
def test_bounded_rpc_rejects_oversized_unreadable_and_error_responses(monkeypatch, body):
    monkeypatch.setattr('integrations.aevum.rpc.urlopen', lambda *args, **kwargs: BytesIO(body))
    with pytest.raises(PaymentUnverified):
        JsonRpc('https://rpc-test.qday.info', max_response_bytes=100).call('eth_chainId', [])


def test_bounded_rpc_reads_and_parses_a_valid_response(monkeypatch):
    monkeypatch.setattr('integrations.aevum.rpc.urlopen', lambda *args, **kwargs: BytesIO(b'{"result":"0xabe5"}'))
    assert JsonRpc('https://rpc-test.qday.info', max_response_bytes=100).call('eth_chainId', []) == '0xabe5'


@pytest.mark.parametrize('limit', [True, 0, -1, 2_097_153, 1.5])
def test_response_cap_requires_a_bounded_integer(limit):
    with pytest.raises(ValueError): JsonRpc('https://rpc-test.qday.info', max_response_bytes=limit)
