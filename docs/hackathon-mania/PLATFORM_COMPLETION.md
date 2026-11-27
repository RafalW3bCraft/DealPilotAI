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

## Platform workflows now implemented locally

- Shared database request quotas, owner approval and audited merchant status
  transitions, Firebase-principal membership, and explicit legacy account linking.
- Live tenant catalog reads shared by storefront and AI; private drafts,
  publication, product edits, stock adjustment and validated CSV preview/import.
- Stable public offering identifiers and manually fulfilled service requests.
  Services are not converted into physical stock or checkout cart entries.
- Public community discussions, verified-account writes, author deletion,
  reporting and owner moderation with plain-text rendering.
- Private shopper/merchant support, idempotent sends, unread state, closure,
  selected-message reporting, and bounded visible-page polling with backoff.
- Mobile browser journeys, CSP, CSRF, secure sessions and explicit hosted startup
  gates. Firebase configuration is grouped under deployment/firebase/.
- Checked migrations 003–006, a read-only managed-schema check, and CLI owner
  bootstrap/legacy linking. No schema or account changes have been applied to
  the hosted environment for this platform checkpoint.

A genuine Featherless request against an isolated synthetic database catalog
passed with the expected SKU and exact price after a documented Qwen template
setting corrected the observed JSON parsing failure. This was not live merchant
inventory or sponsor transaction evidence. See TEST_EVIDENCE.md for commands.

## Remaining gates

The new shared-session real Firebase browser test awaits the user at the local
5057 account page. Hosted Firebase permissions, actual merchant data, independent
authorization review, privacy/support/retention operations, cleanup scheduling,
backup restore, final-candidate CI and a verified deployment remain open.
Tenant-scoped quotes, inventory and payment reconciliation remain engineering
work; platform checkout deliberately stays disabled. Sponsor workflows retain
their separate blockers. Source licensing/attribution is still needed before
copying or removing the supplied chat archive.
