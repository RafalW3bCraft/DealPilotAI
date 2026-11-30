"""Private wallet journal with synthetic unsigned plans; never signs or uses RPC."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import stat

import pytest

from integrations.reactive.wallet_journal import WalletJournal, canonical_digest
from integrations.reactive.verified_loop import _keccak

ACTOR = '0x1111111111111111111111111111111111111111'
CHAINS = ('84532', '5318007', '1301')
STEPS = ('deploy-origin', 'deploy-reactive', 'deploy-callback', 'set-destination', 'fund-reactive', 'fund-callback')
ADDRESSES = {'origin': '0x34E0765525c4d4D837Dc20bcb458EdD206120e59',
             'reactive': '0x39c2540Cc64C8562269200ee459DC2853aAB9d87',
             'callback': '0xE52DD5d8BaB96cAcdE411Df0F1Fc4d5075eb563c'}
SYSTEM = '0x8888888888888888888888888888888888888888'
PROXY = '0x775c9B990ADe401060B78D0e98684eEf8d2466C1'
HASH = '0x' + 'aa' * 32


def word(value):
    return f'{int(value, 16) if isinstance(value, str) and value.startswith("0x") else int(value):064x}'


def plan():
    """An explicitly synthetic shape fixture, not verified compiler evidence."""
    topic = _keccak(b'PriceGuardTripped(bytes32,uint256,uint256)')
    data = ['0x6000', '0x6000' + word(84532) + word(ADDRESSES['origin']) + word(topic),
            '0x6000' + word(PROXY) + word(ADDRESSES['reactive']),
            _keccak(b'setDestination(uint256,address)')[:10] + word(1301) + word(ADDRESSES['callback']),
            _keccak(b'depositTo(address)')[:10] + word(ADDRESSES['reactive']),
            _keccak(b'depositTo(address)')[:10] + word(ADDRESSES['callback'])]
    chains = ['84532', '5318007', '1301', '5318007', '5318007', '1301']
    nonces = ['7', '2', '4', '3', '4', '5']
    to = [None, None, None, ADDRESSES['reactive'], SYSTEM, PROXY]
    intents = [dict(step=step, chainId=chains[i], nonce=nonces[i], **{'from': ACTOR}, to=to[i],
                    data=data[i], value='1' if i >= 4 else '0', gasLimit='100000',
                    maxFeePerGas='10', maxPriorityFeePerGas='1') for i, step in enumerate(STEPS)]
    totals = {c: str(sum(int(t['value']) + int(t['gasLimit']) * int(t['maxFeePerGas'])
                          for t in intents if t['chainId'] == c)) for c in CHAINS}
    p = dict(format_version=1, kind='offline-unsigned-deployment-plan', actor=ACTOR,
             addresses=ADDRESSES, constructorArguments={'origin': [],
              'reactive': ['84532', ADDRESSES['origin'], topic], 'callback': [PROXY, ADDRESSES['reactive']]},
             artifact_sha256='a' * 64, runtimes={role: dict(bytecode='0x6000',
                runtime_hash=_keccak(bytes.fromhex('6000')), predicted=True, deployed_verified=False)
                for role in ADDRESSES}, intents=intents, maximumCostWei=totals,
             approvedMaximumCostWei={c: '1000000000' for c in CHAINS}, broadcast=False,
             chain_verified=False, requirements=['Synthetic fixture only; not a compiler or deployment claim.'])
    p['plan_sha256'] = hashlib.sha256(json.dumps(p, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
    return p


def report(p, now):
    return dict(plan_sha256=p['plan_sha256'], observed_at=now, expires_at=now + 120,
                evidence_sha256='b' * 64, manually_approved=True,
                chains={c: dict(chain_verified=True, eoa_verified=True, nonce_verified=True,
                    balance_verified=True, gas_estimates_verified=True, system_proxy_verified=True,
                    l2_surcharge_max_wei='1000' if c != '5318007' else '0') for c in CHAINS})


@pytest.fixture
def journal(tmp_path):
    now = [2_000_000_000]
    return WalletJournal(tmp_path / 'wallet.sqlite3', clock=lambda: now[0]), now


def prepared(journal):
    store, now = journal
    p = plan()
    row = store.prepare('owner', p, approved_plan_sha256=p['plan_sha256'])
    return store, now, p, row


def approved(journal):
    store, now, p, row = prepared(journal)
    store.approve_preflight('owner', row['id'], report(p, now[0]), approved_plan_sha256=p['plan_sha256'])
    return store, now, p, row


def test_durable_private_plan_is_idempotent_and_signing_disabled_by_default(journal):
    store, _, p, row = prepared(journal)
    assert row['signing_enabled'] is False
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600
    assert store.prepare('owner', p, approved_plan_sha256=p['plan_sha256'])['id'] == row['id']
    reopened = WalletJournal(store.path)
    assert reopened.get('owner', row['id'])['plan_sha256'] == p['plan_sha256']
    with pytest.raises(PermissionError): store.get('other-owner', row['id'])
    with pytest.raises(PermissionError): store.begin('owner', row['id'], STEPS[0])


@pytest.mark.parametrize('mutation', ['hash', 'nonce', 'sender', 'chain', 'calldata', 'budget', 'runtime', 'creation_address'])
def test_tampered_or_unreviewed_transaction_plan_is_rejected_before_storage(journal, mutation):
    store, _ = journal
    p = plan()
    if mutation == 'hash': p['plan_sha256'] = 'f' * 64
    if mutation == 'nonce': p['intents'][0]['nonce'] = '07'
    if mutation == 'sender': p['intents'][0]['from'] = '0x' + '22' * 20
    if mutation == 'chain': p['intents'][0]['chainId'] = '1'
    if mutation == 'calldata': p['intents'][3]['data'] = '0x6000'
    if mutation == 'budget': p['maximumCostWei']['84532'] = '1'
    if mutation == 'runtime': p['runtimes']['origin']['runtime_hash'] = '0x' + '00' * 32
    if mutation == 'creation_address': p['addresses']['origin'] = '0x' + '33' * 20
    # Even a freshly recomputed digest cannot bless malformed transaction scope.
    if mutation != 'hash': p['plan_sha256'] = canonical_digest({k:v for k,v in p.items() if k != 'plan_sha256'})
    with pytest.raises(ValueError): store.prepare('owner', p, approved_plan_sha256=p['plan_sha256'])


@pytest.mark.parametrize('change', ['surcharge_unknown', 'stale', 'future', 'not_approved', 'wrong_plan', 'over_budget'])
def test_untrusted_incomplete_or_expired_preflight_cannot_enable_signing(journal, change):
    store, now, p, row = prepared(journal)
    r = report(p, now[0])
    if change == 'surcharge_unknown': r['chains']['84532']['l2_surcharge_max_wei'] = None
    if change == 'stale': r['expires_at'] = now[0]
    if change == 'future': r['observed_at'] = now[0] + 1
    if change == 'not_approved': r['manually_approved'] = False
    if change == 'wrong_plan': r['plan_sha256'] = 'f' * 64
    if change == 'over_budget': r['chains']['84532']['l2_surcharge_max_wei'] = '10000000000'
    with pytest.raises(ValueError):
        store.approve_preflight('owner', row['id'], r, approved_plan_sha256=p['plan_sha256'])
    assert not store.get('owner', row['id'])['signing_enabled']


def test_unknown_send_is_persisted_before_prompt_and_never_resent_after_restart(journal):
    store, _, _, row = approved(journal)
    tx = store.begin('owner', row['id'], STEPS[0])
    assert tx['nonce'] == '0x7' and tx['chainId'] == '0x14a34' and 'to' not in tx
    assert set(tx) == {'chainId', 'nonce', 'from', 'data', 'value', 'gas', 'maxFeePerGas', 'maxPriorityFeePerGas'}
    assert store.get('owner', row['id'])['steps'][0]['state'] == 'UNKNOWN'
    reopened = WalletJournal(store.path)
    with pytest.raises(PermissionError): reopened.begin('owner', row['id'], STEPS[0])
    with pytest.raises(PermissionError): reopened.begin('owner', row['id'], STEPS[1])
    store.report_submission('owner', row['id'], STEPS[0], HASH)
    store.report_submission('owner', row['id'], STEPS[0], HASH)
    assert store.get('owner', row['id'])['steps'][0]['state'] == 'SUBMITTED_UNVERIFIED'
    with pytest.raises(PermissionError): store.begin('owner', row['id'], STEPS[1])
    with pytest.raises(ValueError): store.report_submission('owner', row['id'], STEPS[0], '0x' + 'bb' * 32)


def test_rejection_or_account_change_locks_plan_without_erasing_uncertainty(journal):
    store, _, _, row = approved(journal)
    store.begin('owner', row['id'], STEPS[0])
    store.lock('owner', row['id'], 'wallet-rejected')
    assert store.get('owner', row['id'])['state'] == 'LOCKED'
    assert store.get('owner', row['id'])['steps'][0]['state'] == 'REVIEW'
    with pytest.raises(PermissionError): store.begin('owner', row['id'], STEPS[0])


def test_preflight_cannot_be_replaced_after_an_attempt(journal):
    store, now, p, row = approved(journal)
    store.begin('owner', row['id'], STEPS[0])
    with pytest.raises(PermissionError):
        store.approve_preflight('owner', row['id'], report(p, now[0]), approved_plan_sha256=p['plan_sha256'])


def test_another_plan_cannot_reuse_reserved_sender_chain_nonces(journal):
    store, _, p, _ = prepared(journal)
    p['approvedMaximumCostWei']['84532'] = '2000000000'
    p['plan_sha256'] = canonical_digest({k:v for k,v in p.items() if k != 'plan_sha256'})
    with pytest.raises(ValueError): store.prepare('owner', p, approved_plan_sha256=p['plan_sha256'])


def test_journal_refuses_symlinks_and_group_readable_files(tmp_path):
    original = tmp_path / 'original.sqlite3'
    original.touch(mode=0o600)
    linked = tmp_path / 'linked.sqlite3'
    linked.symlink_to(original)
    with pytest.raises(ValueError): WalletJournal(linked)
    original.chmod(0o640)
    with pytest.raises(ValueError): WalletJournal(original)
