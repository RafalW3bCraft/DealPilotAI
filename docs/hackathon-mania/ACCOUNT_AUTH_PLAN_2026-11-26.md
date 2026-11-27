# Shopper and merchant account work — 2026-11-26

## Current implementation

Merchant accounts use email and password, explicit organization selection,
hashed passwords and expiring, revocable database sessions. An owner can issue
an invitation to the same email domain. An invited person can accept a one-use
code and then sign in; the application does not send invitations by email and
possession of an invitation is not independent proof of email ownership. An
existing account must supply its existing password when accepting an invitation.
The public staging account feature remains disabled. Its in-process request
limiter is not a distributed ingress control and does not justify enabling it.

Shopper sessions currently use a browser-scoped actor ID, and orders compare
that actor ID with the stored buyer ID. There is no shopper email registration,
verified email delivery, password recovery or durable account-to-order mapping.
Merchant accounts and shoppers must not share roles or implicitly acquire one
another's orders.

## Next implementation steps

1. Select and configure a supported email identity provider and verify email
   ownership, recovery, rate limiting, session revocation and logout. For the
   existing Firebase project, consult [Firebase Authentication](https://firebase.google.com/docs/auth/web/password-auth)
   and [server session cookies](https://firebase.google.com/docs/auth/admin/manage-cookies).
2. Define an immutable shopper identity mapping and explicit, atomic guest-order
   claiming rules. Verify that session rotation does not transfer another buyer's
   orders, and preserve prior order records. Never authorize by email string alone.
3. Implement shopper registration, sign-in, sign-out, recovery and error states;
   use short-lived sessions, CSRF protection and server-side identity checks.
4. Test cross-account order isolation, unverified emails, replay, session expiry,
   token revocation, rate limits, guest checkout, restart and mobile browsers.
5. Establish shared trusted-ingress rate limits, email delivery configuration,
   operational support, privacy notices and independent security review before
   enabling either account flow publicly.

No shopper identity provider or public self-service registration is enabled by
this checkpoint. Payment authority remains separate from identity.

## Shopper identity checkpoint — 2026-11-26

`commerce/shopper_identity.py` now maps a Firebase project and a subject already
verified by a trusted caller to a stable random actor ID. It neither validates
provider tokens nor attaches existing guest orders. It is not wired to the web
application. SQLite concurrency and restart were tested; PostgreSQL has not been
verified for this table and production migration/rollback procedures are open.

`commerce/firebase_shopper_session.py` provides a fail-closed adapter for the
Firebase Admin SDK methods: it requires verified email, the expected project,
recent sign-in when creating a one-hour cookie and revocation checks on token and
session verification. Tests inject SDK doubles; the Admin SDK is not installed or
pinned, and no real Firebase project authentication has been exercised. The
adapter has no public routes, UI, provider initialization or cookie-setting
policy yet. See [Firebase ID token verification](https://firebase.google.com/docs/auth/admin/verify-id-tokens),
[session cookies](https://firebase.google.com/docs/auth/admin/manage-cookies)
and the [Admin Python API](https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth).

Remaining steps include SDK dependency pinning and a real isolated provider
configuration; CSRF-protected session routes with secure, HttpOnly cookies;
registration, email verification, recovery, logout and inaccessible-provider
states; explicit atomic guest-order claims with concurrency and cross-account
coverage; PostgreSQL migrations; shared trusted-ingress controls; independent
security review and genuine end-to-end verification. The adapter alone is not a
working registration or authorization system.

## 2026-11-27 local verification

Firebase Admin 7.8.0 and its resolved dependencies were pinned in the lockfile
and installed in an isolated Python 3.13 environment. SDK initialization with
an explicit project ID succeeded and an invalid token was rejected; this did not
verify a real user, email delivery, revocation or provider credentials. The
existing session route module sets a Secure, HttpOnly, SameSite=Lax cookie and
requires CSRF for login/logout, but is not registered or enabled in the app.
The shopper identity mapping passed a concurrency and restart test against a
disposable local PostgreSQL 17 container named `dealpilot_test`. It does not
provide order claiming or authenticate the caller by itself. Firebase provider
setup, real accounts, UI, session integration, migrations and all release gates
above remain outstanding.

## 2026-11-27 guest-order claim groundwork

`commerce/guest_order_claims.py` implements an explicit, one-time read-access
grant for an individual order when the verified caller supplies a matching
server-side guest actor and shopper actor. It preserves the original buyer,
quote and payment state. Competing shopper claims have one winner. This is a
service boundary, not an HTTP endpoint: the caller must enforce authenticated
identity, CSRF and explicit consent and must never trust actor IDs supplied by a
browser. It is not wired into order authorization. SQLite and disposable
PostgreSQL 17 tests passed; versioned schema migration and independent security
review remain required before activation. Logout currently clears only the local
Firebase session cookie, not all devices or a stolen copy.

## 2026-11-27 shopper UI and claim integration

The optional `register_shopper_session` blueprint can now expose a shopper page
with Firebase email/password sign-in, registration, verification resend,
recovery and local sign-out. The SDK uses in-memory client persistence. Its
session and explicit order-claim POST routes require CSRF; the claim derives
both identities server-side and never accepts actor IDs from the request. A
verified account can read an explicitly claimed order while the status endpoint
skips the payment reconciliation normally available to the original owner.
These components are not registered by the main application and are disabled on
the public site. Browser tests use Firebase SDK doubles; no actual Firebase
registration, email delivery, reset or revoked-token flow was verified.

The documented Identity Platform project configuration GET returned HTTP 403 on
2026-11-27, so email/password enablement and authorized-domain settings remain
unverified. Required before activation: project permissions/configuration,
versioned database migrations, trusted shared ingress limits, real provider and
email tests, monitoring, privacy/support procedures and independent security
review. Logout clears this browser's session cookie, not all devices. See
[Firebase password authentication](https://firebase.google.com/docs/auth/web/password-auth)
and [session management](https://firebase.google.com/docs/auth/admin/manage-cookies).

## 2026-11-27 Firebase configuration confirmed

The user enabled email/password and added `ifdeal.tech` in Firebase. An
authenticated read-only project configuration request returned HTTP 200 and
confirmed both settings. An explicitly enabled local demo profile now wires the
Firebase Admin runtime, shopper page, session routes and guest-order claim
service. `ENABLE_SHOPPER_ACCOUNTS` defaults to false and startup rejects it
outside demo mode pending the release gates. This profile is intended only for
isolated local testing: demo mode permits legacy demo capabilities and is not
suitable for public hosting. A real verified email registration, recovery,
revocation and order claim have not yet been tested. Shared ingress protection,
versioned migrations and independent security review remain open.
