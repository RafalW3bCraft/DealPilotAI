"""Private wallet journal with synthetic unsigned plans; never signs or uses RPC."""
from copy import deepcopy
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
             addresses=deepcopy(ADDRESSES), constructorArguments={'origin': [],
              'reactive': ['84532', ADDRESSES['origin'], topic], 'callback': [PROXY, ADDRESSES['reactive']]},
             artifact_sha256='a' * 64, runtimes={role: dict(bytecode='0x6000',
                runtime_hash=_keccak(bytes.fromhex('6000')), predicted=True, deployed_verified=False)
                for role in ADDRESSES}, intents=intents, maximumCostWei=totals,
             approvedMaximumCostWei={c: '1000000000' for c in CHAINS}, broadcast=False,
             chain_verified=False, requirements=['Synthetic fixture only; not a compiler or deployment claim.'])
    p['plan_sha256'] = canonical_digest(p)
    return p


def test_canonical_digest_matches_independent_node_integer_index_key_order():
    # Golden generated with the actual existing planner's JS canonical() and
    # JSON.stringify: integer-index names enumerate numerically, not lexically.
    assert canonical_digest({'84532':'a','5318007':'b','1301':'c','z':1,'a':2}) == '76be885b00acbd7a87adb89d548c381c0fb7b5a1bfb5edf39342d52e88a9f480'


def report(p, now, prior_steps=(), spent=None):
    return dict(plan_sha256=p['plan_sha256'], observed_at=now, expires_at=now + 120,
                evidence_sha256='b' * 64, manually_approved=True, verified_prior_steps=list(prior_steps),
                prior_spent_wei=spent or {chain:'0' for chain in CHAINS},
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


def receipt_rpc(p, index=0):
    from types import SimpleNamespace
    tx = p['intents'][index]
    block = '0x' + 'bb' * 32
    common = dict(blockHash=block,blockNumber='0x64',transactionIndex='0x0')
    transaction = dict(common,hash=HASH,input=tx['data'],chainId=hex(int(tx['chainId'])),type='0x2',
        nonce=hex(int(tx['nonce'])),value=hex(int(tx['value'])),gas=hex(int(tx['gasLimit'])),
        maxFeePerGas=hex(int(tx['maxFeePerGas'])),maxPriorityFeePerGas=hex(int(tx['maxPriorityFeePerGas'])),
        **{'from':tx['from']},to=tx['to'])
    receipt = dict(common,transactionHash=HASH,status='0x1',gasUsed='0x100',effectiveGasPrice='0xa',
                   contractAddress=p['addresses'][('origin','reactive','callback')[index]] if index<3 else None)
    if tx['chainId'] in {'84532','1301'}:
        receipt.update(l1Fee='0x1',operatorFeeScalar='0x0',operatorFeeConstant='0x0')
    responses = {'eth_chainId':hex(int(tx['chainId'])),'eth_getTransactionByHash':transaction,
                 'eth_getTransactionReceipt':receipt,'eth_getBlockByNumber':dict(number='0x64',hash=block,transactions=[HASH]),
                 'eth_blockNumber':'0x80','eth_getCode':'0x6000'}
    calls=[]
    def call(method, params):
        calls.append((method,params))
        return deepcopy(responses[method])
    return SimpleNamespace(call=call),responses,calls


def test_only_branded_independent_receipt_can_unlock_a_dependent_step(journal):
    from integrations.reactive.wallet_journal import verify_receipt, VerifiedWalletReceipt
    store, now, p, row = approved(journal)
    store.begin('owner',row['id'],STEPS[0]);store.report_submission('owner',row['id'],STEPS[0],HASH)
    rpc,_,calls=receipt_rpc(p)
    verified=verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])
    from dataclasses import replace
    copied=replace(verified)
    with pytest.raises(ValueError):store.confirm_receipt('owner',row['id'],copied)
    with pytest.raises(ValueError):store.confirm_receipt('owner',row['id'],{'status':1,'hash':HASH})
    store.confirm_receipt('owner',row['id'],verified)
    assert store.get('owner',row['id'])['steps'][0]['state']=='CONFIRMED'
    assert store.get('owner',row['id'])['signing_enabled'] is False
    assert len(calls)==7
    now[0]+=130
    assert not store.get('owner',row['id'])['signing_enabled']
    # Independent confirmation permits a NEW explicit preflight over remaining
    # steps, while original approval/history remains retained.
    store.approve_preflight('owner',row['id'],report(p,now[0],[{'step':STEPS[0],'tx_hash':HASH}],
        store.get('owner',row['id'])['spent_wei']),approved_plan_sha256=p['plan_sha256'])
    tx=store.begin('owner',row['id'],STEPS[1])
    assert tx['chainId']==hex(5318007)


@pytest.mark.parametrize('change',['chain','sender','nonce','value','input','gas','recipient','reverted','runtime','address','block','pending'])
def test_receipt_substitution_never_confirms_or_unlocks(journal,change):
    from integrations.reactive.wallet_journal import verify_receipt
    store,_,p,row=approved(journal)
    store.begin('owner',row['id'],STEPS[0]);store.report_submission('owner',row['id'],STEPS[0],HASH)
    rpc,responses,_=receipt_rpc(p)
    tx=responses['eth_getTransactionByHash'];receipt=responses['eth_getTransactionReceipt']
    if change=='chain':responses['eth_chainId']='0x1'
    if change=='sender':tx['from']='0x'+'22'*20
    if change=='nonce':tx['nonce']='0x8'
    if change=='value':tx['value']='0x1'
    if change=='input':tx['input']='0x6001'
    if change=='gas':tx['gas']='0x123'
    if change=='recipient':tx['to']=SYSTEM
    if change=='reverted':receipt['status']='0x0'
    if change=='runtime':responses['eth_getCode']='0x6001'
    if change=='address':receipt['contractAddress']=SYSTEM
    if change=='block':responses['eth_getBlockByNumber']['hash']='0x'+'cc'*32
    if change=='pending':responses['eth_getTransactionReceipt']=None
    with pytest.raises(ValueError,match='remains unverified'):verify_receipt(p,STEPS[0],HASH,rpc)
    assert store.get('owner',row['id'])['steps'][0]['state']=='SUBMITTED_UNVERIFIED'
    with pytest.raises(PermissionError):store.begin('owner',row['id'],STEPS[1])


def test_unmanaged_database_is_not_mutated_and_changed_guards_fail_closed(tmp_path,journal):
    import sqlite3
    from contextlib import closing
    path=tmp_path/'unrelated.sqlite3'
    conn=sqlite3.connect(path);conn.execute('CREATE TABLE unrelated(value TEXT)');conn.commit();conn.close()
    path.chmod(0o600)
    before=path.read_bytes()
    with pytest.raises(ValueError):WalletJournal(path)
    assert path.read_bytes()==before
    assert not Path(str(path)+'-wal').exists()
    store,_=journal
    with closing(sqlite3.connect(store.path)) as conn:conn.execute('DROP TRIGGER wallet_step_guard')
    with pytest.raises(ValueError):WalletJournal(store.path)


def test_existing_journal_becoming_public_is_rejected_before_read(journal):
    store,_,_,row=prepared(journal)
    store.path.chmod(0o640)
    try:
        with pytest.raises(ValueError,match='Private'):
            store.get('owner',row['id'])
    finally:store.path.chmod(0o600)


def test_concurrent_browser_begin_has_one_durable_winner(journal):
    from concurrent.futures import ThreadPoolExecutor
    store,_,_,row=approved(journal)
    def begin(_):
        try:return store.begin('owner',row['id'],STEPS[0])
        except PermissionError:return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        values=list(pool.map(begin,range(4)))
    assert sum(value is not None for value in values)==1
    assert store.get('owner',row['id'])['steps'][0]['state']=='UNKNOWN'


def test_all_six_steps_require_independent_receipt_checks_and_no_claim_of_finality(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now,p,row=approved(journal)
    prior=[]
    for index,step in enumerate(STEPS):
        store.begin('owner',row['id'],step)
        reference='0x'+f'{index+1:02x}'*32
        store.report_submission('owner',row['id'],step,reference)
        rpc,responses,_=receipt_rpc(p,index)
        responses['eth_getTransactionByHash']['hash']=reference
        responses['eth_getTransactionReceipt']['transactionHash']=reference
        responses['eth_getBlockByNumber']['transactions']=[reference]
        proof=verify_receipt(p,step,reference,rpc,wall_clock=lambda:now[0])
        store.confirm_receipt('owner',row['id'],proof)
        prior.append({'step':step,'tx_hash':reference})
        if index < len(STEPS)-1:
            assert not store.get('owner',row['id'])['signing_enabled']
            store.approve_preflight('owner',row['id'],report(p,now[0],prior,
                store.get('owner',row['id'])['spent_wei']),approved_plan_sha256=p['plan_sha256'])
    state=store.get('owner',row['id'])
    assert all(step['state']=='CONFIRMED' for step in state['steps'])
    assert state['next_step'] is None and state['signing_enabled'] is False
    assert state['chain_verified'] is False and state['production_ready'] is False


@pytest.mark.parametrize('change',['missing_l1','partial_operator','nonzero_scalar','unknown_fee','blob_type'])
def test_unknown_or_unsupported_actual_fee_model_cannot_mint_confirmation(journal,change):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now,p,row=approved(journal)
    rpc,values,_=receipt_rpc(p)
    receipt=values['eth_getTransactionReceipt']
    if change=='missing_l1':receipt.pop('l1Fee')
    if change=='partial_operator':receipt.pop('operatorFeeConstant')
    if change=='nonzero_scalar':receipt['operatorFeeScalar']='0x1'
    if change=='unknown_fee':receipt['unknownAdditionalFee']='0x1'
    if change=='blob_type':values['eth_getTransactionByHash']['type']='0x3'
    with pytest.raises(ValueError,match='remains unverified'):
        verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])


def test_block_specific_zero_operator_getters_can_complete_fee_accounting(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    _,now,p,_=approved(journal)
    rpc,values,calls=receipt_rpc(p)
    values['eth_getTransactionReceipt'].pop('operatorFeeScalar')
    values['eth_getTransactionReceipt'].pop('operatorFeeConstant')
    values['eth_call']='0x'+'00'*32
    observed=verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])
    assert observed.execution_fee_wei=='2560' and observed.l1_data_fee_wei=='1'
    assert observed.operator_fee_wei=='0' and observed.total_debit_wei=='2561'
    assert len(calls)==9
    assert all(params[1]=='0x64' for method,params in calls if method=='eth_call')


def test_observed_surcharge_over_reserve_records_actual_debit_and_locks_plan(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now,p,row=approved(journal)
    store.begin('owner',row['id'],STEPS[0]);store.report_submission('owner',row['id'],STEPS[0],HASH)
    rpc,values,_=receipt_rpc(p)
    values['eth_getTransactionReceipt']['l1Fee']=hex(1001)
    observed=verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])
    with pytest.raises(PermissionError,match='Observed debit'):
        store.confirm_receipt('owner',row['id'],observed)
    saved=store.get('owner',row['id'])
    assert saved['state']=='LOCKED' and saved['steps'][0]['state']=='REVIEW'
    assert saved['spent_wei']['84532']=='3561'
    assert not saved['signing_enabled']


def test_stale_receipt_proof_cannot_be_reused_to_unlock_a_step(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now,p,row=approved(journal)
    store.begin('owner',row['id'],STEPS[0]);store.report_submission('owner',row['id'],STEPS[0],HASH)
    rpc,_,_=receipt_rpc(p)
    observed=verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])
    now[0]+=61
    with pytest.raises(PermissionError,match='Fresh'):
        store.confirm_receipt('owner',row['id'],observed)
    assert store.get('owner',row['id'])['steps'][0]['state']=='SUBMITTED_UNVERIFIED'


def test_unknown_or_locked_send_can_only_recover_from_fresh_exact_receipt_without_resending(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    from contextlib import closing
    import sqlite3
    store,now,p,row=approved(journal)
    store.begin('owner',row['id'],STEPS[0])
    store.lock('owner',row['id'],'unknown-send')
    assert store.get('owner',row['id'])['steps'][0]['state']=='REVIEW'
    rpc,_,_=receipt_rpc(p)
    proof=verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])
    store.recover_receipt('owner',row['id'],proof)
    saved=store.get('owner',row['id'])
    assert saved['steps'][0]['state']=='CONFIRMED' and saved['steps'][0]['tx_hash']==HASH
    assert saved['state']=='LOCKED' and not saved['signing_enabled']
    with pytest.raises(PermissionError):store.begin('owner',row['id'],STEPS[0])
    store.approve_preflight('owner',row['id'],report(p,now[0],[{'step':STEPS[0],'tx_hash':HASH}],saved['spent_wei']),
                            approved_plan_sha256=p['plan_sha256'])
    assert store.get('owner',row['id'])['next_step']==STEPS[1]
    with closing(sqlite3.connect(store.path)) as conn:
        old_state,actor,digest=conn.execute('SELECT old_state,actor,proof_hash FROM wallet_reconciliations').fetchone()
        assert old_state=='REVIEW' and actor=='owner' and len(digest)==64
        with pytest.raises(sqlite3.IntegrityError):conn.execute('DELETE FROM wallet_reconciliations')


def test_recovery_never_replaces_a_previously_recorded_transaction_hash(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now,p,row=approved(journal)
    store.begin('owner',row['id'],STEPS[0]);store.report_submission('owner',row['id'],STEPS[0],'0x'+'cc'*32)
    store.lock('owner',row['id'],'unknown-send')
    rpc,_,_=receipt_rpc(p)
    proof=verify_receipt(p,STEPS[0],HASH,rpc,wall_clock=lambda:now[0])
    with pytest.raises(PermissionError):store.recover_receipt('owner',row['id'],proof)
    assert store.get('owner',row['id'])['steps'][0]['tx_hash']=='0x'+'cc'*32


def _confirmed_prefix_with_realistic_extra_fee(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now=journal
    p=plan()
    p['approvedMaximumCostWei']['1301']=str(int(p['maximumCostWei']['1301'])+1000)
    p.pop('plan_sha256');p['plan_sha256']=canonical_digest(p)
    row=store.prepare('owner',p,approved_plan_sha256=p['plan_sha256'])
    prefix=[]
    for index in range(3):
        state=store.get('owner',row['id'])
        store.approve_preflight('owner',row['id'],report(p,now[0],prefix,state['spent_wei']),approved_plan_sha256=p['plan_sha256'])
        store.begin('owner',row['id'],STEPS[index]);store.report_submission('owner',row['id'],STEPS[index],HASH)
        rpc,values,_=receipt_rpc(p,index)
        if index==2:
            values['eth_getTransactionReceipt']['gasUsed']=hex(int(p['intents'][index]['gasLimit']))
            values['eth_getTransactionReceipt']['l1Fee']=hex(900)
        proof=verify_receipt(p,STEPS[index],HASH,rpc,wall_clock=lambda:now[0])
        store.confirm_receipt('owner',row['id'],proof)
        prefix.append({'step':STEPS[index],'tx_hash':HASH})
    return store,now,p,row,prefix


def test_renewal_binds_actual_prior_cost_plus_remaining_cost_not_original_estimate(journal):
    store,now,p,row,prefix=_confirmed_prefix_with_realistic_extra_fee(journal)
    state=store.get('owner',row['id'])
    assert state['spent_wei']['1301']=='1000900'
    renewal=report(p,now[0],prefix,state['spent_wei'])
    # Old math accepted original maximum+1000, ignoring900 already consumed.
    with pytest.raises(ValueError,match='cap'):
        store.approve_preflight('owner',row['id'],renewal,approved_plan_sha256=p['plan_sha256'])
    renewal['chains']['1301']['l2_surcharge_max_wei']='100'
    renewal['chains']['84532']['l2_surcharge_max_wei']='0'  # no remaining Base intent
    store.approve_preflight('owner',row['id'],renewal,approved_plan_sha256=p['plan_sha256'])
    assert store.get('owner',row['id'])['signing_enabled']


def test_new_future_surcharge_reserve_does_not_double_count_completed_prefix(journal):
    from integrations.reactive.wallet_journal import verify_receipt
    store,now,p,row,prefix=_confirmed_prefix_with_realistic_extra_fee(journal)
    for index in range(3,6):
        renewal=report(p,now[0],prefix,store.get('owner',row['id'])['spent_wei'])
        renewal['chains']['1301']['l2_surcharge_max_wei']='100'
        renewal['chains']['84532']['l2_surcharge_max_wei']='0'
        store.approve_preflight('owner',row['id'],renewal,approved_plan_sha256=p['plan_sha256'])
        store.begin('owner',row['id'],STEPS[index]);store.report_submission('owner',row['id'],STEPS[index],HASH)
        rpc,values,_=receipt_rpc(p,index)
        if index==5:
            values['eth_getTransactionReceipt']['gasUsed']=hex(int(p['intents'][index]['gasLimit']))
            values['eth_getTransactionReceipt']['l1Fee']=hex(100)
        proof=verify_receipt(p,STEPS[index],HASH,rpc,wall_clock=lambda:now[0])
        store.confirm_receipt('owner',row['id'],proof)
        prefix.append({'step':STEPS[index],'tx_hash':HASH})
    state=store.get('owner',row['id'])
    assert state['spent_wei']['1301']==p['approvedMaximumCostWei']['1301']
    assert all(step['state']=='CONFIRMED' for step in state['steps'])
