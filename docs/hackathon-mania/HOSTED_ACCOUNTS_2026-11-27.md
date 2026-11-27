# Hosted account activation checkpoint

Branch: `hackathon-mania`. Previous public application: `85fa789`, revision
`dealpilotai-staging-00021-lir`. This checkpoint begins a limited staging rollout;
it is not a production or sponsor-payment certification.

## Implemented and reviewed

The platform keeps storefront browsing and `/api/csrf` registered when merchant
checkout and affiliate fetching are both disabled. Previously that configuration
removed the CSRF endpoint and made platform templates fail. The regression checks
shop, catalog, account and store browsing, and rejects quote creation with 503.

Shared navigation now groups account/order/merchant tools in a keyboard-accessible
menu. Account and affiliate pages use the same shell. `/integrations` explains
actual route availability and the absence of crypto transfers; it never exposes
secret configuration or equates configuration with verified transactions.
`/privacy` describes the implemented session, public/private content and retained
record behavior without promising unavailable deletion features.

ECC security-review, verification-loop and production-audit guidance applied.
An independent source/browser review validated 20 distinct scoped tests, 12 page
checks and three keyboard-menu checks. Initial missing-route regressions failed
before the repair. A stale affiliate test rejected the word “checkout” in the
new shared footer; it now checks the real invariant: no internal purchase links
or forms on the referral page. Provider content escaping remains checked.

## Genuine managed-database operations

- Cloud SQL on-demand backup `1795799821307` completed successfully before changes.
- Existing source `85fa789` ran `scripts/platform_admin.py migrate` through
  job execution `dealpilot-platform-migrate-7wb4r`, successfully applying the
  additive managed platform schema. No catalog was seeded. One task, no retries.
- The operator supplied an exact public Firebase UID. Read-only Admin verification
  confirmed that UID is enabled and email-verified. Internal owner bootstrap
  execution `dealpilot-owner-bootstrap-qmffk` succeeded with that verified UID;
  no role was inferred by matching email. One task, no retries.
- Jobs used the existing isolated staging database, service account and Secret
  Manager reference. No destructive test fixtures ran against it. Backup restore
  has been tested locally; this hosted backup has not been restored in a drill.

## Deployment and remaining gates

The public revision has not yet changed at this pre-deployment checkpoint.
The candidate will enable the Firebase/platform route family with legacy merchant
password login, merchant checkout, tenant sandbox payments and affiliate fetching
disabled. Public password sign-in, session restoration, logout and owner access
must subsequently be checked through `ifdeal.tech`. Local real sign-in evidence
does not prove those hosted actions. Never use Admin impersonation as that proof.

Amazon Creators credential ID, secret and version remain absent from the local
configuration. No scraper was run and no external listings were represented as
merchant-owned stock. Authentic merchant offerings and approved API access remain
separate data gates. No sponsor settlement, public post or submission occurred.

After account activation, rollback must keep database-backed opaque sessions and
the guest-consumption journal. Do not restore legacy signed-cookie authority or
drop the new account/business tables to roll back the UI.
