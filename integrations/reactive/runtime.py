"""Strict operator manifest and bounded, read-only public testnet transport."""
import json
import math
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .verified_loop import Deployment, LoopPolicy, LoopUnverified

# Official network documentation links are in REACTIVE_WORKFLOW.md.
ENDPOINTS = {84532: 'https://sepolia.base.org', 1301: 'https://sepolia.unichain.org',
             5318007: 'https://lasna-rpc.rnk.dev/'}
READS = frozenset({'eth_chainId', 'eth_getTransactionReceipt', 'eth_getBlockByNumber',
                  'eth_blockNumber', 'eth_getCode'})


def _nonfinite(_):
    raise ValueError('Non-finite RPC number')


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError('Non-finite RPC number')
    return result


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise LoopUnverified('RPC redirects are not allowed')


class PublicTestnetRPC:
    """No custom URL, credential, signing, write method or automatic retry."""
    def __init__(self, chain_id):
        if type(chain_id) is not int or chain_id not in ENDPOINTS:
            raise ValueError('Supported public testnet required')
        self.url = ENDPOINTS[chain_id]
        self.opener = build_opener(_NoRedirect())

    def call(self, method, params):
        if method not in READS or not isinstance(params, list):
            raise LoopUnverified('Only read-only receipt verification is allowed')
        request = Request(self.url, data=json.dumps(dict(jsonrpc='2.0', id=1, method=method, params=params)).encode(),
            headers={'Content-Type': 'application/json', 'Accept': 'application/json',
                     'User-Agent': 'DealPilotAI/reactive-read-only'})
        try:
            with self.opener.open(request, timeout=5) as response:
                raw = response.read(1_048_577)
            if len(raw) > 1_048_576:
                raise ValueError('oversized response')
            body = json.loads(raw, object_pairs_hook=_object,
                              parse_constant=_nonfinite, parse_float=_finite_float)
            if (not isinstance(body, dict) or body.get('jsonrpc') != '2.0' or type(body.get('id')) is not int
                    or body['id'] != 1 or 'error' in body or 'result' not in body):
                raise ValueError('invalid envelope')
            return body['result']
        except Exception:
            raise LoopUnverified('Public testnet RPC unavailable or malformed') from None


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate manifest field')
        result[key] = value
    return result


def load_manifest(path, *, require_grant=False):
    """Read a bounded operator file. There are no invented default deployments."""
    try:
        with Path(path).open('rb') as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError('oversized manifest')
        data = json.loads(raw, object_pairs_hook=_object)
        expected = {'version', 'policy', 'grant'} if require_grant else {'version', 'policy'}
        if (not isinstance(data, dict) or set(data) not in (expected, {'version', 'policy', 'grant'})
                or type(data['version']) is not int or data['version'] != 1
                or not isinstance(data['policy'], dict)
                or set(data['policy']) != {'origin', 'reactive', 'destination'}):
            raise ValueError('manifest shape')
        deployments = []
        for role in ('origin', 'reactive', 'destination'):
            deployment = data['policy'][role]
            if not isinstance(deployment, dict) or set(deployment) != {'chain_id', 'contract', 'runtime_hash', 'confirmations'}:
                raise ValueError('deployment shape')
            deployments.append(Deployment(**deployment))
        policy = LoopPolicy(*deployments)
        grant = None
        if 'grant' in data:
            from commerce.reactive_advice import AdviceGrant
            if not isinstance(data['grant'], dict) or set(data['grant']) != {
                    'actor', 'organization_id', 'sku_bindings', 'expires_at', 'max_daily_calls'}:
                raise ValueError('grant shape')
            grant = AdviceGrant(**data['grant'])
        return policy, grant
    except Exception:
        raise ValueError('Invalid bounded operator Reactive manifest') from None
