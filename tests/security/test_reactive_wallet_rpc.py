"""Fixed-wallet RPC adapter; synthetic HTTP responses, no actual endpoints."""
import json
from types import SimpleNamespace

import pytest

from integrations.reactive.wallet_rpc import WalletReadRPC
from integrations.reactive.verified_loop import LoopUnverified,_keccak
from tests.security.test_reactive_runtime import Reply

HASH='0x'+'11'*32


def reader(raw=b'{"jsonrpc":"2.0","id":1,"result":null}'):
    rpc=WalletReadRPC(84532);calls=[]
    def opened(request,timeout):calls.append((request,timeout));return Reply(raw)
    rpc.opener=SimpleNamespace(open=opened)
    return rpc,calls


def test_transaction_lookup_uses_fixed_host_and_no_signing_or_credentials():
    rpc,calls=reader()
    assert rpc.call('eth_getTransactionByHash',[HASH]) is None
    assert calls[0][0].full_url=='https://sepolia.base.org' and calls[0][1]==5
    assert 'Authorization' not in calls[0][0].headers
    for method in ['eth_sendTransaction','eth_sendRawTransaction','eth_sign','personal_sign','debug_traceTransaction']:
        with pytest.raises(LoopUnverified):rpc.call(method,[])
    assert len(calls)==1


def test_fixed_wallet_balance_and_pending_nonce_reads_are_available_for_preflight():
    rpc,calls=reader(b'{"jsonrpc":"2.0","id":1,"result":"0x0"}')
    address='0x'+'11'*20
    assert rpc.call('eth_getBalance',[address,'latest'])=='0x0'
    assert rpc.call('eth_getTransactionCount',[address,'pending'])=='0x0'
    assert len(calls)==2
    with pytest.raises(LoopUnverified):rpc.call('eth_getBalance',[address,'pending'])


@pytest.mark.parametrize('chain',[1,True,'https://localhost/secret',8453])
def test_custom_or_mainnet_chain_not_accepted(chain):
    with pytest.raises(ValueError):WalletReadRPC(chain)


@pytest.mark.parametrize('method,params',[
    ('eth_getTransactionByHash',['bad']),('eth_getTransactionReceipt',[HASH,HASH]),
    ('eth_chainId',[1]),('eth_getBlockByNumber',['latest',True]),
    ('eth_getCode',['0x'+'11'*20,'pending']),
    ('eth_call',[{'to':'0x'+'11'*20,'data':'0x12345678'},'0x1']),
])
def test_malformed_or_broad_reads_rejected_before_http(method,params):
    rpc,calls=reader()
    with pytest.raises(LoopUnverified):rpc.call(method,params)
    assert calls==[]


def test_only_documented_block_specific_operator_fee_getters_are_callable():
    rpc,calls=reader()
    for signature in ['operatorFeeScalar()','operatorFeeConstant()']:
        assert rpc.call('eth_call',[{'to':'0x4200000000000000000000000000000000000015',
            'data':_keccak(signature.encode())[:10]},'0x64']) is None
    assert len(calls)==2


@pytest.mark.parametrize('raw',[b'{}',b'\xff',b' '*1_048_577,
    b'{"jsonrpc":"2.0","id":true,"result":null}',
    b'{"jsonrpc":"2.0","id":1,"result":null,"result":null}',
    b'{"jsonrpc":"2.0","id":1,"result":NaN}',
    b'{"jsonrpc":"2.0","id":1,"error":{"message":"private-diagnostic"}}',
    json.dumps({'jsonrpc':'2.0','id':1,'result':[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[0]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]}).encode()])
def test_malformed_oversized_and_deep_json_is_sanitized(raw):
    rpc,_=reader(raw)
    with pytest.raises(LoopUnverified) as error:rpc.call('eth_getTransactionByHash',[HASH])
    assert 'private-diagnostic' not in str(error.value)
