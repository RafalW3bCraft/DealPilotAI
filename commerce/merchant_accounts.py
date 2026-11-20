"""Isolated merchant identities. Expose bootstrap_owner only through an internal CLI."""
from __future__ import annotations

import hashlib
import re
import secrets
from time import time
from uuid import uuid4

from sqlalchemy import (
    BigInteger, Column, ForeignKey, ForeignKeyConstraint, MetaData, String,
    Table, UniqueConstraint, create_engine, delete, event, insert, select, update,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

ROLES = frozenset({"owner", "operator", "viewer"})
metadata = MetaData()
PREFIX = "merchant_identity_"

organizations = Table(
    PREFIX + "organizations", metadata,
    Column("id", String(64), primary_key=True),
    Column("name", String(200), nullable=False),
    Column("email_domain", String(253), nullable=False),
)
users = Table(
    PREFIX + "users", metadata,
    Column("id", String(64), primary_key=True),
    Column("email", String(254), nullable=False, unique=True),
    Column("password_hash", String(512), nullable=False),
)
memberships = Table(
    PREFIX + "memberships", metadata,
    Column("user_id", String(64), ForeignKey(users.c.id), primary_key=True),
    Column("organization_id", String(64), ForeignKey(organizations.c.id),
           primary_key=True),
    Column("role", String(16), nullable=False),
)
invitations = Table(
    PREFIX + "invitations", metadata,
    Column("id", String(64), primary_key=True),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("organization_id", String(64), ForeignKey(organizations.c.id),
           nullable=False),
    Column("email", String(254), nullable=False),
    Column("role", String(16), nullable=False),
    Column("expires_at", BigInteger, nullable=False),
    Column("consumed_at", BigInteger),
)
invitation_issuers = Table(
    PREFIX + "invitation_issuers", metadata,
    Column("invitation_id", String(64), ForeignKey(invitations.c.id), primary_key=True),
    Column("user_id", String(64), ForeignKey(users.c.id), nullable=False),
)
sessions = Table(
    PREFIX + "sessions", metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("user_id", String(64), nullable=False),
    Column("organization_id", String(64), nullable=False),
    Column("expires_at", BigInteger, nullable=False),
    ForeignKeyConstraint(
        ["user_id", "organization_id"],
        [memberships.c.user_id, memberships.c.organization_id],
        ondelete="CASCADE",
    ),
)

_EMAIL = re.compile(
    r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z"
)


def _email(value):
    if not isinstance(value, str):
        raise ValueError("Invalid email")
    value = value.strip().lower()
    local = value.split("@", 1)[0]
    if (len(value) > 254 or len(local) > 64 or not _EMAIL.fullmatch(value)
            or local.startswith(".") or local.endswith(".") or ".." in local):
        raise ValueError("Invalid email")
    return value


def _password(value):
    if not isinstance(value, str) or not 12 <= len(value) <= 1024:
        raise ValueError("Password must contain 12–1024 characters")
    return value


def _digest(token):
    if not isinstance(token, str) or not 32 <= len(token) <= 256:
        raise ValueError("Invalid token")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _identity(user_id, organization_id, role, email):
    return dict(user_id=user_id, organization_id=organization_id,
                role=role, email=email)


class MerchantAccounts:
    SESSION_TTL = 86400
    INVITATION_TTL = 86400

    def __init__(self, db_url):
        url = make_url(db_url)
        backend = url.get_backend_name()
        if backend not in {"sqlite", "postgresql"}:
            raise ValueError("SQLite or PostgreSQL is required")
        if backend == "sqlite" and (
            not url.database or ":memory:" in url.database
            or url.query.get("mode") == "memory"
        ):
            raise ValueError("A durable database is required")
        options = {"connect_args": {"timeout": 30}} if backend == "sqlite" else {}
        self.engine = create_engine(url, echo=False, hide_parameters=True, **options)
        if backend == "sqlite":
            @event.listens_for(self.engine, "connect")
            def enable_foreign_keys(connection, _):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        metadata.create_all(self.engine)
        self._dummy_hash = generate_password_hash(secrets.token_urlsafe(32))

    def close(self):
        self.engine.dispose()

    def bootstrap_owner(self, email, password, organization_name):
        """Internal provisioning operation; never expose as a public signup API."""
        email = _email(email)
        password_hash = generate_password_hash(_password(password))
        if (not isinstance(organization_name, str)
                or not 1 <= len(organization_name.strip()) <= 200):
            raise ValueError("Invalid organization name")
        user_id, organization_id = str(uuid4()), str(uuid4())
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(organizations).values(
                    id=organization_id, name=organization_name.strip(),
                    email_domain=email.rsplit("@", 1)[1],
                ))
                connection.execute(insert(users).values(
                    id=user_id, email=email, password_hash=password_hash,
                ))
                connection.execute(insert(memberships).values(
                    user_id=user_id, organization_id=organization_id, role="owner",
                ))
        except IntegrityError:
            raise ValueError("Owner provisioning failed") from None
        return _identity(user_id, organization_id, "owner", email)

    def _resolve(self, connection, token):
        try:
            token_hash = _digest(token)
        except ValueError:
            raise PermissionError("Invalid or expired session") from None
        statement = (
            select(users.c.id, users.c.email, memberships.c.organization_id,
                   memberships.c.role)
            .select_from(sessions.join(
                memberships,
                (sessions.c.user_id == memberships.c.user_id)
                & (sessions.c.organization_id == memberships.c.organization_id),
            ).join(users, users.c.id == memberships.c.user_id))
            .where(sessions.c.token_hash == token_hash,
                   sessions.c.expires_at > int(time()))
        )
        row = connection.execute(statement).mappings().first()
        if row is None or row["role"] not in ROLES:
            raise PermissionError("Invalid or expired session")
        return _identity(row["id"], row["organization_id"],
                         row["role"], row["email"])

    def _require(self, connection, token, organization_id, roles):
        if isinstance(roles, str) or not roles or not set(roles) <= ROLES:
            raise ValueError("Invalid allowed roles")
        identity = self._resolve(connection, token)
        if (identity["organization_id"] != organization_id
                or identity["role"] not in roles):
            raise PermissionError("Access denied")
        return identity

    def resolve_session(self, token):
        with self.engine.connect() as connection:
            return self._resolve(connection, token)

    def require_role(self, token, organization_id, roles):
        with self.engine.connect() as connection:
            return self._require(connection, token, organization_id, roles)

    def invite(self, owner_token, organization_id, email, role="viewer",
               ttl=INVITATION_TTL):
        email = _email(email)
        if role not in ROLES:
            raise ValueError("Invalid role")
        if type(ttl) is not int or not 1 <= ttl <= 604800:
            raise ValueError("Invitation lifetime must be 1–604800 seconds")
        token = secrets.token_urlsafe(32)
        with self.engine.begin() as connection:
            issuer = self._require(connection, owner_token, organization_id, {"owner"})
            domain = connection.execute(select(organizations.c.email_domain).where(
                organizations.c.id == organization_id,
            )).scalar_one()
            if email.rsplit("@", 1)[1] != domain:
                raise ValueError("Email domain does not match organization")
            invitation_id = str(uuid4())
            connection.execute(insert(invitations).values(
                id=invitation_id, token_hash=_digest(token),
                organization_id=organization_id, email=email, role=role,
                expires_at=int(time()) + ttl,
            ))
            connection.execute(insert(invitation_issuers).values(
                invitation_id=invitation_id, user_id=issuer["user_id"],
            ))
        return token

    def revoke_invitation(self, owner_token, organization_id, invitation_token):
        """Invalidate a pending invitation. A concurrent acceptance has one winner."""
        token_hash = _digest(invitation_token)
        with self.engine.begin() as connection:
            self._require(connection, owner_token, organization_id, {"owner"})
            changed = connection.execute(update(invitations).where(
                invitations.c.token_hash == token_hash,
                invitations.c.organization_id == organization_id,
                invitations.c.consumed_at.is_(None),
            ).values(consumed_at=int(time())))
            return changed.rowcount == 1

    def accept_invitation(self, token, password):
        token_hash = _digest(token)
        password = _password(password)
        password_hash = generate_password_hash(password)
        now = int(time())
        try:
            with self.engine.begin() as connection:
                # Lock the issuing membership before consuming the invitation.
                # Pending records from versions without issuer provenance fail closed.
                issuer = connection.execute(select(memberships.c.user_id).select_from(
                    invitations.join(invitation_issuers,
                        invitation_issuers.c.invitation_id == invitations.c.id).join(
                        memberships,
                        (memberships.c.user_id == invitation_issuers.c.user_id)
                        & (memberships.c.organization_id == invitations.c.organization_id),
                    )
                ).where(
                    invitations.c.token_hash == token_hash,
                    memberships.c.role == "owner",
                ).with_for_update(of=memberships)).first()
                if issuer is None:
                    raise ValueError("Invalid or expired invitation")
                invitation = connection.execute(
                    update(invitations).where(
                        invitations.c.token_hash == token_hash,
                        invitations.c.consumed_at.is_(None),
                        invitations.c.expires_at > now,
                    ).values(consumed_at=now).returning(
                        invitations.c.email, invitations.c.organization_id,
                        invitations.c.role,
                    )
                ).mappings().first()
                if invitation is None:
                    raise ValueError("Invalid or expired invitation")
                user = connection.execute(select(users).where(
                    users.c.email == invitation["email"],
                )).mappings().first()
                if user is None:
                    user_id = str(uuid4())
                    connection.execute(insert(users).values(
                        id=user_id, email=invitation["email"],
                        password_hash=password_hash,
                    ))
                else:
                    if not check_password_hash(user["password_hash"], password):
                        raise PermissionError("Existing account credentials required")
                    user_id = user["id"]
                connection.execute(insert(memberships).values(
                    user_id=user_id,
                    organization_id=invitation["organization_id"],
                    role=invitation["role"],
                ))
                result = _identity(user_id, invitation["organization_id"],
                                   invitation["role"], invitation["email"])
        except IntegrityError:
            raise ValueError("Invitation cannot be accepted") from None
        return result

    def login(self, email, password, organization_id):
        try:
            email, password = _email(email), _password(password)
        except ValueError:
            raise PermissionError("Invalid credentials") from None
        token = secrets.token_urlsafe(32)
        with self.engine.begin() as connection:
            user = connection.execute(select(users).where(
                users.c.email == email,
            )).mappings().first()
            valid = check_password_hash(
                user["password_hash"] if user else self._dummy_hash, password,
            )
            if user is None or not valid:
                raise PermissionError("Invalid credentials")
            role = connection.execute(select(memberships.c.role).where(
                memberships.c.user_id == user["id"],
                memberships.c.organization_id == organization_id,
            )).scalar_one_or_none()
            if role not in ROLES:
                raise PermissionError("Invalid credentials")
            connection.execute(insert(sessions).values(
                token_hash=_digest(token), user_id=user["id"],
                organization_id=organization_id,
                expires_at=int(time()) + self.SESSION_TTL,
            ))
        return token

    def revoke_session(self, token):
        with self.engine.begin() as connection:
            connection.execute(delete(sessions).where(
                sessions.c.token_hash == _digest(token),
            ))

    def revoke_user_sessions(self, owner_token, organization_id, user_id):
        with self.engine.begin() as connection:
            self._require(connection, owner_token, organization_id, {"owner"})
            exists = connection.execute(select(memberships.c.user_id).where(
                memberships.c.organization_id == organization_id,
                memberships.c.user_id == user_id,
            )).first()
            if exists is None:
                raise PermissionError("Access denied")
            connection.execute(delete(sessions).where(
                sessions.c.organization_id == organization_id,
                sessions.c.user_id == user_id,
            ))
