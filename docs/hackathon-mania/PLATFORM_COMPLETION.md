# Platform completion checkpoint — 2026-11-27

Latest source `5347144` is deployed as revision `00018-xel` at ifdeal.tech, with public account
and tenant-payment gates off. Added reviewed sandbox order recovery and manual
fulfillment, pre-dispatch expiry and baseline/header cache fixes. 972 local tests
passed; exact-source remote CI 45996700235 also passed. Real merchant items and
final private sign-in remain operator dependencies; qualifying sponsor evidence
and financial operational engineering remain incomplete. See
[latest checkpoint](TENANT_ORDERS_2026-11-27.md) and
[evidence](evidence/tenant_orders_2026-11-27.json).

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
- Checked migrations 003–008, a read-only managed-schema check, and CLI owner
  bootstrap/legacy linking. No schema or account changes have been applied to
  the hosted environment for this platform checkpoint.

A genuine Featherless request against an isolated synthetic database catalog
passed with the expected SKU and exact price after a documented Qwen template
setting corrected the observed JSON parsing failure. This was not live merchant
inventory or sponsor transaction evidence. See TEST_EVIDENCE.md for commands.

## Current deployed checkpoint

The application image from `d6e5c80` is deployed with account/platform flags
off. The ordinary `ifdeal.tech` URL and mobile popup passed after the Hosting
refresh. Public recommendations stop with empty-catalog guidance; fixture JSON
is restricted to explicit offline mode and cannot reseed non-demo stock.
A rejected candidate's possible legacy inventory writes are retained for audit.

The full suite passed 913 tests with five skips and 86.55% coverage, including
both PostgreSQL suites in the same run. Another 62 SDK/local-provider checks pass. Fresh container installation,
full-process anonymous session persistence and disposable database dump/restore
passed; none proves real Firebase sign-in or hosted recovery.

## Remaining gates

The existing Firebase account is enabled and email-verified by a real read-only
Admin SDK check. Backend session IAM permissions are configured. Actual browser
sign-in and session exchange on the changed flow remain unverified; no password
or verification code is required in chat. The local account page is on port
5057 using the corrected source. A fresh anonymous browser passes its page,
CSRF and cookie checks; no private signed-in operator browser is accessible.

Principal-bound write limits and an opt-in legacy guest cutover now pass 39
focused checks, including PostgreSQL races and explicit order-claim consent.
The increment is deployed with public flags off. Before activation, finish
independent authorization/ingress review, real sign-in, hosted migrations/owner bootstrap,
coordinate the disabled-by-default guest cutover and ownership audit, and obtain
authentic merchant data, privacy/support/retention operations, cleanup scheduling,
hosted backup restore and exact-candidate CI. Tenant-bound physical quotes,
reservations, payments/refunds/disputes remain engineering work. Payments stay
disabled. Sponsor workflows have separate unfinished code and evidence gates.

The original community/support implementation copied no archive source. The
ZIP was removed after checksum validation with provenance retained; unresolved
third-party attribution does not block the original implementation.

## Tenant physical inventory increment

Merchant-bound immutable single-product quotes and unpaid inventory holds are
implemented. Stock is held only after explicit shopper consent, expires at the
original ten-minute quote deadline, and releases without consuming on-hand stock.
Public/AI availability subtracts valid holds. Merchant adjustments share the
product lock and cannot remove reserved units. Duplicate keys bind the original
inputs; a buyer cannot stack active holds for one merchant SKU. Composite foreign
keys, stale-quote rejection, cancellation races and audited expiry are tested.

The 29 focused checks include isolated real PostgreSQL and mobile Chromium.
The new module has 91.95% line coverage; that is not a production certification.
The deployed image contains the feature, but all public account/platform flags
remain off and migration 008 is not applied on staging. Real merchant data and
identity evidence are absent. Payment recipient/order binding, capture/consumption,
refunds, fulfillment and ambiguous-outcome reconciliation remain separate work.
