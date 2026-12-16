"""Bounded public-chain observations for a reviewed plan, never wallet approval.

Only the next exact transaction may be estimated. Future contract calls cannot
be estimated honestly before their dependencies exist. L2 fee allowances and
system/proxy trust remain explicit operator-review gates. No result from this
module can be passed as a journal approval report.
"""
import time

from .callback_evidence import _number
from .verified_loop import LoopUnverified, _keccak
from .wallet_journal import (
    CHAINS, STEPS, SYSTEM, PROXY, MAX_UINT, _word, _hex, canonical_digest,
    validate_plan, verify_receipt, wallet_transaction,
)
from .wallet_rpc import WalletReadRPC

_PRICING_GETTERS = {
    '_gasPriceCoeffPer1000()':'gas_price_coefficient_per_1000',
    '_extraGas()':'extra_gas', '_maxChargeGas()':'max_charge_gas',
}


def _quantity(value):
    if not isinstance(value, str) or len(value) > 66:
        raise LoopUnverified('Bounded native RPC quantity required')
    return _number(value)


class PlanReadRPC(WalletReadRPC):
    """Exact plan estimates and official fixed-service accounting/pricing views."""
    def __init__(self, chain_id, plan, next_step):
        super().__init__(chain_id)
        self.plan = validate_plan(plan, plan['plan_sha256'])
        if type(next_step) is not int or not 0 <= next_step <= 6:
            raise ValueError('Exact bounded next-step index required')
        self.next_step = next_step

    def _validate(self, method, params):
        if method == 'eth_estimateGas':
            if (self.next_step == 6 or not isinstance(params, list) or len(params) != 1
                    or self.plan['intents'][self.next_step]['chainId'] != str(self.chain_id)
                    or params[0] != wallet_transaction(self.plan['intents'][self.next_step])):
                raise ValueError('Only the exact next reviewed intent may be estimated')
            return
        if method == 'eth_call' and isinstance(params, list) and len(params) == 2:
            target = {5318007: (SYSTEM, 'reactive'), 1301: (PROXY, 'callback')}.get(self.chain_id)
            if target:
                address, role = target
                allowed = {_keccak(signature.encode())[:10] for signature in _PRICING_GETTERS}
                allowed.update(_keccak(signature.encode())[:10] + _word(self.plan['addresses'][role])
                    for signature in ('debt(address)', 'reserves(address)'))
                if isinstance(params[0], dict) and set(params[0]) == {'to','data'} and params[0]['to'] == address and params[0]['data'] in allowed:
                    self._height(params[1])
                    return
        super()._validate(method, params)


def _prefix(plan, confirmed):
    if not isinstance(confirmed, list) or len(confirmed) > 6:
        raise ValueError('Bounded confirmed transaction prefix required')
    result = []
    for index, row in enumerate(confirmed):
        if not isinstance(row, dict) or set(row) != {'step', 'tx_hash'} or row['step'] != STEPS[index]:
            raise ValueError('Confirmed steps must be an exact ordered prefix')
        result.append({'step':row['step'], 'tx_hash':_hex(row['tx_hash'], 32)})
    return result


def observe_plan(plan, confirmed, *, readers=None, monotonic=time.monotonic, wall_clock=time.time):
    """Read all chains and fresh prefix receipts. Does not approve, send or retry.

    Reader injection is for deterministic tests/trusted internal use. The CLI
    instantiates only fixed public transports after offline plan reproduction.
    A supplied digest alone does not authenticate compiler provenance.
    """
    plan = validate_plan(plan, plan['plan_sha256'])
    confirmed = _prefix(plan, confirmed)
    index = len(confirmed)
    if readers is None:
        readers = {chain:PlanReadRPC(int(chain), plan, index) for chain in CHAINS}
    if not isinstance(readers, dict) or set(readers) != set(CHAINS):
        raise ValueError('Three fixed testnet readers required')
    started, observed = monotonic(), int(wall_clock())
    calls = 0
    def read(chain, method, params):
        nonlocal calls
        if calls >= 100 or monotonic() - started >= 60:
            raise LoopUnverified('Plan observation read budget exceeded')
        calls += 1
        result = readers[chain].call(method, params)
        if monotonic() - started >= 60:
            raise LoopUnverified('Plan observation deadline exceeded')
        return result
    class Reader:
        def __init__(self, chain):self.chain = chain
        def call(self, method, params):return read(self.chain, method, params)

    spent = dict.fromkeys(CHAINS, 0)
    for row in confirmed:
        chain = plan['intents'][STEPS.index(row['step'])]['chainId']
        receipt = verify_receipt(plan, row['step'], row['tx_hash'], Reader(chain),
            clock=monotonic, wall_clock=wall_clock)
        spent[chain] += int(receipt.total_debit_wei)
    remaining = dict.fromkeys(CHAINS, 0)
    for intent in plan['intents'][index:]:
        remaining[intent['chainId']] += int(intent['value']) + int(intent['gasLimit']) * int(intent['maxFeePerGas'])
    networks, blockers = {}, []
    def block(chain, code):blockers.append({'chain_id':chain, 'code':code})
    for chain in CHAINS:
        if _quantity(read(chain, 'eth_chainId', [])) != int(chain):
            raise LoopUnverified('Plan observation returned another chain')
        height = _quantity(read(chain, 'eth_blockNumber', []))
        header = read(chain, 'eth_getBlockByNumber', [hex(height), False])
        if not isinstance(header, dict) or _quantity(header['number']) != height:
            raise LoopUnverified('Matching observation header required')
        block_hash = _hex(header['hash'], 32)
        balance = _quantity(read(chain, 'eth_getBalance', [plan['actor'], 'latest']))
        latest = _quantity(read(chain, 'eth_getTransactionCount', [plan['actor'], 'latest']))
        pending = _quantity(read(chain, 'eth_getTransactionCount', [plan['actor'], 'pending']))
        code = read(chain, 'eth_getCode', [plan['actor'], hex(height)])
        if not isinstance(code, str) or (code != '0x' and not _hex(code)):
            raise LoopUnverified('Valid EOA code observation required')
        future = [tx for tx in plan['intents'][index:] if tx['chainId'] == chain]
        expected = int(future[0]['nonce']) if future else max(int(tx['nonce']) for tx in plan['intents'] if tx['chainId'] == chain) + 1
        if code != '0x':block(chain, 'wallet-is-not-an-empty-code-EOA')
        if latest != pending or pending != expected:block(chain, 'nonce-conflict-or-pending-transaction')
        if balance < remaining[chain]:block(chain, 'insufficient-native-execution-budget')
        if spent[chain] + remaining[chain] > int(plan['approvedMaximumCostWei'][chain]):block(chain, 'retained-aggregate-cap-exceeded')
        network = dict(chain_id=int(chain), block_number=height, block_hash=block_hash,
            native_wei=str(balance), latest_nonce=str(latest), pending_nonce=str(pending),
            expected_nonce=str(expected), empty_eoa=code == '0x',
            prior_spent_wei=str(spent[chain]), remaining_execution_max_wei=str(remaining[chain]))
        if chain in {'5318007', '1301'}:
            address, role = (SYSTEM, 'reactive') if chain == '5318007' else (PROXY, 'callback')
            raw = read(chain, 'eth_getCode', [address, hex(height)])
            if raw == '0x':
                block(chain, 'system-or-proxy-code-missing')
                runtime_hash = None
            else:
                raw = _hex(raw)
                runtime_hash = _keccak(bytes.fromhex(raw[2:]))
            debt = int(_hex(read(chain, 'eth_call', [{'to':address,
                'data':_keccak(b'debt(address)')[:10] + _word(plan['addresses'][role])}, hex(height)]), 32), 16)
            if debt:block(chain, 'outstanding-protocol-debt')
            reserves = int(_hex(read(chain, 'eth_call', [{'to':address,
                'data':_keccak(b'reserves(address)')[:10] + _word(plan['addresses'][role])}, hex(height)]), 32), 16)
            pricing = {name:str(int(_hex(read(chain, 'eth_call', [{'to':address,
                'data':_keccak(signature.encode())[:10]}, hex(height)]), 32), 16))
                for signature,name in _PRICING_GETTERS.items()}
            network.update(service_address=address, observed_service_runtime_hash=runtime_hash,
                debt_wei=str(debt), reserves_wei=str(reserves), pricing=pricing)
        networks[chain] = network
    estimate = {'performed':False, 'reason':'blocking-chain-observations' if blockers else 'all-steps-already-confirmed'}
    if not blockers and index < 6:
        intent = plan['intents'][index]
        gas = _quantity(read(intent['chainId'], 'eth_estimateGas', [wallet_transaction(intent)]))
        if not 21000 <= gas <= int(intent['gasLimit']):block(intent['chainId'], 'gas-estimate-outside-reviewed-limit')
        estimate = {'performed':True, 'step':intent['step'], 'gas':str(gas),
            'reviewed_gas_limit':intent['gasLimit'], 'future_steps_estimated':False}
    # Recheck every observed block and nonce. This is still a time-bounded
    # observation, not an atomic snapshot or a guarantee about future inclusion.
    for chain, network in networks.items():
        header = read(chain, 'eth_getBlockByNumber', [hex(network['block_number']), False])
        if not isinstance(header, dict) or _hex(header['hash'], 32) != network['block_hash']:
            raise LoopUnverified('Observation block was reorganized')
        if _quantity(read(chain, 'eth_getTransactionCount', [plan['actor'], 'pending'])) != int(network['pending_nonce']):
            block(chain, 'nonce-changed-during-observation')
    if any(int(value) > MAX_UINT for value in spent.values()):raise LoopUnverified('Invalid aggregate debit')
    record = dict(format_version=1, kind='unapproved-deployment-preflight-observations',
        plan_sha256=plan['plan_sha256'], observed_at=observed, expires_at=observed + 60,
        next_step=STEPS[index] if index < 6 else None, verified_prior_steps=confirmed,
        networks=networks, next_execution_estimate=estimate, blockers=blockers, read_count=calls,
        status='BLOCKED' if blockers else 'REVIEW_REQUIRED', signing_enabled=False,
        manual_review_required=['Current L2 data/operator fees and aggregate allowance; execution budgets exclude unobserved future surcharges',
            'Official system/proxy implementation, configuration and current service state; observed code hashes are not trusted pins',
            'Explicit exact-step wallet approval; future gas estimates must be refreshed after each receipt',
            'Reproduce compiler provenance and verify identity/authority; these observations are not a journal approval report'])
    record['evidence_sha256'] = canonical_digest(record)
    return record
