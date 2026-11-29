# Hosted release and remaining acceptance — 29 November 2026

Source **`c9117cc95a24d58dc66a3fb304e94cb2cf32ac62`**, branch `hackathon-mania`,
is pushed and deployed to **https://ifdeal.tech**. Cloud Run
**`dealpilotai-staging-00040-geq`** serves 100% traffic. Firebase Hosting version
`1e94dd490f52dbbf` succeeded. Rollback remains `dealpilotai-staging-00038-kow`.
The subsequent documentation checkpoint does not change this runtime pin.
[Machine-readable release evidence](evidence/staging_release_2026-11-29.json).

## Implemented and independently reviewed

`web/readiness.py` and `/api/ready` now require existing commerce storage whenever
accounts, platform or checkout are enabled. A database outage returns 503 even
with payments off. QDay-only configuration no longer requires unrelated PayPal
credentials. Every enabled platform rail must be installed; one healthy rail
cannot mask a broken one. The probe constructs no services, runs no migration,
contacts no provider and authorizes no financial operation.

RED commits `e75de62`/`b9d2307` reproduced 26 failures, including actual Flask HTTP
regressions. GREEN `c9117cc`:49 affected tests pass; 26 selected tests have 100%
line/branch coverage; independent 27 tests pass. Counts overlap.

Independent release review checked the 242-file manifest, exact Cloud Run digest,
unchanged dependency locks, browser/HTTP evidence and CI. No blocking finding
remained for **this unchanged limited staging profile**. It is not a whole-repo
security certification or financial acceptance.

## Verification and provenance

- Local Python 3.13.5: **1,939 passed,5 live opt-in skips,45 warnings**,479.25s;
  **88.68% overall line coverage**. Actual disposable PostgreSQL 17.12/UTF8 and
  Chromium; synthetic external identity/model/provider/chain boundaries.
- [Exact-runtime CI](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46289712719):
  **all 7 jobs pass**. Python 3.14:1,799 passed,29 skipped,36 warnings,83.27% lines.
  Separate jobs exercise optional SDKs, local EVM/signatures, WASI, PostgreSQL and
  browser flows. None is represented as sponsor settlement or actual adoption.
- Compilation, whole-project Ruff, pip consistency, locked vulnerability audit
  and diff checks pass. New-source Git scan:0 findings. Image scan:0 source-file
  findings,4 generated-manifest checksum alerts each recomputed and classified;
  no suppression was added.
- Registry digest:
  `sha256:92ee309bc83d0edaa17c20fa928124c1c41a432e3747b876c373c7e61557e6fb`.
  Source manifest SHA256:
  `e6be3c212ea24954c9f409eef997c18cec15fc5d36ab663da78b9912c62bbc03`.
  All 242 actual image source files match that manifest. No commerce.env, private
  files, user note, media, tests or tool configuration entered the build context.

The fresh candidate dependency build failed on a PyPI metadata timeout. The
successful image reuses immutable verified1709 runtime digest
`sha256:7733aacf3cb4b0da04d9583c8bc6dbdca9fcb7d150ea70369e65cab12e4f1076`;
both dependency lock hashes are unchanged. Only readiness source differs in the
runtime context. Exact-source CI independently installs dependencies afresh.
The failed build and initial test-harness failures remain in the release evidence.

## Actual hosted acceptance

Candidate received zero traffic until verification/review passed. After promotion,
HTTPS health/readiness/catalog return 200; readiness includes
`commerce_storage:true`. The catalog is still **empty**. Anonymous session read
returns401; owner/workspace/messenger redirect to sign-in. Two local container
app processes preserve the same database session; the real domain also preserves
one guest cookie and its CSRF token across the old→new revision rollout.

Playwright verifies shop, account and community at 1440px and 390px without
horizontal overflow or uncaught JavaScript errors, both before and after promotion.
The ECC Chrome connector failed because its Chrome executable is missing; its
success is not claimed. Installed Playwright Chromium supplied the actual checks.
Fresh password/email/owner actions were not repeated. Earlier operator-confirmed
real sign-in/session/owner/logout evidence remains historical.

The AI endpoint correctly returns 409 for the empty catalog; it does not call a
model or invent inventory. Checkout remains503. This demonstrates failure handling,
not useful live recommendations, checkout success or new merchant adoption.
The inherited legacy storefront still needs enforced-CSP migration.

Existing service identity, secret references, managed platform schema 9, memory,
CPU, concurrency 4 and max 1 instance are preserved. No optional sponsor migration,
financial flag or role was activated. The temporary review tag was removed.

## Database operations

Existing Cloud SQL PostgreSQL 17 automatic backups and recent successful backup
records were verified. Seven backups are retained. Deletion protection is now
**enabled**, confirmed by a subsequent read. No user data, grants, backup schedule,
new database/service or paid restore instance was created or changed.
Point-in-time recovery remains off. Successful backups are **not** evidence of a
hosted restore drill; that, restricted runtime-role acceptance and monitoring/
incident/customer-support operations remain gates.

## Sponsor and submission status

| Target | Actual evidence / code | Remaining acceptance |
|---|---|---|
| Flagsmith Track01 | Operator-confirmed SUBMITTED; original synthetic exposure/conversion results and media frozen | Exact receipt/submitted revision/video URL unverified; no new experiment traffic |
| Telegraph Apps & Agents | Capped intent-scoped controls and PostgreSQL backend tested; historical restored read-only account access | Useful paid transport/result, official independently verifiable receipt/payer binding, reviewed hosted cutover, concrete spend grant and real paid task |
| Reactive Meets AI | Pinned offline compiler, governed worker, local EVM/PG tests | Authorized deployments, genuine origin→Reactive→callback correlation and triggered real model result |
| CMC AI Agents proposed | Fresh29 Nov HTTP 200 BTC reference validated by current MarketService; second read cached | Current feature is a reference panel, not data→LLM; complete that workflow or choose matching Data/Visualisation track; originality/campaign ruling, demo and approved linked post |
| QDay Invoice Payments | Wallet/quote/consent/unsigned-plan/receipt/stock workflows and funded buyer wallet evidence | Authentic goods/token terms and recipient, reviewed actual router/asset, hosted schema/grants/cutover, buyer-signed transfer and independently verified settlement |
| Cortensor #5 | Real OpenMinion model-backed sample runs and local recording retained; source/package now public | Controlling PR destination/cutoff, participation steps, reviewed public video and actual submission |
| Terminal3 | Actual developer/org/private-agent setup; local SDK and WASI private component | Accepted confidential transport, consent/permissions, bounded protected invocation/recovery, credit scope and genuine adoption |
| AlgoBharat | Reusable planning only; no qualifying participant event established | Named eligible regional event/access and official x402 implementation plus authorized TestNet evidence |
| BCH BLAZE | Source/evidence preserved; build window closed | Organizer extension/valid prior entry required before treating it as active |

[Fresh CMC success and failed attempts](evidence/cmc_reference_2026-11-29.json).
Two requests-based reads reset before HTTP; a bounded application-style urllib
opener succeeded without disabling TLS, forwarding credentials or retrying
payments. This is API evidence, not campaign eligibility or an executable rate.

## Activation and next executable work

The latest operator request authorizes source push and existing staging deployment.
**Public payment activation was requested but its technical gates do not pass.**
No payment flag was forced on, no wallet was signed and no Telegraph charge ran.

1. Supply one genuine authorized offering with SKU, scope, price/currency, stock
   if goods and delivery terms using [merchant onboarding](../pilot/ONBOARDING.md).
   Approve/publish it through `/workspace`→`/owner`; select the primary storefront.
   Affiliate offers cannot become merchant-owned inventory.
2. For QDay, separately agree the tUSD8 amount and merchant recipient; the funded
   buyer wallet must not be silently reused as the merchant. Review/pin the actual
   token/router, frozen-writer cutover and required schema/grants/recovery before
   enabling wallet checkout. Present exact calldata for the buyer's own approval.
3. For Telegraph, obtain official receipt/payer binding material and finish bounded
   supported result capture/shared-store integration before one specifically
   authorized capped purchase. A job ID or balance is not independent settlement.
4. Complete the scoped sponsor work above and [open audit items](AUDIT_REMEDIATION_2026-11-29.md).
   Hosted restore/restricted roles/alerts/incident procedures, historical secret
   revocation and fulfillment/refund/dispute operations remain financial-release
   prerequisites. Do not mistake deployed source for completed sponsor runtime.

Local development and limited hosted staging are verified in this scope.
Merchant-pilot, remaining hackathon submission and live-money production
acceptance remain **blocked/incomplete**. No readiness percentage is invented.
