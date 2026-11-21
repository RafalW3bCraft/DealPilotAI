#!/usr/bin/env python3
"""Read-only verification of documented Telegraph Sepolia contracts."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import requests
from integrations.telegraph.network_check import NetworkCheckError, inspect_testnet

RPC_URL = 'https://ethereum-sepolia-rpc.publicnode.com'
_ALLOWED = {'eth_chainId', 'eth_getCode', 'eth_call'}


def rpc(method, params):
    if method not in _ALLOWED:
        raise ValueError('RPC method not allowed')
    with requests.post(
        RPC_URL, json={'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params},
        timeout=12, allow_redirects=False, stream=True,
    ) as response:
        if response.status_code != 200:
            raise ValueError('RPC unavailable')
        parts, size = [], 0
        for chunk in response.iter_content(chunk_size=8192):
            size += len(chunk)
            if size > 1_000_000:
                raise ValueError('Oversized RPC response')
            parts.append(chunk)
        import json
        payload = json.loads(b''.join(parts))
        if (not isinstance(payload, dict) or payload.get('jsonrpc') != '2.0'
                or payload.get('id') != 1 or 'error' in payload or 'result' not in payload):
            raise ValueError('Invalid RPC response')
        return payload['result']


def main():
    try:
        result = inspect_testnet(rpc)
    except NetworkCheckError as error:
        print(f'Network check failed: {error}', file=sys.stderr)
        return 1
    print(f"Chain ID: {result['chain_id']}")
    print(f"Diamond: {result['diamond_address']}")
    print(f"Test token: {result['token_address']}")
    print(result['trust_note'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
