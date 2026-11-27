# Platform completion checkpoint — 2026-11-27

## Agreed behavior

Platform first. Firebase email accounts serve shoppers and merchant users.
Merchant applications require platform-owner approval before publication.
Merchants enter or CSV-import authentic goods and manually fulfilled services.
Community discussions are publicly readable with verified-account posting.
Messenger is private shopper-to-merchant support, not unrestricted user DMs.
Payments, sponsor evidence and individual submission gates remain independent.

## Shared browser session implementation

`commerce/browser_sessions.py` stores random token hashes, encrypted server-side
payloads, fixed one-hour expiry and optimistic versions. `web/server_session.py`
uses one Secure/HttpOnly/SameSite=Lax `__session` cookie. The encryption key is
derived with a purpose-specific prefix from FLASK_SECRET_KEY; keep that secret
stable across instances. Rotating it invalidates existing sessions. Provider
credentials are not placed in the browser cookie. Login rotates both session ID
and CSRF token, and local logout revokes the database session. This does not
revoke every device's Firebase sessions.

Shopper routes and explicit order-claim access now use this shared session in
the isolated account test profile. Existing guest identity is retained at login
for explicit order claims; no order is implicitly transferred. Inflight writes
cannot recreate revoked sessions. A concurrent update returns 409 and requires
the browser to reload; it is not automatically retried.

Migration `003_browser_sessions.sql` is additive. Apply it after 001/002 before
enabling hosted database sessions. Runtime schema creation is currently used by
isolated tests only. Public shopper accounts remain disabled; the deployed
staging revision still uses its existing session configuration.

## Verified and remaining work

Focused shared-session, shopper route, claim, app-wiring and browser tests passed.
Real PostgreSQL session persistence and competing-update tests also passed
against an isolated local `dealpilot_test` database. These tests do not establish
real Firebase login or email delivery in the changed workflow.

Next: shared request quotas and audit events; account activation gates; merchant
approval and Firebase membership mapping; database storefront catalog; real
merchant data; service requests; community and private support; production
operations and exact-candidate deployment/submission evidence.
