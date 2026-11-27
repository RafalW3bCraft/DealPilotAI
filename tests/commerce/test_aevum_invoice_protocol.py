"""Router observations use synthetic RPC data; none is genuine settlement."""
from copy import deepcopy
from dataclasses import replace
import hashlib

import pytest

from integrations.aevum.bound_invoices import BoundInvoiceStore
from integrations.aevum.config import TUSD8, TRANSFER_TOPIC
from integrations.aevum.errors import ChainMismatch, PaymentUnverified
from integrations.aevum.invoice_protocol import (
    INVOICE_PAID_TOPIC, RouterPolicy, payment_plan, verify_router_payment,
)
from tests.commerce.test_aevum_bound_invoices import (
    MERCHANT, OTHER, PAYER, TX, FakeRPC, evidence, topic,
)

ROUTER = '0x' + '44' * 20
CODE = '0x60006000'
CODE_HASH = hashlib.sha256(bytes.fromhex(CODE[2:])).hexdigest()


@pytest.fixture
def terms(tmp_path):
    store = BoundInvoiceStore(str(tmp_path / 'invoices.sqlite'), clock=lambda: 1000)
    invoice = store.create(merchant=MERCHANT, payer=PAYER, actor_id='buyer', amount=100, ttl_seconds=100)
    return store, invoice, RouterPolicy(ROUTER, CODE_HASH, CODE_HASH)


def observation(invoice, policy):
    plan = payment_plan(invoice, policy, now=1000)
    result = evidence()
    tx = result['eth_getTransactionByHash']
    tx.update(to=ROUTER, value='0x0', input=plan['payment']['data'])
    log = deepcopy(result['eth_getTransactionReceipt']['logs'][0])
    log.update(address=ROUTER, topics=[INVOICE_PAID_TOPIC, plan['commitment'], plan['nonce'], topic(PAYER)],
        data='0x' + topic(MERCHANT)[2:] + format(invoice.amount, '064x') + format(invoice.expires_at, '064x'), logIndex='0x1')
    result['eth_getTransactionReceipt']['logs'].append(log)
    result['eth_getCode'] = CODE
    return result


def test_plan_requires_two_explicit_exact_amount_wallet_actions_and_no_state_change(terms):
    store, invoice, policy = terms
    plan = payment_plan(invoice, policy, now=1000)
    assert plan['chain_id'] == 44005 and plan['token'] == TUSD8.lower()
    assert plan['approval']['to'] == TUSD8.lower()
    assert plan['approval']['data'] == '0x095ea7b3' + topic(ROUTER)[2:] + format(100, '064x')
    assert plan['payment']['to'] == ROUTER and plan['payment']['value'] == '0x0'
    assert plan['requires_buyer_approval'] is True and plan['broadcast'] is False
    assert store.get(invoice.id, 'buyer').status == 'pending'


def test_complete_bound_observation_does_not_mark_invoice_paid(terms):
    store, invoice, policy = terms
    rpc = FakeRPC(observation(invoice, policy))
    proof = verify_router_payment(invoice, TX, policy, rpc)
    assert proof['commitment'] == payment_plan(invoice, policy, now=1000)['commitment']
    assert proof['amount_atomic'] == '100'
    assert proof['status'] == 'verified_observation'
    assert store.get(invoice.id, 'buyer').status == 'pending'
    assert ('eth_getCode', [ROUTER, '0x7']) in rpc.calls
    assert ('eth_getCode', [ROUTER, 'latest']) in rpc.calls


@pytest.mark.parametrize('field,value', [('id','another-invoice'), ('payer',OTHER), ('merchant',OTHER), ('amount',101), ('expires_at',1101), ('created_at',999)])
def test_invoice_term_substitution_is_rejected(terms, field, value):
    _, invoice, policy = terms
    rpc = FakeRPC(observation(invoice, policy))
    with pytest.raises(PaymentUnverified):
        verify_router_payment(replace(invoice, **{field: value}), TX, policy, rpc)


@pytest.mark.parametrize('field,value', [('input','0x'), ('from',OTHER), ('to',OTHER), ('value','0x1'), ('hash','0x'+'bb'*32)])
def test_transaction_substitution_is_rejected(terms, field, value):
    _, invoice, policy = terms
    data = observation(invoice, policy)
    data['eth_getTransactionByHash'][field] = value
    with pytest.raises(PaymentUnverified): verify_router_payment(invoice, TX, policy, FakeRPC(data))


@pytest.mark.parametrize('change', ['wrong-emitter','removed','duplicate','no-transfer','underpay','overpay','wrong-token','wrong-payer','wrong-recipient','wrong-event','wrong-key','wrong-deadline','wrong-block','nonzero-padding','reordered'])
def test_log_substitution_is_rejected(terms, change):
    _, invoice, policy = terms
    data = observation(invoice, policy)
    logs = data['eth_getTransactionReceipt']['logs']
    transfer, paid = logs
    if change == 'wrong-emitter': paid['address'] = OTHER
    elif change == 'removed': paid['removed'] = True
    elif change == 'duplicate': logs.append(deepcopy(paid))
    elif change == 'no-transfer': logs.pop(0)
    elif change in ('underpay','overpay'): transfer['data'] = '0x' + format(99 if change=='underpay' else 101, '064x')
    elif change == 'wrong-token': transfer['address'] = OTHER
    elif change == 'wrong-payer': transfer['topics'][1] = topic(OTHER)
    elif change == 'wrong-recipient': transfer['topics'][2] = topic(OTHER)
    elif change == 'wrong-event': paid['topics'][0] = TRANSFER_TOPIC
    elif change == 'wrong-key': paid['topics'][1] = '0x'+'00'*32
    elif change == 'wrong-deadline': paid['data'] = paid['data'][:-64] + format(1101, '064x')
    elif change == 'wrong-block': paid['blockHash'] = '0x'+'00'*32
    elif change == 'nonzero-padding': paid['data'] = '0x01' + paid['data'][4:]
    elif change == 'reordered': transfer['logIndex'], paid['logIndex'] = '0x2', '0x1'
    with pytest.raises(PaymentUnverified): verify_router_payment(invoice, TX, policy, FakeRPC(data))


def test_wrong_chain_and_untrusted_or_missing_runtime_are_rejected(terms):
    _, invoice, policy = terms
    data = observation(invoice, policy)
    for code in ('0x', '0x6001', None):
        data['eth_getCode'] = code
        with pytest.raises(PaymentUnverified): verify_router_payment(invoice, TX, policy, FakeRPC(data))
    data['eth_chainId'] = '0x1'
    with pytest.raises(ChainMismatch): verify_router_payment(invoice, TX, policy, FakeRPC(data))


@pytest.mark.parametrize('router,digest,floor', [(OTHER,'',12), ('0x'+'00'*20,CODE_HASH,12), (ROUTER,CODE_HASH,0), (ROUTER,CODE_HASH,True)])
def test_operator_policy_is_explicit_and_validated(router,digest,floor):
    with pytest.raises(ValueError): RouterPolicy(router,digest,CODE_HASH,floor)


@pytest.mark.parametrize('change', [dict(status='requires_review'), dict(status='paid'), dict(historical_status='paid'), dict(tx_hash=TX)])
def test_wallet_plan_rejects_any_existing_payment_or_review(terms, change):
    _, invoice, policy = terms
    with pytest.raises(PaymentUnverified):
        payment_plan(replace(invoice, **change), policy, now=1000)


@pytest.mark.parametrize('state', ['paid','requires_review'])
def test_historical_observation_recheck_does_not_offer_another_payment(terms, state):
    _, invoice, policy = terms
    original = observation(invoice, policy)
    history = replace(invoice, status=state, tx_hash=TX, historical_status='paid')
    with pytest.raises(PaymentUnverified): payment_plan(history, policy, now=1000)
    assert verify_router_payment(history, TX, policy, FakeRPC(original))['status'] == 'verified_observation'


@pytest.mark.parametrize('now', [999, 1101, True])
def test_wallet_plan_rejects_outside_current_invoice_window(terms, now):
    _, invoice, policy = terms
    with pytest.raises(PaymentUnverified): payment_plan(invoice, policy, now=now)


@pytest.mark.parametrize('address', [ROUTER, TUSD8.lower()])
@pytest.mark.parametrize('tag', ['0x7', 'latest'])
def test_each_original_and_current_code_pin_is_independent(terms, address, tag):
    _, invoice, policy = terms
    class KeyedRPC(FakeRPC):
        def call(self, method, params):
            if method == 'eth_getCode':
                return '0x6001' if params == [address, tag] else CODE
            return super().call(method, params)
    with pytest.raises(PaymentUnverified):
        verify_router_payment(invoice, TX, policy, KeyedRPC(observation(invoice, policy)))


def test_block_reorganization_during_verification_is_rejected(terms):
    _, invoice, policy = terms
    class ReorgRPC(FakeRPC):
        blocks = 0
        def call(self, method, params):
            value = super().call(method, params)
            if method == 'eth_getBlockByNumber':
                self.blocks += 1
                if self.blocks == 2: value['hash'] = '0x'+'ff'*32
            return value
    with pytest.raises(PaymentUnverified):
        verify_router_payment(invoice, TX, policy, ReorgRPC(observation(invoice, policy)))


@pytest.mark.parametrize('head,accepted', [('0x6',False),('0x11',False),('0x12',True)])
def test_confirmation_floor_is_inclusive(terms, head, accepted):
    _, invoice, policy = terms
    values = observation(invoice, policy)
    values['eth_blockNumber'] = head
    if accepted: assert verify_router_payment(invoice, TX, policy, FakeRPC(values))['observed_confirmations'] == 12
    else:
        with pytest.raises(PaymentUnverified): verify_router_payment(invoice, TX, policy, FakeRPC(values))


@pytest.mark.parametrize('change', ['receipt-missing','tx-missing','early','late','removed-transfer','second-event','second-transfer','input-suffix'])
def test_ambiguous_or_malformed_observation_never_passes(terms, change):
    _, invoice, policy = terms
    values = observation(invoice, policy)
    if change=='receipt-missing': values['eth_getTransactionReceipt'] = None
    elif change=='tx-missing': values['eth_getTransactionByHash'] = None
    elif change=='early': values['eth_getBlockByNumber']['timestamp'] = hex(999)
    elif change=='late': values['eth_getBlockByNumber']['timestamp'] = hex(1101)
    elif change=='removed-transfer': values['eth_getTransactionReceipt']['logs'][0]['removed'] = True
    elif change=='input-suffix': values['eth_getTransactionByHash']['input'] += '00'
    else:
        logs = values['eth_getTransactionReceipt']['logs']
        extra = deepcopy(logs[1 if change=='second-event' else 0])
        extra['logIndex'] = '0x2'
        logs.append(extra)
    with pytest.raises(PaymentUnverified): verify_router_payment(invoice, TX, policy, FakeRPC(values))
