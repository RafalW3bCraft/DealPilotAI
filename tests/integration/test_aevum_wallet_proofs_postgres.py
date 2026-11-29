"""Real local signatures/PostgreSQL; RPC responses are synthetic, no funds move."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest
from sqlalchemy import text

pytest.importorskip('eth_account', reason='Install requirements-qday.txt for wallet cryptography')
from eth_account import Account
from eth_account.messages import encode_defunct

from integrations.aevum.errors import PaymentUnverified
from integrations.aevum.wallet_proofs import WalletProofs, migrate_wallet_proofs
from tests.integration.test_aevum_journal_postgres import pg_engine  # noqa: F401


ACTOR = 'verified-buyer'
SESSION = 'ab' * 32
TERMS = 'cd' * 32
ORDER = 'goods/order-one'
ORIGIN = 'https://ifdeal.tech'


class ReadRPC:
    def __init__(self, chain='0xabe5', code='0x'):
        self.chain, self.code, self.calls = chain, code, []

    def call(self, method, params):
        self.calls.append((method, params))
        if method == 'eth_chainId':
            return self.chain
        if method == 'eth_getCode':
            return self.code
        raise AssertionError('Only read-only RPC is allowed')


@pytest.fixture
def proofs(pg_engine):
    migrate_wallet_proofs(pg_engine)
    now = [1700000000]
    store = WalletProofs(pg_engine, origin=ORIGIN, clock=lambda: now[0])
    wallet = Account.create()  # ephemeral test key, never serialized or printed
    return store, now, wallet


def issue(proofs, **changes):
    store, _, wallet = proofs
    fields = dict(actor=ACTOR, session_hash=SESSION, order_reference=ORDER,
                  terms_hash=TERMS, address=wallet.address)
    fields.update(changes)
    return store.issue(**fields)


def signed(wallet, message):
    return '0x' + wallet.sign_message(encode_defunct(text=message)).signature.hex()


def verify(proofs, challenge, **changes):
    store, _, wallet = proofs
    fields = dict(actor=ACTOR, session_hash=SESSION, order_reference=ORDER,
                  terms_hash=TERMS, signature=signed(wallet, challenge['message']), rpc=ReadRPC())
    fields.update(changes)
    return store.verify(challenge['id'], **fields)


def test_missing_schema_never_initializes(pg_engine):
    with pytest.raises(PaymentUnverified):
        WalletProofs(pg_engine, origin=ORIGIN)
    with pg_engine.connect() as conn:
        assert conn.execute(text("SELECT to_regclass('aevum_wallet_challenges')")).scalar_one() is None
    migrate_wallet_proofs(pg_engine)
    migrate_wallet_proofs(pg_engine)


def test_real_signature_is_bound_to_order_actor_session_domain_and_chain(proofs):
    store, now, wallet = proofs
    challenge = issue(proofs)
    message = challenge['message']
    assert message.startswith('ifdeal.tech wants you to sign in with your Ethereum account:\n' + wallet.address)
    assert '\nURI: https://ifdeal.tech/wallet/verify\nVersion: 1\nChain ID: 44005\n' in message
    assert 'This does not authorize a payment.' in message
    assert ACTOR not in message and ORDER not in message and SESSION not in message
    assert datetime.fromtimestamp(now[0], UTC).isoformat().replace('+00:00', 'Z') in message
    rpc = ReadRPC()
    result = verify(proofs, challenge, rpc=rpc)
    assert result['wallet_address'] == wallet.address.lower()
    assert result['chain_id'] == 44005 and result['payment_authorized'] is False
    assert result['expires_at'] == challenge['expires_at']
    assert rpc.calls == [('eth_chainId', []), ('eth_getCode', [wallet.address.lower(), 'latest'])]
    reopened = WalletProofs(store.engine, origin=ORIGIN, clock=lambda: now[0])
    assert reopened.require(challenge['id'], actor=ACTOR, session_hash=SESSION,
                            order_reference=ORDER, terms_hash=TERMS) == result
    with pytest.raises(PaymentUnverified):
        verify(proofs, challenge)


@pytest.mark.parametrize('change', [
    {'actor': 'other'}, {'session_hash': 'ef' * 32}, {'order_reference': 'goods/other'},
    {'terms_hash': 'ef' * 32}, {'signature': '0x'}, {'signature': '0x' + '00' * 65},
    {'signature': '0x' + format(5, '064x') + format(1, '064x') + '1b'},
    {'rpc': ReadRPC(chain='0x1')}, {'rpc': ReadRPC(code='0x6000')},
    {'rpc': ReadRPC(code=None)}, {'rpc': ReadRPC(chain=True)},
])
def test_invalid_or_substituted_proof_never_becomes_usable(proofs, change):
    store, _, _ = proofs
    challenge = issue(proofs)
    with pytest.raises((ValueError, PaymentUnverified)):
        verify(proofs, challenge, **change)
    with pytest.raises(PaymentUnverified):
        store.require(challenge['id'], actor=ACTOR, session_hash=SESSION,
                      order_reference=ORDER, terms_hash=TERMS)
    assert verify(proofs, challenge)['payment_authorized'] is False


def test_wrong_key_or_changed_message_is_rejected(proofs):
    challenge = issue(proofs)
    other = Account.create()
    for signature in [signed(other, challenge['message']),
                      signed(proofs[2], challenge['message'].replace('44005', '1'))]:
        with pytest.raises(PaymentUnverified):
            verify(proofs, challenge, signature=signature)


@pytest.mark.parametrize('after_verify', [False, True])
def test_expiry_at_exact_boundary_and_clock_rollback_fail_closed(proofs, after_verify):
    store, now, _ = proofs
    challenge = issue(proofs)
    if after_verify:
        verify(proofs, challenge)
    for instant in [challenge['expires_at'], challenge['issued_at'] - 1]:
        now[0] = instant
        with pytest.raises(PaymentUnverified):
            (lambda: store.require(challenge['id'], actor=ACTOR, session_hash=SESSION,
                                   order_reference=ORDER, terms_hash=TERMS))() if after_verify else verify(proofs, challenge)


def test_expiry_during_rpc_never_consumes_challenge(proofs):
    store, now, _ = proofs
    challenge = issue(proofs)
    class SlowRPC(ReadRPC):
        def call(self, method, params):
            now[0] = challenge['expires_at']
            return super().call(method, params)
    with pytest.raises(PaymentUnverified):
        verify(proofs, challenge, rpc=SlowRPC())
    with store.engine.connect() as conn:
        assert conn.execute(text('SELECT consumed_at FROM aevum_wallet_challenges')).scalar_one() is None


def test_racing_replay_has_one_winner(proofs):
    challenge = issue(proofs)
    def attempt(_):
        try:
            return verify(proofs, challenge)
        except PaymentUnverified:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(4)))
    assert sum(value is not None for value in results) == 1


def test_new_nonce_and_request_id_cannot_reuse_previous_signature(proofs):
    first, second = issue(proofs), issue(proofs)
    assert first['id'] != second['id'] and first['message'] != second['message']
    with pytest.raises(PaymentUnverified):
        verify(proofs, second, signature=signed(proofs[2], first['message']))
    assert verify(proofs, first)['proof_id'] == first['id']
    assert verify(proofs, second)['proof_id'] == second['id']


@pytest.mark.parametrize('change', [{'actor': 'other'}, {'session_hash': 'ef' * 32},
    {'order_reference': 'goods/other'}, {'terms_hash': 'ef' * 32}])
def test_verified_proof_does_not_authorize_changed_scope(proofs, change):
    store, _, _ = proofs
    challenge = issue(proofs)
    verify(proofs, challenge)
    fields = dict(actor=ACTOR, session_hash=SESSION, order_reference=ORDER, terms_hash=TERMS)
    fields.update(change)
    with pytest.raises(PaymentUnverified):
        store.require(challenge['id'], **fields)


def test_revoke_before_signature_blocks_verification(proofs):
    challenge = issue(proofs)
    proofs[0].revoke(challenge['id'], actor=ACTOR)
    with pytest.raises(PaymentUnverified):
        verify(proofs, challenge)


def test_noncanonical_signature_and_rpc_failure_do_not_consume_proof(proofs):
    challenge = issue(proofs)
    signature = bytes.fromhex(signed(proofs[2], challenge['message'])[2:])
    order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    high_s = (order - int.from_bytes(signature[32:64])).to_bytes(32)
    for raw in [signature[:-1] + bytes([signature[-1] - 27]),
                signature[:32] + high_s + signature[-1:]]:
        with pytest.raises(PaymentUnverified):
            verify(proofs, challenge, signature='0x' + raw.hex())
    class OfflineRPC:
        def call(self, method, params):
            raise TimeoutError('synthetic timeout')
    with pytest.raises(TimeoutError):
        verify(proofs, challenge, rpc=OfflineRPC())
    assert verify(proofs, challenge)['payment_authorized'] is False


def test_schema_checksum_or_nonce_constraint_drift_fails_startup(proofs):
    store, _, _ = proofs
    with store.engine.begin() as conn:
        conn.execute(text("ALTER TABLE aevum_wallet_challenges DROP CONSTRAINT aevum_wallet_challenges_nonce_key"))
    with pytest.raises(PaymentUnverified):
        WalletProofs(store.engine, origin=ORIGIN)
    with pytest.raises(PaymentUnverified):
        migrate_wallet_proofs(store.engine)


def test_sqlite_cannot_silently_replace_postgres(tmp_path):
    from sqlalchemy import create_engine
    engine = create_engine('sqlite:///' + str(tmp_path / 'wallets.sqlite'))
    try:
        with pytest.raises(ValueError):
            migrate_wallet_proofs(engine)
        with pytest.raises(ValueError):
            WalletProofs(engine, origin=ORIGIN)
    finally:
        engine.dispose()


def test_revocation_is_actor_scoped_and_persists(proofs):
    store, _, _ = proofs
    challenge = issue(proofs)
    verify(proofs, challenge)
    with pytest.raises(PaymentUnverified):
        store.revoke(challenge['id'], actor='other')
    store.revoke(challenge['id'], actor=ACTOR)
    store.revoke(challenge['id'], actor=ACTOR)
    with pytest.raises(PaymentUnverified):
        store.require(challenge['id'], actor=ACTOR, session_hash=SESSION,
                      order_reference=ORDER, terms_hash=TERMS)


def test_origin_change_and_stored_message_drift_are_rejected(proofs):
    store, now, _ = proofs
    challenge = issue(proofs)
    another = WalletProofs(store.engine, origin='https://other.example', clock=lambda: now[0])
    with pytest.raises(PaymentUnverified):
        another.verify(challenge['id'], actor=ACTOR, session_hash=SESSION,
                       order_reference=ORDER, terms_hash=TERMS,
                       signature=signed(proofs[2], challenge['message']), rpc=ReadRPC())
    with store.engine.begin() as conn:
        conn.execute(text("UPDATE aevum_wallet_challenges SET message=message || 'tampered'"))
    with pytest.raises(PaymentUnverified):
        verify(proofs, challenge)


@pytest.mark.parametrize('origin', ['http://ifdeal.tech', 'https://user@ifdeal.tech',
    'https://ifdeal.tech/path', 'https://ifdeal.tech?x=y', 'https://ifdeal.tech#x', 'https://ifdeal.tech/'])
def test_untrusted_origin_configuration_is_rejected(pg_engine, origin):
    with pytest.raises(ValueError):
        WalletProofs(pg_engine, origin=origin)


@pytest.mark.parametrize('change', [{'actor': ''}, {'actor': 'x\n'}, {'session_hash': 'raw-cookie'},
    {'terms_hash': 'not-a-hash'}, {'order_reference': ''}, {'order_reference': 'x\ny'},
    {'address': '0x' + '00' * 20}, {'address': 'not-a-wallet'}])
def test_invalid_challenge_inputs_are_rejected(proofs, change):
    with pytest.raises(ValueError):
        issue(proofs, **change)
