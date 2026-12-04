"""Public-chain observation logic with synthetic RPCs; no live evidence."""
from copy import deepcopy

import pytest

from integrations.reactive.plan_preflight import observe_plan
from integrations.reactive.wallet_journal import CHAINS, STEPS, SYSTEM, PROXY, WalletJournal, canonical_digest
from integrations.reactive.verified_loop import _keccak
from tests.commerce.test_reactive_wallet import plan, receipt_rpc, HASH


class RPC:
    def __init__(self, chain, p, prefix=0):
        self.chain, self.plan, self.calls = chain, p, []
        future = [row for row in p['intents'][prefix:] if row['chainId'] == chain]
        self.nonce = int(future[0]['nonce']) if future else max(int(row['nonce']) for row in p['intents'] if row['chainId'] == chain) + 1
        self.balance, self.pending_delta, self.debt, self.gas = 10**9, 0, 0, 30000
        self.wallet_code, self.service_code = '0x', '0x6000'
        self.bad_chain = self.reorg = self.nonce_changes = False
        self.prefix_rpc = receipt_rpc(p)[0] if prefix and chain == '84532' else None
        self.headers = self.pendings = 0

    def call(self, method, params):
        self.calls.append((method, deepcopy(params)))
        if method == 'eth_chainId':return hex(1 if self.bad_chain else int(self.chain))
        if method == 'eth_blockNumber':return '0x80'
        if method in {'eth_getTransactionByHash', 'eth_getTransactionReceipt'}:
            assert self.prefix_rpc is not None
            return self.prefix_rpc.call(method, params)
        if method == 'eth_getBlockByNumber':
            if params[0] == '0x64':return self.prefix_rpc.call(method, params)
            self.headers += 1
            return {'number':params[0], 'hash':'0x' + ('cc' if self.reorg and self.headers > 1 else 'bb')*32,
                'transactions':[]}
        if method == 'eth_getBalance':return hex(self.balance)
        if method == 'eth_getTransactionCount':
            if params[1] == 'pending':
                self.pendings += 1
                return hex(self.nonce + self.pending_delta + (1 if self.nonce_changes and self.pendings > 1 else 0))
            return hex(self.nonce)
        if method == 'eth_getCode':
            if params[0] == self.plan['actor']:return self.wallet_code
            return self.service_code
        if method == 'eth_call':
            values = {'debt(address)':self.debt, 'reserves(address)':0,
                '_gasPriceCoeffPer1000()':1000, '_extraGas()':100000, '_maxChargeGas()':50000}
            return next('0x' + f'{value:064x}' for signature,value in values.items()
                if params[0]['data'].startswith(_keccak(signature.encode())[:10]))
        if method == 'eth_estimateGas':return hex(self.gas)
        pytest.fail('Unexpected/write RPC method: ' + method)


def setup(prefix=0):
    p = plan()
    return p, {chain:RPC(chain, p, prefix) for chain in CHAINS}


def test_observed_chain_state_never_becomes_wallet_approval(tmp_path):
    p, readers = setup()
    result = observe_plan(p, [], readers=readers)
    assert result['status'] == 'REVIEW_REQUIRED' and result['signing_enabled'] is False
    assert result['next_step'] == 'deploy-origin'
    assert result['next_execution_estimate'] == {'performed':True, 'step':'deploy-origin',
        'gas':'30000', 'reviewed_gas_limit':'100000', 'future_steps_estimated':False}
    assert len(result['manual_review_required']) == 4 and result['read_count'] < 100
    assert result['evidence_sha256'] == canonical_digest({k:v for k,v in result.items() if k != 'evidence_sha256'})
    store = WalletJournal(tmp_path/'journal.sqlite')
    row = store.prepare('verified-owner', p, approved_plan_sha256=p['plan_sha256'])
    with pytest.raises(ValueError):
        store.approve_preflight('verified-owner', row['id'], result, approved_plan_sha256=p['plan_sha256'])
    assert store.get('verified-owner', row['id'])['signing_enabled'] is False


@pytest.mark.parametrize('change,code', [
    ('balance', 'insufficient-native-execution-budget'),
    ('pending', 'nonce-conflict-or-pending-transaction'),
    ('wallet_code', 'wallet-is-not-an-empty-code-EOA'),
    ('debt', 'outstanding-protocol-debt'),
    ('service_code', 'system-or-proxy-code-missing'),
])
def test_blocking_observations_are_retained_and_skip_estimation(change, code):
    p, readers = setup(); rpc = readers['5318007']
    if change == 'balance':rpc.balance = 0
    elif change == 'pending':rpc.pending_delta = 1
    elif change == 'wallet_code':rpc.wallet_code = '0x6000'
    elif change == 'debt':rpc.debt = 1
    else:rpc.service_code = '0x'
    result = observe_plan(p, [], readers=readers)
    assert result['status'] == 'BLOCKED'
    assert {'chain_id':'5318007','code':code} in result['blockers']
    assert result['next_execution_estimate']['performed'] is False
    assert not any(method == 'eth_estimateGas' for reader in readers.values() for method,_ in reader.calls)


def test_next_gas_above_limit_is_blocked_without_changing_reviewed_intent():
    p, readers = setup(); readers['84532'].gas = 100001
    original = deepcopy(p)
    result = observe_plan(p, [], readers=readers)
    assert {'chain_id':'84532','code':'gas-estimate-outside-reviewed-limit'} in result['blockers']
    assert result['signing_enabled'] is False and p == original


def test_real_verifier_checks_prior_receipt_then_advances_expected_nonces():
    p, readers = setup(1)
    result = observe_plan(p, [{'step':STEPS[0], 'tx_hash':HASH}], readers=readers)
    assert result['status'] == 'REVIEW_REQUIRED' and result['next_step'] == STEPS[1]
    assert result['networks']['84532']['prior_spent_wei'] == '2561'
    assert result['networks']['84532']['expected_nonce'] == '8'
    assert any(method == 'eth_getTransactionReceipt' for method,_ in readers['84532'].calls)


def test_prior_receipt_cannot_be_asserted_by_its_hash_alone():
    p, readers = setup(1)
    _, responses, _ = receipt_rpc(p)
    responses['eth_getTransactionReceipt']['status'] = '0x0'
    readers['84532'].prefix_rpc.call = lambda method,params: deepcopy(responses[method])
    with pytest.raises(ValueError, match='remains unverified'):
        observe_plan(p, [{'step':STEPS[0], 'tx_hash':HASH}], readers=readers)


@pytest.mark.parametrize('prefix', [None, {}, [{'step':STEPS[1], 'tx_hash':HASH}],
    [{'step':STEPS[0], 'tx_hash':'bad'}], [{'step':STEPS[0], 'tx_hash':HASH, 'success':True}]])
def test_unknown_or_reordered_prefix_is_rejected_before_rpc(prefix):
    p, readers = setup()
    with pytest.raises(ValueError):observe_plan(p, prefix, readers=readers)
    assert not any(reader.calls for reader in readers.values())


def test_wrong_chain_reorganization_and_deadline_never_create_complete_observation():
    p, readers = setup(); readers['1301'].bad_chain = True
    with pytest.raises(ValueError, match='another chain'):observe_plan(p, [], readers=readers)
    p, readers = setup(); readers['1301'].reorg = True
    with pytest.raises(ValueError, match='reorganized'):observe_plan(p, [], readers=readers)
    ticks = iter([0, 0, 61])
    with pytest.raises(ValueError, match='deadline'):observe_plan(p, [], readers=readers, monotonic=lambda:next(ticks))


def test_nonce_race_is_preserved_as_blocked_review():
    p, readers = setup(); readers['1301'].nonce_changes = True
    result = observe_plan(p, [], readers=readers)
    assert {'chain_id':'1301','code':'nonce-changed-during-observation'} in result['blockers']


def test_only_fixed_protocol_addresses_are_queried_for_debt():
    p, readers = setup()
    observe_plan(p, [], readers=readers)
    calls = [(reader.chain,params[0]['to']) for reader in readers.values()
        for method,params in reader.calls if method == 'eth_call']
    assert set(calls) == {('5318007',SYSTEM), ('1301',PROXY)}


def test_protocol_pricing_is_observed_without_inventing_defaults_or_approval():
    p, readers = setup()
    result = observe_plan(p, [], readers=readers)
    for chain in ('5318007','1301'):
        assert result['networks'][chain]['reserves_wei'] == '0'
        assert result['networks'][chain]['pricing'] == {'gas_price_coefficient_per_1000':'1000',
            'extra_gas':'100000', 'max_charge_gas':'50000'}
    assert result['signing_enabled'] is False and result['manual_review_required']
