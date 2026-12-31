# Scoped production audit

## 16 December 2026 UTC — Terminal 3 review

| Finding | Severity | Remediation and regression evidence | Status |
|---|---|---|---|
| T3-16-01 · stale session review | High | `web/terminal3_review.py` binds displayed terms to the current session. [Second-login test](../../tests/integration/test_terminal3_review_postgres.py) now rejects an old page with 409. | Fixed locally |
| T3-16-02 · authority change after claim | High | `commerce/terminal3_dispatch.py` rechecks before the durable attempted state. [Withdrawal, expiry and crash tests](../../tests/integration/test_terminal3_dispatch_postgres.py) cover the transition. | Fixed locally. Remote enforcement pending |
| T3-16-03 · reservation page availability | Medium | [Optional history lookup](../../web/terminal3_review.py) no longer blocks unrelated reservation recovery during a consent query outage. | Fixed locally |
| T3-16-04 · provider identity and costs | Release blocker | [HTTP 400 and unsuccessful SDK read](evidence/terminal3_public_preflight_2026-12-16.json). Require attested transport, effective permissions and a trustworthy per-request cost and decision lookup. | Blocked |
| T3-16-05 · binary path disclosure | Medium | [Release builder](../../scripts/build_terminal3_component.sh) remaps local paths. Two Cargo homes produced identical bytes. | Fixed in reviewed build |
| T3-16-06 · archive provenance | Medium | [Inspector](../../scripts/terminal3_inspect.mjs) can no longer claim a parent repository's HEAD for an unpacked source archive. The [CLI suite](../../tests/commerce/terminal3_sdk.test.mjs) verifies Git metadata and all seven digests. | Fixed locally |

## 15 December 2026 UTC — Cortensor and Terminal 3

| Finding | Severity | Boundary and evidence | Action and status |
|---|---|---|---|
| CT-15-01 | High for evidence quality | The inference guard previously accepted a reply with a model name different from the requested one. | The [guard](../../scripts/cortensor_model_smoke.py) rejects missing or different names. The parent requires an independently counted response per call and a clean child exit. [Controlled regression](../../tests/security/test_cortensor_smoke_guard.py) passed. A local alias does not authenticate model weights. |
| CT-15-02 | Medium | Native calls can finish without a tool trace. A plausible catalog fallback can mask agent failure. | Require the registered callback, matching SKU, fresh quote and completed SDK status. The CPU profile limits requests, rejects redirects, and stops on interrupted inference. See the [run record](evidence/cortensor_local_2026-12-15.json). |
| T3-15-01 | High | Retrying a protected check after an interrupted request could double-charge an agent. | [Dispatcher](../../commerce/terminal3_dispatch.py) serializes claims and holds unresolved credits. [PostgreSQL tests](../../tests/integration/test_terminal3_dispatch_postgres.py) exercise concurrent calls, withdrawal, mismatched evidence and restart. The provider adapter is still unverified. |
| T3-15-02 | Release blocker | The public TLS attestation preflight [returned HTTP 400](evidence/terminal3_public_preflight_2026-12-15.json). | Keep credential use and protected dispatch disabled. Confirm a supported attested route and verify authority, credit limits and receipt lookup before live operation. |

The changes are local. No hosted migration, payment, private-data transfer, deployment, grant or publication took place. The CLI uses an isolated sample catalog. The release check covers these modules only.

Re-review confirmed both corrections. A missing CPU evidence row now fails package verification. Migration 020 releases only a proven unsent claim. Attempted checks remain held after expiry. The patched [Rust and Node review](submissions/terminal3/LOCAL_ACCEPTANCE.md#build-and-dependency-review-on-15-december) found no remaining known advisories in the audited dependencies. The [SDK warning](submissions/cortensor/BUILDING_BLOCKS_AND_LEARNINGS.md#reproducible-resource-warning-for-sdk-maintainers) remains open.

## Cortensor and Terminal 3 — 13 December 2026 UTC

Cloud Run reports `dealpilotai-staging-00044-ber` serving 100% of traffic. HTTPS health timed out from the verification environment after seven seconds. The two new local code commits have no hosted acceptance. Site consent, the private procurement component and the narrated SDK demonstration do not enable payments. [Cortensor release decision](submissions/cortensor/FINAL_RELEASE_GATE.md) · [Terminal 3 local acceptance](submissions/terminal3/LOCAL_ACCEPTANCE.md)

## Account assistance and remaining-entry audit — 12 December 2026

Scope: buyer-owned account tools, their UI, resource downloads and sponsor-package
verification. This is not an exhaustive security certification of every function.

| Finding ID | Severity | File/function | Evidence / correction | Regression and status |
|---|---|---|---|---|
| ASST-OWN-001 | High boundary | `commerce/order_assistance.py::_owned` | Actor and rail are derived from verified server identity and fixed allowlists; merchant/platform privilege grants no buyer ownership. | Wrong buyer/staff/rail and forged field rejection; fixed locally. |
| ASST-CANCEL-001 | High boundary | `cancel`, existing lifecycle methods | Explicit confirmation/current state/version; canonical locked methods recheck eligibility after a racing wallet authorization. Uncertain/dispatched stock is retained. | Real disposable PostgreSQL race plus unit checks; fixed locally with synthetic wallet evidence. |
| ASST-REQUEST-001 | High boundary | `request_support` | Return/refund is durable merchant correspondence only. Existing uniqueness/conflict rules prevent duplicate messages on same-key retry. | Repeat/conflict/unauthorized checks; independent16-request/8-thread probe yields one conversation/message, unchanged order. No funds executed. |
| ASST-ERROR-001 | Medium | `web/order_assistance.py` | Independent review found unavailable merchant support and ambiguous QDay evidence needed explicit handling. Added safe503 fallback and sanitized409 review response. | Regression tests pass; no upstream diagnostics or false success. |
| ASST-UI-001 | Medium | `static/js/order_assistance.js` | Text-only rendering, same-origin links, explicit actions, stable retry key,15s deadline, abort/epoch guards and restored-page reload. No private browser storage. | Browser injection, keyboard/mobile, timeout and stale-response cases pass locally. |
| VERIFY-CLOCK-001 | Medium test reliability | `tests/commerce/test_firebase_shopper_session.py` | Reordered full run took747s before a claim generated as collection-time now+600; it was correctly accepted as recent. Compute the future claim at case execution. Production age check and denied-cookie assertion are unchanged. |25 related root checks and11 independent fixture checks pass; frozen full regression recorded separately. |
| ASST-RESOURCE-001 | Low | `web/toolkits.py` | Two original MIT worksheets added to exact-hash allowlist; fixed filenames, bounded reads, symlink/corruption rejection preserved. |16 toolkit tests; independent18 toolkit/draft checks, hashes/licenses verified. Commercial drafts remain unpublished. |
| DEP-FILELOCK-001 | High release gate until patched | `requirements.txt`, canonical profile guards | Audit reported30 advisories on4.2.5. Verified official4.3.0 wheel and compatible dependent constraint; upgraded only this pin. Historical profile hashes/counts stay intact with an exact reviewed exception and three negative version cases. | Canonical160-package audit now0 known vulnerabilities; fresh3.13 and3.14 targeted checks pass. Hosted dependency rollout remains unperformed. |
| CT-PACKAGE-001 | Medium | Cortensor current README/setup | Canonical dependency consolidation had invalidated historical install references. Current candidate now has exact setup and a separate manifest; historical real evidence is not rewritten. |96 focused tests;17 current hashes valid; destination/deadline/publication still gated. |
| T3-TRANSPORT-001 | High release gate | Official attested transport | Credential-free official endpoint still returns400 before attestation verification. Installed SDK matches integrity-verified registry artifacts; official SDK notes ALB termination pending passthrough. |51 synthetic SDK tests pass; no supported local bypass/fix established. Protected workflow remains blocked. |
| HOSTED-ACCEPT-001 | High release gate | Target `ifdeal.tech` | Anonymous requests timed out in this environment; Cloud Run control plane reports00044-ber ready. Neither proves the current application workflow. | New local code is not deployed. Approved exact-image rollout, HTTP/session/catalog/AI and operational acceptance remain. |

Independent scoped review found no remaining high/critical issue in the assistant
increment after the two error-handling fixes. Existing payment, hosted restore,
restricted-role, historical credential-revocation and sponsor-runtime gates remain
open. [Verification evidence](evidence/smart_assistance_2026-12-12.json).

## Main-platform integration and duplicate-code audit — 4 December 2026

**Unrestricted production and remaining hackathon releases remain BLOCKED.**
This increment integrates existing PriceGuard history into the main Flask factory,
behind explicit default-off configuration, without starting inference or financial
operations. It also inventories tracked primary Python source and exact duplicate
files/functions; inventory and line coverage do not establish that every feature
has executed live or that every function received individual human review.

| Finding ID | Severity | File/function | Evidence and fix | Status |
|---|---|---|---|---|
| RX-MAIN-001 | Medium | `create_app`, private workspace registration | Previously registered only by the isolated launcher. Add explicit main-app activation, shared session/tenant controls and truthful availability/navigation;13 new RED failures preceded implementation. | Fixed locally; hosted activation unperformed |
| RX-MAIN-002 | High activation risk | `configure_reactive_workspace`, `_database_scope` | Avoid coupling broader merchant writes to the restricted Reactive role. Dedicated direct LOGIN, same explicit host/actual database/schema/server, verified014/016/017, failure cleanup, no credential fallback or repeated replacement. Actual disposable PostgreSQL and non-owner-role rejection checks pass. | Guarded locally; target role/monitoring acceptance required |
| CLEANUP-001 | Low | `web/commerce_routes._get`, `web/views._get` | Identical mapping getter consolidated as a compatibility alias to the view helper; keep dictionary method/key safety and existing callers. | Fixed locally; regression scope retained |
| CLEANUP-002 | Informational | Repeated licenses and Flagsmith screenshots | Exact duplicate licenses belong to separately distributable kits. Identical screenshots belong to a frozen submitted package. | Intentionally retained; not unused runtime files |
| VERIFY-001 | High release gate | Sponsor runtime evidence | Reactive receipts/model loop, QDay settlement, accepted T3 protected invocation/adoption and Algorand event/protocol evidence remain incomplete. Existing CMC API and Cortensor real-model records must not be downgraded to mocks or mistaken for complete entries. | Blocked; see submission dashboard |
| OPERATIONS-001 | High release gate | Hosted catalog and operations | Fresh anonymous HTTPS health/readiness200, catalog0; hosted PriceGuard heading absent. New local source is not the deployed runtime. Authentic offerings, financial acceptance, restricted hosted roles, restore/monitoring and historical revocation remain separate gates. | Blocked/unverified for affected target |
| OP-PROV-001 | Medium | Hosted revision provenance | Read-only Cloud Run query confirms00044-ber and the immutable8bc7314b image, matching the recorded4d943dc build evidence. The service's app-git-sha label still saysc9117cc, so labels alone are not exact-source proof. The hosted artifact predates the local0.4.7 cleaner patch. | Keep target dependency verification/approved rollout open; align labels and actual image/source on the next reviewed release |

Independent review accepted the new registration, role binding, cleanup,
authorization, navigation and compatibility alias without material findings;
22 overlapping non-PG cases passed independently. Root checks include actual
PostgreSQL and browser infrastructure. Source, commands, final regression and
inventory are recorded in the current evidence/ledgers. No provider call, wallet
signature, public deployment, push, payment activation or Flagsmith traffic is
authorized or performed by this code audit.

The [machine-readable inventory](evidence/project_code_inventory_2026-12-04.json)
records175primary Python files,1353function declarations,261classes and122declared
route candidates, with parameter/binding/import and source-span coverage metadata.
There are no parse errors or identical nonempty production Python files.276function
spans are outside configured coverage; these are not automatically untested or dead.
Final full2515pass/5live skips/89.57% lines; prepared Reactive592pass/90.22% selected
lines+branches. [Commands, target observations and recovery](evidence/reactive_platform_integration_2026-12-04.json).

Static incoming-reference analysis cannot identify all CLI/framework/dynamic
consumers. Similar financial journal, receipt, schema-verifier and row-lock helpers
are not safe deletion candidates merely because their AST is alike. No broad
financial/storage refactor or source-file deletion is accepted by this scan.

## RX-SERVICE-001 — 4 December 2026

Medium correctness finding: `advise_callback`, `_operating_authority` and
`_catalog_binding` required physical stock for every offering, excluding available
zero-stock services. RED6fail16pass; GREEN `4a5a6b4` adopts `CatalogProduct.available`
with legacy fixture fallback.79 focused passes at85.98% selected lines+branches;
independent64 cases/scoped acceptance. Closed/inactive services, exhausted goods,
post-model closure, tenant/grant/provider/version, pricing and replay/quota tests
remain enforced. Full actual3.14.9 regression passes2,411 tests/5 live opt-in skips,
89.05% overall lines and94 browser cases; target activation is not accepted.
[Exact commands and limits](evidence/reactive_services_2026-12-04.json).

## Reactive foreground scope — 30 November 2026

Runtime `cf21614` received ECC security/verification guidance and independent
worker/store/wallet review. This is scoped local acceptance, not a certificate
for every repository function or for hosted production. The
[checkpoint](evidence/reactive_foreground_checkpoint_2026-11-30.json) records
overlapping focused tests, incomplete broad runs and external acceptance gates.
Final serial actual 3.14.9 regression passes 2,397 tests /5 live opt-in skips,
89.08% overall lines and 94 browser cases. No current full 3.13 acceptance is claimed.

| Finding ID | Severity | File/function | Evidence | Fix and regression | Status |
|---|---|---|---|---|---|
| RX-FG-01 | High | 016 revocation-pair constraint | SQL NULL allowed half-revoked grants | Additive 017 rejects both inconsistent pairs; actual PostgreSQL migration/rollback cases | Fixed locally |
| RX-FG-02 | High | Foreground authority/fence | Competing or disconnected worker must not publish | Retained epoch plus original backend advisory lock; loss, takeover and billed-claim probes | Fixed locally; hosted role acceptance open |
| RX-FG-03 | Medium | Foreground pending lease | Polling did not renew the 60-second lease every 10 seconds | Renew only owned, unbilled leases; restart/renewal regressions | Fixed locally |
| RX-FG-04 | Medium | Foreground CLI preflight | Invalid model configuration/starting blocks reached account lookup | Validate supported provider/key/format and strict bounded JSON before Firebase; RED-to-GREEN cases | Fixed locally |
| RX-FG-05 | Medium | Sample procurement search | Disclosure prefix became the catalog search term | Exclude anchored SAMPLE disclosure only from term extraction; retain displayed disclosure | Fixed locally |
| RX-FG-06 | Medium | Wallet plan digest | Python key sorting differed from real JavaScript integer-key enumeration | Match actual canonical ordering; independent Node golden vector and compiled-plan import | Fixed locally |
| RX-FG-07 | High | Wallet budget/confirmation | Renewal ignored actual prefix spend; prior surcharge could count twice | Prior actual debit plus remaining maximum and future surcharge; browser checks remaining cap; independent 77-test scope | Fixed locally; real preflight remains open |
| RX-FG-08 | Medium | Workspace pending-state projection | Pending revision masked retained REVIEW warning | Safety observations dominate progress; reproduced RED and independent GREEN PostgreSQL probe | Fixed locally |
| RX-FG-09 | Medium | CI workflow scalar | Unquoted `--only-binary=:all:` made YAML invalid | Folded run scalars; parser/projection regressions | Fixed locally; remote candidate CI pending |

Still blocked: genuine independent preflight and receipt/model execution, funded
wallet and exact approval, fresh operator sign-in, hosted restricted credentials,
backup/restore/monitoring and final submission evidence. Wallet assertions and
synthetic RPC/model tests cannot close those gates. Public payments stay disabled.

## Current scoped audit — 29 November 2026

Deployed source **c9117cc / 00040-geq** fixes account-storage and per-rail readiness;
26 selected tests have 100% line/branch coverage; independent source/release review
has no blocker for unchanged limited staging. Full local 1939/ 5 live skips and all 7
exact-source CI jobs pass. The [remediation matrix](AUDIT_REMEDIATION_2026-11-29.md)
records fixed findings and open legacy CSP, CMC track/transport, merchant-data,
financial-proof and operating gates. [Exact release evidence](evidence/staging_release_2026-11-29.json).
No repository-wide security certificate or financial acceptance is claimed.
Earlier dated audit snapshots below retain their own source/deployment scope.

## Added scoped audit — PostgreSQL escrow54e06f8

Native ECC security/TDD/verification/migration guidance and independent review
applied. Actual isolated PostgreSQL58 focused cases (96.70% selected combined
coverage); independent17 adapter/10 actual PostgreSQL checks. Full candidate
regression passes1,913/5 opt-in skips/38warnings,88.74% lines.
No whole-repository independent certification.

| Finding | Evidence | Correction / limit |
|---|---|---|
| TG-PG-01 high: read context could execute unlocked policy writes | Independent source and no-driver probes | Closed adapter enforces write mode; database read-only transactions; regression passes |
| TG-PG-02 high: restricted-looking SET ROLE session could regain administrator authority | Independent review and privileged-session negative test | Require direct current/session login identity; unsafe role memberships fail closed |
| TG-PG-03 high: NOINHERIT privileged role escalation | Actual restricted-login/MEMBER regression | Check dangerous flags/schema/forbidden DML/immutable columns across reachable role closure each transaction |
| TG-PG-04 hosted persistence acceptance | Local actual snapshot/restore retains unresolved hold/job/payload | Hosted canonical-store/legacy-hold cutover, roles and recovery not performed; no activation |

[Store/migration/trust model](TELEGRAPH_POSTGRES_STORE.md). Immutable marker and
catalog fingerprints detect drift under a trusted DDL owner; they cannot defend
against a hostile database administrator replacing both. Restored snapshots do
not exclude later accepted provider jobs. Official proof/payer binding, useful
paid runtime, authentic offerings and production operating gates remain open.
Earlier audit/test/deployment statements below are historical snapshots.

Runtime work: Telegraph `41b40c9`/`face066`/`690d814`, Reactive `4fa3f11`, offline build
`d43848e`. Reviewed source is local, not deployed. Native ECC2.2.3 installed/cache
verified; native skills are now active in the fresh session and selected guidance
and independent review were applied. Hooks remain untrusted/unexecuted. No claim that every repository file
or function received a new independent audit.

| Finding / scope | Evidence | Remediation and status |
|---|---|---|
| TG-01 high: configured key not bound to grant | Wrong-key synthetic regression | Digest of actual normalized header key checked before state mutation/HTTP; fixed and independently reviewed |
| TG-02 high: aliases could partition held ceiling | Alias/key/legacy/revoked hold cases | Global sum across one canonical ledger; fixed, separate databases remain a deployment limitation |
| TG-03 medium: migration lock lost by executescript | Concurrent legacy upgrade / failed DDL rollback | Individual statements under BEGIN IMMEDIATE; fixed |
| TG-04 medium: ambiguous/unbounded provider input | Duplicate/nonfinite/deep/oversized/stream tests | Strict decoder and bounded closed response; fixed; optional x402 compatibility not exercised |
| TG-08 high: cross-intent grant reuse in proposed shipping extension | Old price grant rejected for shipping; reverse scope and payload tampering tests | Explicit immutable intent scope and durable request binding in690d814; independently reviewed |
| TG-09 medium: shipping place-label URL/separator acceptance | Eight independent-review regression failures | Restricted untrusted place-name subset;161 independent passes, no remaining material scoped finding |
| RX-01 medium: duplicate/nonfinite RPC evidence accepted | Eight failing RED cases, expanded nested/overflow checks | Recursive duplicate and nonfinite/overflow rejection;112 focused pass,91.65% scope coverage, independent35 pass |
| RX-02 build prerequisite: compiled outputs discarded | Existing compilation only embedded in local EVM test | New pinned, deterministic offline artifact CLI;6 actual compiler tests, independent6; template is not deployed runtime |
| Merchant publication / quote ownership | Directory/catalog/reservation/platform/auth source and tests | No material bypass found in this subset.38 existing tests pass after correcting review interpreter;18 additional synthetic HTTP assertions. Not a live Firebase/merchant audit |
| Paid sponsor execution / operations | No independently verified Telegraph purchase or Reactive chain loop | Open release gates; source tests cannot supply genuine transaction, user adoption or operating acceptance |

[Telegraph details](TELEGRAPH_EXECUTION_PLAN_2026-11-29.md) ·
[Reactive build evidence](evidence/reactive_local_build_2026-11-29.json) ·
[Latest gates](PRODUCTION_GATES.md) · [Status](STATUS.md).

Current hosted routes are available with empty catalog. Genuine provider trust,
merchant data, deployment/permissions, refunds/disputes/shipping, negative-outcome
inventory recovery, monitoring/restore and historical secret revocation remain.
Local regression warnings and skipped genuine-provider tests are disclosed, not
suppressed. Flagsmith is operator-confirmed submitted and frozen; no other entry
is declared ready. The dated sections below are preserved historical snapshots.
New shipping source full regression:1,855 passes /5 genuine-provider skips /
38 warnings,88.58% lines;317 focused92.65% selected lines+branches. Restored account
GETs are access evidence only. No useful paid result, accepted receipt, hosted
persistent escrow store or rollback acceptance is supplied by these tests.
[Exact source evidence](evidence/telegraph_shipping_2026-11-29.json).

---

# Current audit scope — 2026-11-27

Limited account staging is deployed at ifdeal.tech on 45d30c7/revision 00033.
Full local 1,168/5 skipped and exact-source four-job CI pass; scoped independent
QDay/UI reviews completed. Catalog remains empty. The QDay protocol/reservation
is locally tested and inactive; no sponsor settlement is claimed. Production and
all submission gates remain open as detailed in [current gates](PRODUCTION_GATES.md),
[release](RELEASE_CANDIDATE.md), [status](STATUS.md) and
[evidence](evidence/qday_dispatch_2026-11-27.json). No fresh numerical production
score is inferred from test coverage. The dated audit below is historical and its
statements about missing SDK/CI/browser/account evidence are superseded above.

---

# Production audit

Date: 2026-11-16. Commit: `cd1e579` on `hackathon-mania`. ECC skills used from a local checkout of `affaan-m/ECC`: `production-audit`, `verification-loop`, and `security-review`. The full Cursor installer was not copied in, because its minimal profile also installs unrelated skills.

## Verdict

Production audit: 46/100, blocked. A later storefront pass fixed defects a shopper can hit. It did not raise the score. PayPal capture is still unconfigured in the offline demo, GitHub Actions has not run this tree, and no sponsor payment was observed. No hackathon submission is ready, and the existing release gates still block live money.

## Hackathon readiness

| Competition | Submission-ready | Why |
|---|---|---|
| Telegraph | No | Unpaid HTTP 402 only. No settled purchase. |
| QDay / Aevum | No | Chain id `0xabe5` confirmed. No tUSD8 transfer. |
| Cortensor | No | OpenMinion 0.1.20 echo turn only. `model_backed` is false. |
| CoinMarketCap | No | No campaign key. Submissions were not open on this date. |
| Terminal 3 | No | No ADK account or real usage. |
| Reactive Omni | No | Not started. |
| AlgoBharat | No | Open regional event not identified. |
| BCH BLAZE | No | Registration closed 13 November 2026. No proof of entry. |
| Anna | No | No published native app or qualified users. |
| Gensyn | No | Excluded. Product does not mine prediction-market evidence. |

## Verification report

```text
Build:     PASS  (python -m compileall)
Types:     NOT RUN  (pyright is not installed; no TypeScript project)
Lint:      PASS  (ruff, changed Python files)
Tests:     PASS  (commerce, security, config, integration; live probes skipped)
Coverage:  73% of integrations plus commerce_routes in the first run.
           A later local run, excluding tests/e2e, covered ai, commerce, paypal_checkout, web, and integrations at 81% (287 passed, 8 skipped).
           The workflow file now includes integrations in the 80% gate. GitHub Actions was not run.
Security:  PASS for committed secrets. Matches were the documented placeholder and test fixtures.
Diff:      39 files in cd1e579
Overall:   NOT READY
Target:    NOT PERFORMED (GitHub push of cd1e579 failed on missing credentials, so CI has not run it)
```

## Blockers

- PayPal buyer capture, signed webhook recovery, and the historical database-credential revocation are still open in `docs/release/RELEASE_GATE_MATRIX.md`.
- Telegraph, Aevum, and Cortensor have no genuine external success that a judge can reproduce.
- `integrations/` is in the workflow coverage selection, and GitHub Actions has not run that change. `integrations/telegraph/signing.py` stays thinly covered because the signer is not exercised without a key.
- `cd1e579` is local only. Remote CI has not run it.

## High-value fixes

- `integrations` is now in the CI coverage selection. GitHub Actions has not confirmed it.
- SQLite connections in the Telegraph receipt store and the Aevum invoice store are closed. Commerce storage also survives a second `create_all` that loses the race.
- Keep the Telegraph route unpaid until a funded testnet purchase is stored.
- Confirm the old database credential was rotated before any production claim.

## Evidence checked

- `docs/release/RELEASE_GATE_MATRIX.md`
- `docs/release/AUDIT.md`
- `integrations/telegraph/`, `integrations/aevum/`, `integrations/cortensor/`
- `web/commerce_routes.py` Telegraph route
- `config.py` (the private key is validated and not written to the configuration log)
- `.github/workflows/ci.yml`
- Local compile, ruff, pytest, and a secret scan

## Evidence missing

- A settled Telegraph receipt.
- An Aevum tUSD8 transaction.
- A tool-capable OpenMinion model run.
- A green GitHub Actions run for `cd1e579` or this uncommitted tree.
- Playwright e2e. The local Chromium binary is not installed, so `tests/e2e` was not part of the 287-pass run.

## Storefront pass, same date

The offline app was started with `python scripts/run_web.py --offline` and clicked through in the browser.

Reproduced and fixed:

- The first concurrent requests both built services. SQLite `create_all` then failed with "table already exists", and the process fell back to in-memory storage. Service setup is now serialized, and an "already exists" error no longer abandons a database that is already there. After the fix, a quote survived a process restart.
- A browser request for a missing order returned raw JSON. It now renders an order page that says no payment was recorded. API clients that do not send `text/html` still receive JSON.
- With PayPal unset, the cart still said the shopper would approve payment on PayPal, and the community-deals lane said checkout happens on Amazon. The cart now says approval is unavailable and offers "Check checkout". That click returned "PayPal sandbox is not configured on this server". No attempt was stored. The affiliate lane and nav stay hidden unless external affiliate links are enabled.
- `checkout failed` no longer includes the exception text.

Browser flow that completed: catalog browse, assistant search for a desk lamp and a whiteboard, deterministic fallback with catalog prices, cart quote, quantity update from 24.99 to 49.98 and a two-item total of 59.97, rejected checkout, and the missing-order page. A 390px viewport did not overflow the shop or cart. Buyer approval on PayPal was not reached, because the sandbox credentials are empty. That is a blocked path, not a completed payment.

```text
compileall: PASS
pyright:    NOT RUN (not installed)
ruff:       PASS
pytest:     287 passed, 8 skipped, coverage 81%, tests/e2e excluded
secret scan: no private-key or AKIA match outside ignored files
```
