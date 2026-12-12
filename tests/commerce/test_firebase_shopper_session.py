"""Firebase SDK doubles test the boundary, not a real Firebase connection."""
import time
from datetime import timedelta

import pytest

from commerce.firebase_shopper_session import FirebaseShopperSessions, ShopperAuthenticationError
from commerce.shopper_identity import ShopperIdentityStore


class FakeAuth:
    def __init__(self):
        self.claims = {'uid': 'uid-1', 'aud': 'project-one', 'email_verified': True,
                       'auth_time': int(time.time())}
        self.calls = []

    def verify_id_token(self, token, *, app, check_revoked):
        self.calls.append(('verify_id', token, app, check_revoked))
        if token != 'valid':
            raise ValueError('invalid')
        return dict(self.claims)

    def create_session_cookie(self, token, *, expires_in, app):
        self.calls.append(('create', token, expires_in, app))
        return b'cookie'

    def verify_session_cookie(self, cookie, *, app, check_revoked):
        self.calls.append(('verify_session', cookie, app, check_revoked))
        if cookie != 'cookie':
            raise ValueError('revoked')
        return dict(self.claims)


@pytest.fixture
def setup(tmp_path):
    store = ShopperIdentityStore(f"sqlite:///{tmp_path / 'identity.db'}")
    sdk = FakeAuth()
    service = FirebaseShopperSessions(store, sdk, 'sdk-app', 'project-one')
    yield store, sdk, service
    store.close()


def test_verified_recent_login_and_revocation_checked_on_every_resolution(setup):
    _, sdk, service = setup
    assert service.create_session('valid') == 'cookie'
    assert sdk.calls[0] == ('verify_id', 'valid', 'sdk-app', True)
    assert sdk.calls[1] == ('create', 'valid', timedelta(hours=1), 'sdk-app')
    identity = service.resolve_session('cookie')
    assert len(identity) == 32
    assert sdk.calls[-1] == ('verify_session', 'cookie', 'sdk-app', True)
    assert service.resolve_session('cookie') == identity
    with pytest.raises(ShopperAuthenticationError):
        service.resolve_session('revoked')


@pytest.mark.parametrize('change', [
    {'email_verified': False}, {'email_verified': 'true'}, {'aud': 'other'},
    {'uid': ''}, {'auth_time': 0},
    # Compute relative claims during execution, not collection: a full suite
    # can take longer than the 600-second offset before this case runs.
    pytest.param(lambda: {'auth_time': int(time.time()) + 600}, id='future-auth-time'),
    {'auth_time': True},
])
def test_login_rejects_unverified_wrong_project_or_stale_claims(setup, change):
    _, sdk, service = setup
    sdk.claims.update(change() if callable(change) else change)
    with pytest.raises(ShopperAuthenticationError):
        service.create_session('valid')
    assert not any(call[0] == 'create' for call in sdk.calls)


def test_unverified_or_wrong_project_session_is_not_mapped(setup):
    store, sdk, service = setup
    sdk.claims['email_verified'] = False
    with pytest.raises(ShopperAuthenticationError):
        service.resolve_session('cookie')
    sdk.claims['email_verified'] = True
    sdk.claims['aud'] = 'other'
    with pytest.raises(ShopperAuthenticationError):
        service.resolve_session('cookie')
    from sqlalchemy import func, select
    from commerce.shopper_identity import shopper_identities
    with store.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(shopper_identities)).scalar_one() == 0


def test_sdk_failures_are_denied_without_leaking_provider_errors(setup):
    _, _, service = setup
    with pytest.raises(ShopperAuthenticationError, match='Authentication unavailable'):
        service.create_session('invalid')


def test_provider_failure_logging_does_not_expose_token_or_error_message(setup, caplog):
    _, sdk, service = setup
    def fail(*args, **kwargs):
        raise RuntimeError('sensitive-provider-details')
    sdk.verify_id_token = fail
    with pytest.raises(ShopperAuthenticationError):
        service.create_session('secret-token-value')
    assert 'RuntimeError' in caplog.text
    assert 'secret-token-value' not in caplog.text
    assert 'sensitive-provider-details' not in caplog.text
