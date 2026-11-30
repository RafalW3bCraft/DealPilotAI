# Scoped remediation audit — 29 November 2026

This is a source- and runtime-linked checkpoint, not a claim that every function
received independent review. [Exact release evidence](evidence/staging_release_2026-11-29.json)
pins deployed source c9117cc, image, tests and actual observations. Native ECC TDD,
security and deployment guidance plus independent source/release reviews applied.

## 30 November Reactive local follow-up

These fixes are local source `36fdfe6`, separate from hosted acceptance. New
independent review remains pending because delegated reviewers reported a
workspace credit error. [Evidence and exact scope](evidence/reactive_operating_checkpoint_2026-11-30.json).

| Finding | Severity | File / function | Reproduced evidence | Fix / regression | Status |
|---|---|---|---|---|---|
| REACTIVE-DB-001 | High | `ReactiveOperations._restricted` | A role with UPDATE on merchant membership was accepted; failing PostgreSQL regression | Inert row-lock columns; every transaction rejects effective role, approval and catalog writes; direct minimal LOGIN can lock but cannot mutate authority | FIXED locally; independent release review pending |
| REACTIVE-PUB-001 | High | `ReactiveAdvice.run` publication | Catalog changed during post-model verification, yet stale recommendation was COMPLETED | Transactional mapped-product recheck; REVIEW retains claim and quota | FIXED locally; regression passes |
| REACTIVE-CUTOVER-001 | High | `ReactiveAdvice._authority` | Legacy worker dispatched after operating grants existed | Organization cutover fence serialized with grant issuance; neither revocation nor expiry reopens legacy dispatch | FIXED locally; regression passes |
| REACTIVE-OPS-001 | Release gate | Foreground orchestration, wallet setup, result views | Components and local synthetic pipeline exist; complete foreground service and interface absent | Follow approved execution plan, durable search progress and unknown-send recovery | OPEN engineering |
| REACTIVE-LIVE-001 | Submission gate | Deployed full loop and actual AI | No genuine correlated transactions or observed model output for this workflow | Concrete preflight/approval, signed transactions, independent verification and truthful recording | BLOCKED on engineering and explicit execution approval |

## Historical hosted audit

| Finding | Severity / scope | File or boundary / evidence | Fix and verification | Status |
|---|---|---|---|---|
| READY-001 | High availability/control | `web_dashboard_clean.py:api_ready` ignored commerce storage when accounts were on and payments off | `web/readiness.py` checks existing storage for either account type, platform or checkout; false/exception/missing and outage→recovery unit and HTTP regressions | FIXED;26 selected passes100% lines/branches;49 affected;independent 27;hosted commerce_storage true |
| READY-002 | Medium configuration | Same route unconditionally required PayPal for a QDay-only platform | Installed rails checked independently; every enabled rail must pass and missing/all-disabled rail fails; no gateway calls | FIXED and reviewed;actual HTTP regression passes |
| OPS-001 | Medium operational protection | Existing Cloud SQL deletion protection false in read-only baseline | Enabled only deletion protection; subsequent actual metadata true; existing backups enabled and recent successful records | FIXED configuration;not restore acceptance |
| OPS-002 | High financial-release gate | Hosted backup success does not prove restore/RPO, restricted runtime roles, alerts or incident recovery | Local actual PG restore tests exist; hosted isolated target/restore plan, restricted-role checks and operating acceptance still required | OPEN operating acceptance;no production certificate |
| CMC-001 | Functional track gap | `web/market_references.py` renders a reference panel; no CMC data enters `ai/` shopping runtime | Add useful grounded live-data-to-model workflow after eligibility/data scope, or explicitly choose the matching data track | OPEN;AI Agents qualification not claimed |
| CMC-002 | Medium before activation | `integrations/coinmarketcap/client.py:UrllibTransport.send` reads provider bodies without a size bound | Production transport now enforces64KiB and bounded decimal/status output;90 scoped checks, cross-version explicit depth32 and independent review pass on30Nov | FIXED/HOSTED VERIFIED4d943dc/00044;CMC remains off |
| WEB-001 | Medium security debt | Actual `/shop` has no enforced CSP; platform/account/community routes do. `web/security_headers.py` explicitly leaves legacy migration open | Migrate legacy inline resources safely, then enforce a tested policy without breaking assistant/cart | OPEN;no new regression introduced by readiness release |
| CATALOG-001 | High business/activation gate | Hosted `/api/catalog` returns empty list; AI correctly409/no model | Authorized merchant application→owner approval→real publication;then choose primary storefront. Do not seed fake stock | BLOCKED on authentic rights,offering data and terms |
| TG-TRUST-001 | High financial gate | No independent official paid receipt/payer binding or useful paid response;backend tests alone insufficient | Obtain authoritative proof format,review bounded live transport/store cutover and present concrete capped spend | BLOCKED proof/data/scope;no paid state fabricated |
| QDAY-LIVE-001 | High financial gate | Source protects quotes,wallet consent,calldata and settlement;funded buyer wallet is not an invoice payment | Actual authorized goods/token terms/merchant recipient,reviewed deployed router/asset,hosted cutover/grants and signed verified settlement | BLOCKED;public payments remain off |

Regression and provider doubles are not live settlement. Current CMC API success
is genuine read-only evidence; its earlier connection resets are also retained.
No new financial transaction, public post or hackathon submission is inferred.
