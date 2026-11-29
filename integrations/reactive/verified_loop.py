"""Read-only origin → Lasna request → destination correlation for PriceGuard.

RPC clients, addresses and runtime hashes are trusted operator configuration.
Hash equality does not audit bytecode, proxy implementations or an RPC operator.
L2 confirmations are not L1 finality. This module neither deploys nor signs.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
import time

from .callback_evidence import CallbackEvidence, HANDLED_TOPIC, TEST_CHAINS, _hex, _number

LASNA = 5318007


class LoopUnverified(ValueError):
    """One of the three required legs is missing, inconsistent or untrusted."""


def _keccak(raw):
    # Optional, separately pinned dependency. hashlib.sha3_256 is NOT Ethereum Keccak.
    from eth_hash.auto import keccak
    return '0x' + keccak(raw).hex()


@dataclass(frozen=True)
class Deployment:
    chain_id: int
    contract: str
    runtime_hash: str
    confirmations: int

    def __post_init__(self):
        if (type(self.chain_id) is not int or self.chain_id not in TEST_CHAINS | {LASNA}
                or type(self.confirmations) is not int or not 1 <= self.confirmations <= 10000):
            raise ValueError('Invalid testnet deployment policy')
        object.__setattr__(self, 'contract', _hex(self.contract, 20))
        object.__setattr__(self, 'runtime_hash', _hex(self.runtime_hash, 32))
        if self.contract == '0x' + '00' * 20 or self.runtime_hash == '0x' + '00' * 32:
            raise ValueError('Nonzero deployment and reviewed runtime hash required')


@dataclass(frozen=True)
class LogRef:
    tx_hash: str
    log_index: int

    def __post_init__(self):
        object.__setattr__(self, 'tx_hash', _hex(self.tx_hash, 32))
        if type(self.log_index) is not int or not 0 <= self.log_index < 2**63:
            raise ValueError('Invalid receipt log index')


@dataclass(frozen=True)
class LoopPolicy:
    origin: Deployment
    reactive: Deployment
    destination: Deployment

    def __post_init__(self):
        if (any(not isinstance(item, Deployment) for item in (self.origin, self.reactive, self.destination))
                or self.reactive.chain_id != LASNA
                or any(item.chain_id not in TEST_CHAINS or item.confirmations < 12
                       for item in (self.origin, self.destination))):
            raise ValueError('Lasna and confirmed supported L2 testnets required')

    @property
    def digest(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True, separators=(',', ':')).encode()).hexdigest()


@dataclass(frozen=True)
class VerifiedLoop:
    policy_digest: str
    origin: LogRef
    reactive: LogRef
    callback: CallbackEvidence
    origin_block_hash: str
    reactive_block_hash: str


def _canonical(rpc, height, block_hash, tx_hash, tx_index):
    block = rpc.call('eth_getBlockByNumber', [hex(height), False])
    if (not isinstance(block, dict) or _number(block['number']) != height
            or _hex(block['hash'], 32) != block_hash or not isinstance(block['transactions'], list)
            or tx_index >= len(block['transactions']) or _hex(block['transactions'][tx_index], 32) != tx_hash):
        raise LoopUnverified('Receipt block is not canonical')


def _log(rpc, deployment, ref):
    if _number(rpc.call('eth_chainId', [])) != deployment.chain_id:
        raise LoopUnverified('Unexpected chain')
    receipt = rpc.call('eth_getTransactionReceipt', [ref.tx_hash])
    if (not isinstance(receipt, dict) or _hex(receipt['transactionHash'], 32) != ref.tx_hash
            or _number(receipt['status']) != 1):
        raise LoopUnverified('Successful matching receipt required')
    block_hash, height, tx_index = _hex(receipt['blockHash'], 32), _number(receipt['blockNumber']), _number(receipt['transactionIndex'])
    _canonical(rpc, height, block_hash, ref.tx_hash, tx_index)
    confirmations = _number(rpc.call('eth_blockNumber', [])) - height + 1
    if confirmations < deployment.confirmations:
        raise LoopUnverified('Confirmation policy not met')
    code = rpc.call('eth_getCode', [deployment.contract, hex(height)])
    if (not isinstance(code, str) or not re.fullmatch(r'0x(?:[0-9a-fA-F]{2}){1,65536}', code)
            or _keccak(bytes.fromhex(code[2:])) != deployment.runtime_hash):
        raise LoopUnverified('Reviewed deployed runtime required')
    if not isinstance(receipt['logs'], list) or len(receipt['logs']) > 4096:
        raise LoopUnverified('Bounded receipt logs required')
    matching = [log for log in receipt['logs'] if isinstance(log, dict)
                and _number(log['logIndex']) == ref.log_index]
    if len(matching) != 1:
        raise LoopUnverified('Unique matching log required')
    log = matching[0]
    if (_hex(log['address'], 20) != deployment.contract or log['removed'] is not False
            or _hex(log['transactionHash'], 32) != ref.tx_hash or _hex(log['blockHash'], 32) != block_hash
            or _number(log['blockNumber']) != height or _number(log['transactionIndex']) != tx_index):
        raise LoopUnverified('Log provenance mismatch')
    return log, (height, block_hash, ref.tx_hash, tx_index), confirmations


class _Budget:
    """Shared soft deadline and read-count cap. Transport must also bound bytes/time."""
    def __init__(self, deadline, clock):
        self.deadline, self.clock, self.calls = deadline, clock, 0

    def wrap(self, rpc):
        budget = self
        class Reader:
            def call(self, method, params):
                if (method not in {'eth_chainId', 'eth_getTransactionReceipt', 'eth_getBlockByNumber',
                                  'eth_blockNumber', 'eth_getCode'}
                        or budget.calls >= 24 or budget.clock() >= budget.deadline):
                    raise LoopUnverified('Read-only verification budget exceeded')
                budget.calls += 1
                result = rpc.call(method, params)
                if budget.clock() >= budget.deadline:
                    raise LoopUnverified('Read-only verification budget exceeded')
                return result
        return Reader()


def verify_loop(policy, rpcs, refs, *, clock=time.monotonic):
    """Correlate exact logs from three independently configured, bounded RPC clients.

    Runtime pins must represent reviewed immutable PriceGuard contracts. A caller
    cannot supply arbitrary deployment addresses as proof. Read results establish
    observed canonical evidence only, never permanent chain finality or payment.
    """
    if (not isinstance(policy, LoopPolicy) or not isinstance(rpcs, (tuple, list)) or len(rpcs) != 3
            or not isinstance(refs, (tuple, list)) or len(refs) != 3
            or any(not isinstance(ref, LogRef) for ref in refs)):
        raise LoopUnverified('Three configured legs and log references required')
    try:
        budget = _Budget(clock() + 30, clock)
        readers = tuple(budget.wrap(rpc) for rpc in rpcs)
        deployments = (policy.origin, policy.reactive, policy.destination)
        legs = [_log(rpc, deployment, ref) for rpc, deployment, ref in zip(readers, deployments, refs)]
        origin, middle, last = (leg[0] for leg in legs)
        origin_topics, middle_topics, last_topics = (log['topics'] for log in (origin, middle, last))
        if (not isinstance(origin_topics, list) or len(origin_topics) != 2
                or _hex(origin_topics[0], 32) != _keccak(b'PriceGuardTripped(bytes32,uint256,uint256)')
                or not isinstance(middle_topics, list) or len(middle_topics) != 3
                or _hex(middle_topics[0], 32) != _keccak(b'CallbackRequested(bytes32,uint256,uint256)')
                or not isinstance(last_topics, list) or len(last_topics) != 4
                or _hex(last_topics[0], 32) != HANDLED_TOPIC):
            raise LoopUnverified('Unexpected PriceGuard event signatures')
        origin_block_hash = legs[0][1][1]
        event_id = _keccak(b''.join(value.to_bytes(32, 'big') for value in (
            policy.origin.chain_id, int(origin_block_hash, 16), int(refs[0].tx_hash, 16), refs[0].log_index)))
        sku = _hex(origin_topics[1], 32)
        data = _hex(origin['data'], 64)
        reference, observed = int(data[2:66], 16), int(data[66:], 16)
        if (observed <= reference or _hex(middle_topics[1], 32) != event_id
                or _hex(middle_topics[2], 32) != refs[0].tx_hash
                or int(_hex(middle['data'], 32), 16) != refs[0].log_index
                or _hex(last_topics[1], 32) != event_id or _hex(last_topics[3], 32) != sku
                or _hex(last_topics[2], 32) != '0x' + '00' * 12 + policy.reactive.contract[2:]
                or _hex(last['data'], 64) != data):
            raise LoopUnverified('Origin, request and callback are not correlated')
        # Recheck ALL canonical blocks after the other chains have been queried.
        for rpc, (_, canonical, _) in zip(readers, legs):
            _canonical(rpc, *canonical)
        callback = CallbackEvidence(refs[2].tx_hash, legs[2][1][1], refs[2].log_index,
            event_id, sku, reference, observed, legs[2][2])
        return VerifiedLoop(policy.digest, refs[0], refs[1], callback, origin_block_hash, legs[1][1][1])
    except LoopUnverified:
        raise
    except Exception:
        raise LoopUnverified('Loop evidence is unavailable or malformed') from None
