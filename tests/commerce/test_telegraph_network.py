"""Read-only Telegraph network and token identification."""
import pytest

from integrations.telegraph.network_check import (
    DIAMOND, TEST_USDC, NetworkCheckError, inspect_testnet,
)


def rpc_result(method, params):
    if method == 'eth_chainId':
        return '0xaa36a7'
    if method == 'eth_getCode':
        assert params == [DIAMOND, 'latest']
        return '0x6000'
    if method == 'eth_call':
        assert params == [{'to': DIAMOND, 'data': '0x11eac855'}, 'latest']
        return '0x' + '0' * 24 + TEST_USDC[2:]
    raise AssertionError('Unexpected RPC operation')


def test_returns_chain_and_contract_evidence_without_account_claim():
    result = inspect_testnet(rpc_result)
    assert result['chain_id'] == 11155111
    assert result['token_address'] == TEST_USDC
    assert result['account_network_verified'] is False
    assert result['payment_authorized'] is False


@pytest.mark.parametrize('override', [
    {'eth_chainId': '0x1'},
    {'eth_getCode': '0x'},
    {'eth_getCode': 'nothex'},
    {'eth_call': '0x' + '0' * 64},
    {'eth_call': '0x' + 'f' * 24 + TEST_USDC[2:]},
    {'eth_call': '0x' + '0' * 23 + TEST_USDC[2:]},
])
def test_wrong_chain_or_contract_fails_closed(override):
    def rpc(method, params):
        return override[method] if method in override else rpc_result(method, params)
    with pytest.raises(NetworkCheckError):
        inspect_testnet(rpc)


def test_rpc_exception_does_not_leak_details():
    def rpc(_method, _params):
        raise RuntimeError('sensitive RPC detail')
    with pytest.raises(NetworkCheckError) as caught:
        inspect_testnet(rpc)
    assert 'sensitive RPC detail' not in str(caught.value)
    assert caught.value.__suppress_context__
