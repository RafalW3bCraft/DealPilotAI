from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select

import commerce.merchant_accounts as module
from commerce.merchant_accounts import (
    MerchantAccounts, invitations, sessions, users,
)

PASSWORD = "correct-horse-battery-123"
OTHER_PASSWORD = "another-secure-password-123"


@pytest.fixture
def accounts(tmp_path):
    service = MerchantAccounts(f"sqlite:///{tmp_path / 'merchant.sqlite'}")
    yield service
    service.close()


@pytest.fixture
def owner(accounts):
    identity = accounts.bootstrap_owner("owner@example.com", PASSWORD, "Shop")
    token = accounts.login(identity["email"], PASSWORD, identity["organization_id"])
    return identity, token


def add_member(accounts, owner, email="staff@example.com", role="viewer"):
    identity, owner_token = owner
    invitation = accounts.invite(
        owner_token, identity["organization_id"], email, role,
    )
    member = accounts.accept_invitation(invitation, PASSWORD)
    token = accounts.login(email, PASSWORD, identity["organization_id"])
    return member, token


def test_durable_database_required():
    with pytest.raises(ValueError, match="durable"):
        MerchantAccounts("sqlite:///:memory:")
    with pytest.raises(ValueError, match="durable"):
        MerchantAccounts("sqlite://")


def test_bootstrap_login_persistence_and_secret_hashing(accounts, owner):
    identity, token = owner
    invitation = accounts.invite(
        token, identity["organization_id"], "staff@example.com",
    )
    with accounts.engine.connect() as connection:
        password_hash = connection.execute(select(users.c.password_hash)).scalar_one()
        session_hash = connection.execute(select(sessions.c.token_hash)).scalar_one()
        invite_hash = connection.execute(
            select(invitations.c.token_hash),
        ).scalar_one()
    assert password_hash != PASSWORD
    assert session_hash != token
    assert invite_hash != invitation
    assert len(session_hash) == len(invite_hash) == 64
    reopened = MerchantAccounts(accounts.engine.url)
    try:
        assert reopened.resolve_session(token) == identity
    finally:
        reopened.close()


@pytest.mark.parametrize("role", ["owner", "operator", "viewer"])
def test_invited_role_and_default_deny(accounts, owner, role):
    member, token = add_member(accounts, owner, role=role)
    assert accounts.require_role(
        token, member["organization_id"], {role},
    ) == member
    if role != "owner":
        with pytest.raises(PermissionError):
            accounts.invite(
                token, member["organization_id"], "next@example.com",
            )
        with pytest.raises(PermissionError):
            accounts.revoke_user_sessions(
                token, member["organization_id"], member["user_id"],
            )


def test_invitation_is_single_use(accounts, owner):
    identity, token = owner
    invitation = accounts.invite(
        token, identity["organization_id"], "staff@example.com",
    )
    accounts.accept_invitation(invitation, PASSWORD)
    with pytest.raises(ValueError):
        accounts.accept_invitation(invitation, PASSWORD)


def test_expired_invitation_and_session(accounts, owner, monkeypatch):
    identity, token = owner
    now = int(module.time())
    monkeypatch.setattr(module, "time", lambda: now)
    invitation = accounts.invite(
        token, identity["organization_id"], "staff@example.com", ttl=10,
    )
    monkeypatch.setattr(module, "time", lambda: now + 10)
    with pytest.raises(ValueError):
        accounts.accept_invitation(invitation, PASSWORD)
    monkeypatch.setattr(module, "time", lambda: now + accounts.SESSION_TTL + 1)
    with pytest.raises(PermissionError):
        accounts.resolve_session(token)


def test_cross_tenant_access_and_revocation(accounts, owner):
    first, first_token = owner
    second = accounts.bootstrap_owner(
        "owner@second.com", PASSWORD, "Second Shop",
    )
    second_token = accounts.login(
        second["email"], PASSWORD, second["organization_id"],
    )
    with pytest.raises(PermissionError):
        accounts.require_role(first_token, second["organization_id"], {"owner"})
    with pytest.raises(PermissionError):
        accounts.invite(
            first_token, second["organization_id"], "staff@second.com",
        )
    with pytest.raises(PermissionError):
        accounts.login(first["email"], PASSWORD, second["organization_id"])
    with pytest.raises(PermissionError):
        accounts.revoke_user_sessions(
            first_token, first["organization_id"], second["user_id"],
        )
    assert accounts.resolve_session(second_token) == second


def test_owner_revokes_all_target_sessions_only(accounts, owner):
    member, token = add_member(accounts, owner)
    second_token = accounts.login(
        member["email"], PASSWORD, member["organization_id"],
    )
    owner_identity, owner_token = owner
    accounts.revoke_user_sessions(
        owner_token, member["organization_id"], member["user_id"],
    )
    for revoked in (token, second_token):
        with pytest.raises(PermissionError):
            accounts.resolve_session(revoked)
    assert accounts.resolve_session(owner_token) == owner_identity


def test_self_revocation_is_idempotent(accounts, owner):
    _, token = owner
    accounts.revoke_session(token)
    accounts.revoke_session(token)
    with pytest.raises(PermissionError):
        accounts.resolve_session(token)


@pytest.mark.parametrize("email", [
    "invalid", "x@other.com", "x@sub.example.com", "x@example.com.attacker.org",
    "a..b@example.com", ".a@example.com", "a.@example.com",
])
def test_invitation_email_validation(accounts, owner, email):
    identity, token = owner
    with pytest.raises(ValueError):
        accounts.invite(token, identity["organization_id"], email)


def test_existing_account_password_cannot_be_reset_by_invitation(accounts, owner):
    identity, token = owner
    existing = accounts.bootstrap_owner(
        "existing@example.com", PASSWORD, "Other Shop",
    )
    invitation = accounts.invite(
        token, identity["organization_id"], existing["email"], "operator",
    )
    with pytest.raises(PermissionError):
        accounts.accept_invitation(invitation, OTHER_PASSWORD)
    accepted = accounts.accept_invitation(invitation, PASSWORD)
    assert accepted["user_id"] == existing["user_id"]
    original_token = accounts.login(
        existing["email"], PASSWORD, existing["organization_id"],
    )
    assert accounts.resolve_session(original_token) == existing


def test_concurrent_acceptance_has_exactly_one_winner(accounts, owner):
    identity, token = owner
    invitation = accounts.invite(
        token, identity["organization_id"], "staff@example.com",
    )

    def accept():
        try:
            accounts.accept_invitation(invitation, PASSWORD)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: accept(), range(2)))
    assert sorted(results) == [False, True]


def test_bad_credentials_tokens_and_roles(accounts, owner):
    identity, token = owner
    for email, password in [
        (identity["email"], OTHER_PASSWORD),
        ("unknown@example.com", PASSWORD),
        (identity["email"], "short"),
    ]:
        with pytest.raises(PermissionError):
            accounts.login(email, password, identity["organization_id"])
    with pytest.raises(PermissionError):
        accounts.resolve_session("invalid")
    with pytest.raises(ValueError):
        accounts.require_role(token, identity["organization_id"], set())
    with pytest.raises(ValueError):
        accounts.require_role(token, identity["organization_id"], "owner")
    with pytest.raises(ValueError):
        accounts.invite(
            token, identity["organization_id"], "staff@example.com", "admin",
        )
    with pytest.raises(ValueError):
        accounts.invite(
            token, identity["organization_id"], "staff@example.com", ttl=True,
        )


def test_invitation_revocation_is_owner_scoped_and_durable(accounts, owner):
    identity, token = owner
    invitation = accounts.invite(token, identity['organization_id'], 'new@example.com')
    viewer, viewer_token = add_member(accounts, owner)
    with pytest.raises(PermissionError):
        accounts.revoke_invitation(viewer_token, identity['organization_id'], invitation)
    assert accounts.revoke_invitation(token, identity['organization_id'], invitation)
    assert not accounts.revoke_invitation(token, identity['organization_id'], invitation)
    reopened = MerchantAccounts(accounts.engine.url)
    try:
        with pytest.raises(ValueError, match='Invalid or expired invitation'):
            reopened.accept_invitation(invitation, PASSWORD)
    finally:
        reopened.close()


def test_invitation_from_former_owner_cannot_be_accepted(accounts, owner):
    identity, token = owner
    invitation = accounts.invite(token, identity['organization_id'], 'new@example.com')
    from sqlalchemy import update
    from commerce.merchant_accounts import memberships
    with accounts.engine.begin() as connection:
        connection.execute(update(memberships).where(
            memberships.c.user_id == identity['user_id'],
            memberships.c.organization_id == identity['organization_id'],
        ).values(role='viewer'))
    with pytest.raises(ValueError, match='Invalid or expired invitation'):
        accounts.accept_invitation(invitation, PASSWORD)


def test_revocation_and_acceptance_have_exactly_one_winner(accounts, owner):
    identity, token = owner
    invitation = accounts.invite(token, identity['organization_id'], 'race@example.com')

    def accept():
        try:
            accounts.accept_invitation(invitation, PASSWORD)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        accepted = executor.submit(accept)
        revoked = executor.submit(accounts.revoke_invitation, token,
                                  identity['organization_id'], invitation)
        assert accepted.result() != revoked.result()


def test_pending_legacy_invitation_without_issuer_fails_closed(accounts, owner):
    from sqlalchemy import delete
    from commerce.merchant_accounts import invitation_issuers
    identity, token = owner
    invitation = accounts.invite(token, identity['organization_id'], 'legacy@example.com')
    with accounts.engine.begin() as connection:
        connection.execute(delete(invitation_issuers))
    with pytest.raises(ValueError, match='Invalid or expired invitation'):
        accounts.accept_invitation(invitation, PASSWORD)
