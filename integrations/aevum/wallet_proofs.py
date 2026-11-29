"""Optional order-scoped EOA control proofs; no login, payment or public routes.

The trusted caller supplies an authenticated actor, a hash of the current server
session identifier, canonical order reference and immutable terms digest. It must
recheck session revocation and order authority before every protected operation.
Only ERC-191 signatures over server-generated ERC-4361 messages are accepted.
Contract/delegated wallets require a separate ERC-1271 implementation and are
rejected here. The RPC code check is an observation, not settlement evidence.
"""
from datetime import UTC, datetime
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import re
import secrets
import time
from urllib.parse import urlsplit
from uuid import uuid4

from sqlalchemy import inspect, text

from .errors import PaymentUnverified


_MIGRATION = Path(__file__).resolve().parents[2] / 'migrations' / '012_aevum_wallet_proofs.sql'
_LOCK = 873459918
_TTL = 300
_CURVE_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


def _crypto():
    try:
        from eth_account import Account
        from eth_account.messages import encode_defunct
        from eth_utils import to_checksum_address
    except ImportError:
        raise RuntimeError('Install the pinned optional requirements-qday.txt verifier') from None
    return Account, encode_defunct, to_checksum_address


def _origin(value):
    if not isinstance(value, str) or len(value) > 255:
        raise ValueError('An explicit HTTPS wallet-proof origin is required')
    parsed = urlsplit(value)
    if (parsed.scheme != 'https' or parsed.path or parsed.query or parsed.fragment
            or re.fullmatch(r'[a-z0-9]+(?:[.-][a-z0-9]+)*(?::[1-9][0-9]{0,4})?', parsed.netloc) is None
            or parsed.port is not None and parsed.port > 65535
            or value != 'https://' + parsed.netloc):
        raise ValueError('An explicit HTTPS wallet-proof origin is required')
    return value


def _scope(actor, session_hash, order_reference, terms_hash):
    if (not isinstance(actor, str) or re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', actor) is None
            or not isinstance(order_reference, str)
            or re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_:/.-]{0,159}', order_reference) is None
            or any(not isinstance(value, str) or re.fullmatch('[a-f0-9]{64}', value) is None
                   for value in (session_hash, terms_hash))):
        raise ValueError('Trusted actor, session hash and canonical order terms required')
    return dict(actor=actor, session_hash=session_hash, order_reference=order_reference, terms_hash=terms_hash)


def _message(row):
    _, _, checksum = _crypto()
    scope = _scope(row['actor'], row['session_hash'], row['order_reference'], row['terms_hash'])
    digest = hashlib.sha256(json.dumps(scope, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    timestamp = lambda value: datetime.fromtimestamp(value, UTC).isoformat().replace('+00:00', 'Z')
    return (f"{urlsplit(row['origin']).netloc} wants you to sign in with your Ethereum account:\n"
            f"{checksum(row['address'])}\n\n"
            'Verify wallet control for this order. This does not authorize a payment.\n\n'
            f"URI: {row['origin']}/wallet/verify\nVersion: 1\nChain ID: 44005\n"
            f"Nonce: {row['nonce']}\nIssued At: {timestamp(row['issued_at'])}\n"
            f"Expiration Time: {timestamp(row['expires_at'])}\nRequest ID: {row['id']}\n"
            f'Resources:\n- urn:dealpilot:order:{digest}')


def _recover(message, signature):
    if not isinstance(signature, str) or re.fullmatch(r'0x[0-9a-fA-F]{130}', signature) is None:
        raise PaymentUnverified('Wallet proof is invalid or unavailable')
    raw = bytes.fromhex(signature[2:])
    if (raw[-1] not in (27, 28) or not 0 < int.from_bytes(raw[:32]) < _CURVE_ORDER
            or not 0 < int.from_bytes(raw[32:64]) <= _CURVE_ORDER // 2):
        raise PaymentUnverified('Wallet proof is invalid or unavailable')
    account, encode, _ = _crypto()
    from eth_keys.exceptions import BadSignature
    try:
        return account.recover_message(encode(text=message), signature=signature).lower()
    except (ValueError, TypeError, OverflowError, BadSignature):
        raise PaymentUnverified('Wallet proof is invalid or unavailable') from None


def _schema(conn):
    required = {'aevum_wallet_schema', 'aevum_wallet_challenges'}
    existing = {name for name in inspect(conn).get_table_names() if name.startswith('aevum_wallet_')}
    if existing != required:
        raise PaymentUnverified('Wallet-proof schema is missing, partial or unknown')
    checksum = hashlib.sha256(_MIGRATION.read_bytes()).hexdigest()
    if conn.execute(text('SELECT version,checksum FROM aevum_wallet_schema')).all() != [(1, checksum)]:
        raise PaymentUnverified('Wallet-proof schema checksum is unknown')
    # The nonce and primary-key constraints are concurrency/replay boundaries.
    inspector = inspect(conn)
    if (inspector.get_pk_constraint('aevum_wallet_challenges')['constrained_columns'] != ['id']
            or not any(item['column_names'] == ['nonce']
                       for item in inspector.get_unique_constraints('aevum_wallet_challenges'))):
        raise PaymentUnverified('Wallet-proof replay constraints are missing')


def migrate_wallet_proofs(engine):
    """Explicit independent migration; never called by runtime construction."""
    if engine.dialect.name != 'postgresql':
        raise ValueError('Wallet proofs require PostgreSQL')
    with engine.begin() as conn:
        conn.execute(text('SELECT pg_advisory_xact_lock(:lock)'), {'lock': _LOCK})
        if any(name.startswith('aevum_wallet_') for name in inspect(conn).get_table_names()):
            _schema(conn)
            return
        conn.exec_driver_sql(_MIGRATION.read_text(encoding='utf-8'))
        conn.execute(text('INSERT INTO aevum_wallet_schema(version,checksum) VALUES(1,:checksum)'),
                     {'checksum': hashlib.sha256(_MIGRATION.read_bytes()).hexdigest()})


class WalletProofs:
    def __init__(self, engine, *, origin, clock=time.time):
        self.origin = _origin(origin)
        if engine.dialect.name != 'postgresql':
            raise ValueError('Wallet proofs require PostgreSQL')
        _crypto()
        self.engine, self.clock = engine, clock
        with engine.connect() as conn:
            _schema(conn)

    def issue(self, *, actor, session_hash, order_reference, terms_hash, address):
        """Caller authenticates, rate-limits and derives order terms server-side."""
        scope = _scope(actor, session_hash, order_reference, terms_hash)
        if (not isinstance(address, str) or re.fullmatch(r'0x[0-9a-fA-F]{40}', address) is None
                or int(address[2:], 16) == 0):
            raise ValueError('A nonzero EOA wallet address is required')
        now = int(self.clock())
        row = dict(scope, id=uuid4().hex, origin=self.origin, address=address.lower(),
                   nonce=secrets.token_hex(16), issued_at=now, expires_at=now + _TTL)
        row['message'] = _message(row)
        with self.engine.begin() as conn:
            conn.execute(text('''INSERT INTO aevum_wallet_challenges
                (id,actor,session_hash,order_reference,terms_hash,origin,address,nonce,message,issued_at,expires_at)
                VALUES(:id,:actor,:session_hash,:order_reference,:terms_hash,:origin,:address,:nonce,
                       :message,:issued_at,:expires_at)'''), row)
        return {key: row[key] for key in ('id', 'message', 'issued_at', 'expires_at')}

    def _row(self, conn, identifier, scope, *, lock=False):
        if not isinstance(identifier, str) or re.fullmatch('[a-f0-9]{32}', identifier) is None:
            raise PaymentUnverified('Wallet proof is invalid or unavailable')
        row = conn.execute(text('SELECT * FROM aevum_wallet_challenges WHERE id=:id' +
                                (' FOR UPDATE' if lock else '')), {'id': identifier}).mappings().first()
        now = int(self.clock())
        if (row is None or any(row[key] != value for key, value in scope.items())
                or row['origin'] != self.origin or row['revoked_at'] is not None
                or not row['issued_at'] <= now < row['expires_at']
                or row['expires_at'] != row['issued_at'] + _TTL
                or row['message'] != _message(row)):
            raise PaymentUnverified('Wallet proof is invalid or unavailable')
        return dict(row)

    @staticmethod
    def _view(row):
        return dict(proof_id=row['id'], wallet_address=row['address'], chain_id=44005,
                    verified_at=row['consumed_at'], expires_at=row['expires_at'], payment_authorized=False)

    def verify(self, identifier, *, actor, session_hash, order_reference, terms_hash, signature, rpc):
        scope = _scope(actor, session_hash, order_reference, terms_hash)
        with self.engine.connect() as conn:
            row = self._row(conn, identifier, scope)
        if row['consumed_at'] is not None or _recover(row['message'], signature) != row['address']:
            raise PaymentUnverified('Wallet proof is invalid or unavailable')
        # No network IO while holding the transaction lock. Transport must have
        # bounded timeouts; caller injects the reviewed chain-allowlisted client.
        if rpc.call('eth_chainId', []) != '0xabe5' or rpc.call('eth_getCode', [row['address'], 'latest']) != '0x':
            raise PaymentUnverified('Only Aevum externally owned wallets are supported')
        with self.engine.begin() as conn:
            current = self._row(conn, identifier, scope, lock=True)
            if current != row or current['consumed_at'] is not None:
                raise PaymentUnverified('Wallet proof is invalid or unavailable')
            current.update(consumed_at=int(self.clock()), signature=signature)
            conn.execute(text('UPDATE aevum_wallet_challenges SET consumed_at=:consumed_at,signature=:signature WHERE id=:id'),
                         {'id': identifier, 'consumed_at': current['consumed_at'], 'signature': signature})
        return self._view(current)

    def require(self, identifier, *, actor, session_hash, order_reference, terms_hash, connection=None):
        """Short-lived scope check; does not authenticate a platform session."""
        scope = _scope(actor, session_hash, order_reference, terms_hash)
        with (nullcontext(connection) if connection is not None else self.engine.connect()) as conn:
            row = self._row(conn, identifier, scope, lock=connection is not None)
            if (row['consumed_at'] is None or not row['issued_at'] <= row['consumed_at'] < row['expires_at']
                    or _recover(row['message'], row['signature']) != row['address']):
                raise PaymentUnverified('Wallet proof is invalid or unavailable')
        return self._view(row)

    def revoke(self, identifier, *, actor):
        if not isinstance(actor, str) or re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', actor) is None:
            raise ValueError('Trusted actor required')
        with self.engine.begin() as conn:
            row = conn.execute(text('SELECT * FROM aevum_wallet_challenges WHERE id=:id FOR UPDATE'),
                               {'id': identifier}).mappings().first()
            if row is None or row['actor'] != actor:
                raise PaymentUnverified('Wallet proof is invalid or unavailable')
            conn.execute(text('UPDATE aevum_wallet_challenges SET revoked_at=:now WHERE id=:id'),
                         {'id': identifier, 'now': max(int(self.clock()), row['issued_at'])})
