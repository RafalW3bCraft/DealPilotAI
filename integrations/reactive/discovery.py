"""Bounded testnet log discovery; candidates are not verified chain evidence.

No signing, wallet, spending, model calls, retries or public route. All readers
used by a foreground run (including receipt/post-model verification) must share
one ReadBudget. Its deadline is soft: transport I/O has its own five-second bound.
"""
import json
import math
import threading
import time
from urllib.request import Request

from .callback_evidence import HANDLED_TOPIC, _hex, _number
from .runtime import PublicTestnetRPC, READS, _object, _nonfinite, _finite_float
from .verified_loop import Deployment, LogRef, LoopPolicy, LoopUnverified, _keccak

TOPICS = {
    'origin': _keccak(b'PriceGuardTripped(bytes32,uint256,uint256)'),
    'reactive': _keccak(b'CallbackRequested(bytes32,uint256,uint256)'),
    'destination': HANDLED_TOPIC,
}


class ReadBudgetExceeded(LoopUnverified):
    """Scheduling budget exhausted, not evidence of an invalid chain event."""


def _range(first, last):
    if (type(first) is not int or type(last) is not int
            or not 0 <= first <= last < 2**63 or last - first >= 100):
        raise LoopUnverified('At most 100 explicit blocks required')


class ReadBudget:
    """One foreground scheduling/read budget; failed RPC attempts also count."""
    def __init__(self, *, limit=500, seconds=900, clock=time.monotonic):
        if (type(limit) is not int or not 1 <= limit <= 500
                or type(seconds) not in (int, float) or not math.isfinite(seconds)
                or not 0 < seconds <= 900):
            raise ValueError('Bounded foreground read budget required')
        self.limit, self.clock, self.deadline = limit, clock, clock() + seconds
        self._calls, self._lock = 0, threading.Lock()

    @property
    def calls(self):
        with self._lock:
            return self._calls

    @property
    def remaining(self):
        return self.limit - self.calls

    def wrap(self, rpc):
        budget = self
        class Reader:
            def call(self, method, params):
                with budget._lock:
                    if (method not in READS | {'eth_getLogs'} or not isinstance(params, list)
                            or budget._calls >= budget.limit or budget.clock() >= budget.deadline):
                        raise ReadBudgetExceeded('Foreground read budget exceeded')
                    budget._calls += 1
                result = rpc.call(method, params)
                if budget.clock() >= budget.deadline:
                    raise ReadBudgetExceeded('Foreground read budget exceeded')
                return result
        return Reader()


class DiscoveryRPC(PublicTestnetRPC):
    """Fixed official endpoint plus one exact contract/event log filter.

    The original receipt transport's method allowlist is unchanged. Redirects,
    arbitrary hosts, unbounded/latest ranges and unfiltered log queries fail.
    """
    def __init__(self, deployment, role):
        if not isinstance(deployment, Deployment) or role not in TOPICS:
            raise ValueError('Reviewed deployment and event role required')
        super().__init__(deployment.chain_id)
        self.contract, self.topic = deployment.contract, TOPICS[role]

    def call(self, method, params):
        if method != 'eth_getLogs':
            return super().call(method, params)
        try:
            if not isinstance(params, list) or len(params) != 1 or not isinstance(params[0], dict):
                raise ValueError('filter shape')
            query = params[0]
            if set(query) != {'address', 'topics', 'fromBlock', 'toBlock'}:
                raise ValueError('filter fields')
            _range(_number(query['fromBlock']), _number(query['toBlock']))
            if (_hex(query['address'], 20) != self.contract or not isinstance(query['topics'], list)
                    or not 1 <= len(query['topics']) <= 4
                    or any(not isinstance(topic, str) for topic in query['topics'])
                    or [_hex(topic, 32) for topic in query['topics']][0] != self.topic):
                raise ValueError('contract/topic scope')
            request = Request(self.url, data=json.dumps(dict(jsonrpc='2.0', id=1, method=method, params=params)).encode(),
                headers={'Content-Type': 'application/json', 'Accept': 'application/json',
                         'User-Agent': 'DealPilotAI/reactive-discovery-read-only'})
            with self.opener.open(request, timeout=5) as response:
                raw = response.read(1_048_577)
            if len(raw) > 1_048_576:
                raise ValueError('response size')
            body = json.loads(raw, object_pairs_hook=_object,
                              parse_constant=_nonfinite, parse_float=_finite_float)
            # Python versions differ in their JSON recursion acceptance.
            pending = [(body, 1)]
            while pending:
                value, depth = pending.pop()
                if isinstance(value, (dict, list)):
                    if depth > 32:
                        raise ValueError('response depth')
                    pending.extend((child, depth + 1) for child in
                        (value.values() if isinstance(value, dict) else value))
            if (not isinstance(body, dict) or body.get('jsonrpc') != '2.0'
                    or type(body.get('id')) is not int or body['id'] != 1 or 'error' in body
                    or not isinstance(body.get('result'), list) or len(body['result']) > 500):
                raise ValueError('response envelope')
            return body['result']
        except Exception:
            raise LoopUnverified('Bounded testnet log discovery unavailable or malformed') from None


def checked_logs(reader, deployment, role, first, last, indexed=()):
    """Validate filter provenance, not canonical receipts, runtime or finality."""
    _range(first, last)
    if _number(reader.call('eth_chainId', [])) != deployment.chain_id:
        raise LoopUnverified('Unexpected discovery chain')
    topics = [TOPICS[role], *indexed]
    rows = reader.call('eth_getLogs', [dict(address=deployment.contract, topics=topics,
                                         fromBlock=hex(first), toBlock=hex(last))])
    if not isinstance(rows, list) or len(rows) > 500:
        raise LoopUnverified('Bounded discovery logs required')
    expected_count = {'origin': 2, 'reactive': 3, 'destination': 4}[role]
    result, identities = [], set()
    for row in rows:
        try:
            if (not isinstance(row, dict) or _hex(row['address'], 20) != deployment.contract
                    or row['removed'] is not False or not isinstance(row['topics'], list)
                    or len(row['topics']) != expected_count
                    or [_hex(topic, 32) for topic in row['topics'][:len(topics)]] != topics
                    or not first <= _number(row['blockNumber']) <= last):
                raise ValueError('log scope')
            _hex(row['blockHash'], 32)
            ref = LogRef(row['transactionHash'], _number(row['logIndex']))
            _number(row['transactionIndex'])
            _hex(row['data'], 32 if role == 'reactive' else 64)
            identity = (ref.tx_hash, ref.log_index)
            if identity in identities:
                raise ValueError('duplicate log')
            identities.add(identity)
            result.append(row)
        except Exception:
            raise LoopUnverified('Discovery log provenance mismatch') from None
    return result


def correlate_candidate(policy, event, readers, windows):
    """Find indexed candidates in two reviewed windows; caller MUST verify_loop.

    Absence is pending, never a failed on-chain transaction or retry authority.
    This function alone never proves that any of these contracts is deployed.
    """
    try:
        if (not isinstance(policy, LoopPolicy) or not isinstance(readers, (tuple, list))
                or len(readers) != 3 or not isinstance(windows, dict)
                or set(windows) != {'reactive', 'destination'}
                or _hex(event['contract'], 20) != policy.origin.contract):
            raise ValueError('configured correlation required')
        origin = LogRef(event['tx_hash'], event['log_index'])
        block_hash = _hex(event['block_hash'], 32)
        event_id = _keccak(b''.join(value.to_bytes(32, 'big') for value in (
            policy.origin.chain_id, int(block_hash, 16), int(origin.tx_hash, 16), origin.log_index)))
        middle = checked_logs(readers[1], policy.reactive, 'reactive', *windows['reactive'],
                              indexed=(event_id, origin.tx_hash))
        if not middle:
            return None
        last = checked_logs(readers[2], policy.destination, 'destination', *windows['destination'],
            indexed=(event_id, '0x' + '00' * 12 + policy.reactive.contract[2:]))
        if not last:
            return None
        if len(middle) != 1 or len(last) != 1:
            raise ValueError('ambiguous candidates')
        return (origin, LogRef(middle[0]['transactionHash'], _number(middle[0]['logIndex'])),
                LogRef(last[0]['transactionHash'], _number(last[0]['logIndex'])))
    except LoopUnverified:
        raise
    except Exception:
        raise LoopUnverified('Configured correlation unavailable or malformed') from None


def discover_origins(operations, grant_id, policy, reader, *, start_block, sku_hashes):
    """Queue selected origin hints and advance its cursor in one store transaction.

    At most 88 new blocks plus 12 overlapping blocks; the receipt verifier is
    still mandatory before dispatch. A malformed/truncated response never moves
    the cursor. Exact SKU mappings come from retained operator policy, not users.
    """
    if (not isinstance(policy, LoopPolicy) or type(start_block) is not int
            or not 0 <= start_block < 2**63 or not isinstance(sku_hashes, (set, frozenset))
            or not 1 <= len(sku_hashes) <= 20):
        raise ValueError('Bounded origin deployment scope required')
    selected = {_hex(sku, 32) for sku in sku_hashes}
    cursor = operations.cursor(grant_id, policy.origin.chain_id)
    cursor = start_block if cursor is None else cursor
    if type(cursor) is not int or not start_block <= cursor < 2**63:
        raise LoopUnverified('Stored origin cursor conflicts with deployment start')
    head = _number(reader.call('eth_blockNumber', []))
    next_block = min(cursor + 88, head - policy.origin.confirmations + 2)
    if next_block <= cursor:
        return []
    first = max(start_block, cursor - 12)
    logs = checked_logs(reader, policy.origin, 'origin', first, next_block - 1)
    events = []
    for row in logs:
        if _hex(row['topics'][1], 32) in selected:
            events.append(dict(contract=policy.origin.contract, tx_hash=_hex(row['transactionHash'], 32),
                log_index=_number(row['logIndex']), block_hash=_hex(row['blockHash'], 32),
                block_number=_number(row['blockNumber'])))
    return operations.discover(grant_id, policy.origin.chain_id,
        expected_cursor=cursor, next_block=next_block, events=events, overlap_blocks=12)
