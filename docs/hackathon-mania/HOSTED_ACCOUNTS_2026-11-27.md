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

## Historical pre-deployment snapshot and remaining gates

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


## Verified rollout outcome

Source 75b1eb7 was checked without traffic then promoted as 00024-xow. The operator
subsequently completed genuine password sign-in, authenticated session read,
owner/moderation access, reload and logout. Sanitized managed request metadata
corroborates the 200/401 sequence. The agent did not enter a password or use Admin
impersonation. The reported “No reported support messages yet” page was the
owner-only moderation area; managed logs also confirm `/owner` 200. No merchant
approval was performed because no real store application was supplied.

The final legacy-entry repair cb58080 passed independent review and exact-source
CI, was checked without traffic and promoted as 00027-zuq. Its only runtime delta
redirects non-demo legacy public entries to supported pages. Anonymous opaque
session continuity across that rollout passed; real user password login was not
repeated on 00027. All current source/revision/image/rollback values are recorded
in [release candidate](RELEASE_CANDIDATE.md).

Final local checks: 1,075 passed/5 skipped/38 warnings, 294.34 seconds, 86.81% line coverage.
Python 3.14 CI core 1,071 passed/9 skipped and optional SDK 94 passed. Source secret scan,
core/optional lock audits, compilation, Ruff, pipcheck and diff checks pass. Initial
four UI-contract failures were repaired and the affected/full checks rerun. One
manual browser probe used an ambiguous assistant button locator; its corrected
probe uses the unique launcher ID. Review also found a broad text assertion had
matched the loading message prematurely. The final probe awaited the real POST:
HTTP 409, “No verified merchant catalog is published yet.” It confirmed completed
rendering, cleared loading state and no page errors. No model was invoked for an
empty catalog. Both were probe corrections, not product failures.

A real owner-authorized provider configuration read confirmed email/password,
ifdeal.tech authorization and enumeration protection. Password policy had been
unset. A field-masked official API update set 12-character minimum/ENFORCE without
forcing existing passwords to upgrade; readback confirmed it. Desired config is
[auth-policy.json](../../deployment/firebase/auth-policy.json). Do not weaken a
stricter future policy; this file is an operator-reviewed configuration record,
not an automatic Hosting deployment. See the official
[configuration API](https://docs.cloud.google.com/identity-platform/docs/reference/rest/v2/projects/updateConfig).

Runtime health/readiness are 200; the merchant catalog is still empty. Creators
credentials remain absent. No unverified scraper, fictitious inventory, sponsor
settlement, live-money enablement, public post or submission was performed.
Next data path: user applies at `/workspace`, owner approves at `/owner`, merchant
publishes authentic offerings, then the operator selects PRIMARY_STORE_SLUG for
`/shop` if desired. Remaining sponsor and refund/shipping engineering stays visible.

[Sanitized evidence](evidence/hosted_accounts_2026-11-27.json) contains exact limits.
