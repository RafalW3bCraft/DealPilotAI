# Test evidence

## 16 December 2026 UTC — Public media

[Anonymous playback evidence](evidence/terminal3_public_release_2026-12-16.json) includes the verified source objects, video byte comparison and signed-out seek. The new SDK activity reader uses controlled records. [Verification scope](submissions/terminal3/TEST_REPORT.md).

## 16 December 2026 UTC — Terminal 3 compiled comparison and narrated film

The [focused suite](submissions/terminal3/TEST_REPORT.md) at `8491b18` passed 123 tests with zero skips and 98.70% combined coverage over five modules. All 79 Node tests passed again and a clean export reproduced the same binary. The [record](evidence/terminal3_local_workflow_2026-12-16.json) includes two compiled local decisions, the failed 06:57 UTC SDK check and the verified film, captions and narration. The earlier 87 tests overlap this run.

## 16 December 2026 UTC — Terminal 3 review

[Source verification](evidence/terminal3_candidate_2026-12-16.json) at `000b3b9d349de5e0b94b39006aa4c9289e8852a1` passed 87 Python cases, 79 Node cases in each of two environments and 16 native Rust cases in distinct suites. Combined line and branch coverage was 98.81% in the four selected Python modules. Two remapped builds were identical. A separate PostgreSQL 17 restore drill preserved all checked data. [Exact reproduction and preview](submissions/terminal3/TEST_REPORT.md). The [SDK preflight](evidence/terminal3_public_preflight_2026-12-16.json) failed before protected execution.

The repository-wide run during development finished with 2,700 passed, 5 skipped, 44 warnings in 1107.36s (0:18:27). That run began before the final login-binding correction. Use the separate 87-case verification for the corrected source. The full run measured only the four named coverage modules.

Cortensor package verification matched all 66 local hashes including the private original. Anonymous verification matched all 65 public artifacts at `1e3124e`. [Public comparison](evidence/cortensor_public_access_2026-12-16.json) includes the separate GitHub participation observations. The public fork and star lists did not show the entrant and both follow checks returned 404. Registration and other participants remain unverified.

## 15 December 2026 UTC — Cortensor and Terminal 3

| Check | Observed result |
|---|---|
| Repository regression, CPython 3.14.9 | `PYTHON_DOTENV_DISABLED=1 python -m pytest -q` with JUnit output, separate disposable PostgreSQL 17 databases, pinned Reactive library and Node configured. Exit 0. **2,673 passed, 5 skipped, 12 warnings** in 1,424.79 seconds, including 105 browser cases. The run began at `d66b4df` before final fixes. Its result is for that collection, not exact-candidate CI. |
| Skips | Opt-in Aevum, BCH, Cortensor echo, Reactive and Telegraph checks. The isolated echo subsequently passed in the focused suite. No transaction, provider eligibility or deployment follows from these tests. |
| Final Cortensor checks | [Reproduction command](submissions/cortensor/FINAL_RELEASE_GATE.md#reproduce-the-technical-verification) exited 0 on Python 3.14.9 with 199 passed, six warnings and 89.97% combined coverage of the advisor and tools. The clean ZIP from `a9555a2` passed 199 on Python 3.13.5 in 30.89 seconds. The first draft had omitted a smoke-test fixture dependency. The final ZIP contains it and passed Gitleaks, 115 local link checks and 65 artifact checks. The private original brings the maintainer check to 66. |
| Actual local inference | [Two independent CLI processes](evidence/cortensor_local_2026-12-15.json) at `0576ef0` shared a loopback CPU model server. OpenMinion 0.1.22 issued three requests per successful run, executed the catalog tool and selected TEST-LAMP. Both exited 0 with an application-calculated $12.50 quote. A separate, earlier failed attempt reached the length limit with no lookup. No paid requests in this verification. |
| Terminal 3, final source | [PostgreSQL command](submissions/terminal3/LOCAL_ACCEPTANCE.md#reproduce-the-local-consent-checks) exited 0 on `6fd1dfd` with 52 passed in 32.15 seconds and 98.10% combined coverage. Isolated dump and restore preserved all compared rows. The adapter used controlled responses. |
| Component and SDK | [Commands](TERMINAL3_PROTECTED_PROCUREMENT.md#build-and-reproduce-locally) exited 0. Node 22.23.5 passed 54 tests, Rust 1.91.1 passed 16 native tests, formatting, Clippy, locked release build, wasm-tools 1.240.0 validation and decoded capability checks. [Patched lock and rebuild](evidence/terminal3_candidate_2026-12-15.json) · [Real HTTP 400 preflight](evidence/terminal3_public_preflight_2026-12-15.json). |
| Consistency and advisories | `python -m pip check` passed on both interpreter profiles. `python -m pip_audit --strict --no-deps --disable-pip -r requirements.txt` found zero known vulnerabilities across 160 pins. `npm audit --prefix integrations/terminal3 --audit-level=low` reported zero. Cargo Audit 0.23.0 first flagged three serde_json advisories and three yanked serde dependencies. Locked updates and a repeat against the same database cleared all six findings. |

The final compile, Ruff and whitespace checks passed. A strict Gitleaks directory scan of the 54 touched files exited 1 on seven pre-existing matches in this historical ledger. Comparison against `142cc42` found no new matches. The standalone judge archive scan exited 0.

Independent review caught an unchecked model alias, a missing required manifest entry and an unattempted check that could have held credits indefinitely. Regression tests cover all three and the final review accepted the corrections. The SDK SQLite cleanup warning has a [minimal reproduction](submissions/cortensor/BUILDING_BLOCKS_AND_LEARNINGS.md#reproducible-resource-warning-for-sdk-maintainers). No hosted privileges, published links or submissions were created.

## Cortensor and Terminal 3 — 13 December 2026 UTC

Python 3.13.5 (fresh projected dependency installation) and Python 3.14.9 each passed 161 selected Cortensor/AI tests. The cases include loopback SDK contracts and a real local echo runtime. The real-provider evidence remains dated 27 November. Full MP4 audio/video decode and Chromium playback/seek passed. [Evidence](evidence/cortensor_release_2026-12-13.json)

Terminal 3 passed 43 selected Python tests (two procurement modules at 100% combined coverage), 54 controlled Node tests and 16 native Rust tests. The locked WASI release artifact passed decoded capability checks. Ruff, compilation, pip check and CI YAML parsing passed. [Terminal 3 local acceptance](submissions/terminal3/LOCAL_ACCEPTANCE.md)

## Final local verification — 12 December 2026 UTC

Verified runtime source `79db183051d9e2c57423d97e44b29a4dce1e207c` on `hackathon-mania`. Full Python3.14.9
regression: **2,585 passed /7 skipped /0 failed /12 warnings in764.77s**, including
105 browser cases. The two offline-compiler skips subsequently **pass separately
in7.32s** with actual pinned Reactive library3ade0dcf and Node22.23.5. Five live
opt-in cases remain unexecuted; these results do not establish real chain payments.

Focused account:44passed/94.59% combined line+branch coverage; fresh3.13.5
feature/resource/profile/browser scope83passed; Cortensor/profile post-upgrade
121passed. Counts overlap. Whole configured Ruff, compileall, JS syntax, pipcheck
and diffcheck pass. All160 canonical installed pins match; dependency audit reports
0known vulnerabilities after the reviewed filelock4.3.0 fix. A strict full-file
secret scan found seven empty API environment-assignment identifier false positives
in historical examples, not credentials; raw scanner exit1 is retained, with no
suppression added. This does not close historical credential-revocation gates.

[Exact commands, hashes, scopes and recovery](evidence/smart_assistance_2026-12-12.json).
No new remote CI, deployment, account provisioning, inference, financial activation
or sponsor submission occurred. Public payment configuration is unchanged.

## Smart account assistance verification — 12 December 2026 UTC

Starting source `fcb09dd` on `hackathon-mania`; current runtime/test fingerprints
are in [the evidence record](evidence/smart_assistance_2026-12-12.json). User work,
QDay's separate branch and Flagsmith's frozen submission are preserved.

| Check | Observed result and scope |
|---|---|
| Account help RED | Missing `commerce.order_assistance` import failed before implementation. |
| Toolkit RED/GREEN | New-title/download assertion failed before two allowlist entries;16 toolkit cases pass after implementation. |
| Focused account run, Python3.14.9 |44 passed in67.70s; actual local PostgreSQL and Chromium, synthetic identities/provider/wallet boundaries. Combined line/branch coverage94.59% (164/170 lines,46/52 branches). Threshold85 unchanged. |
| Independent account review |31 overlapping checks; ownership, rail separation, explicit cancellation, retries, error redaction and UI lifecycle reviewed.16 concurrent requests/8threads create one conversation/message, unchanged order. No remaining high/critical finding in this increment's reviewed scope. |
| Resource/draft review |18 overlapping cases; exact ZIP/source/MIT match, fixed hashes, no commercial publication or real accounts. |
| Fresh Python3.13.5 environment | Canonical dev projection installed in a new isolated venv; upgraded reviewed wheel. Final changed-scope83 cases pass in73.29s. User's original venv is unchanged; its initial missing Firebase Admin setup errors were environmental. |
| Cortensor + profile security, post-upgrade3.14.9 |121 passed in45.69s, including96 Cortensor cases. Controlled HTTP/model doubles, not new paid inference. |
| Dependency audit | Initial canonical audit:30 advisories in filelock4.2.5. Verified minimal common patched4.3.0 wheel; canonical160-package rescan reports0known vulnerabilities. All160 installed pins match under PEP440; pipcheck passes. |
| Dependency guard RED/GREEN | Nine original profile-golden checks rejected the intentional pin change. Original seven count/hash goldens remain intact; only exact reviewed security pins normalize for comparison. Three negative cases reject older/intermediate/unreviewed filelock versions. |
| Compilation / lint / JS | compileall of application/tests/integrations, whole configured Ruff, JS syntax and CI YAML parsing pass; no separate type checker is configured. |
| Secret scan | Initial thin-scope scan exit0. Final strict complete-file scan reports7 reviewed empty-assignment identifier false positives in historical command examples; no credential values or suppression. Private configuration/workspaces were not copied or printed. |
| Broad-run recovery | Initial output-pipe interruption was not a test pass. The subsequent run reported2571pass/10fail/7skip: nine stale loaded dependency guards during the pin update, plus a browser predicate rejected by CSP. Changed the test to a function predicate; application CSP remains strict. Fresh focused tests pass. Reordered full run then exposed a collection-time future-claim fixture after747s; deferred its construction to execution, preserving the production policy and no-cookie assertion.25 related checks plus11 independent checks pass. Frozen-source final regression is recorded separately. |

Exact local-safe selectors:

```sh
PYTHON_DOTENV_DISABLED=1 python -m compileall -q ai commerce paypal_checkout web core scripts tests integrations
python -m ruff check .
python -m pip check
node --check static/js/order_assistance.js
PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/commerce/test_order_assistance.py tests/commerce/test_order_assistance_routes.py tests/integration/test_order_assistance_postgres.py tests/e2e/test_order_assistance.py tests/commerce/test_pilot_draft_assets.py --cov=commerce.order_assistance --cov=web.order_assistance --cov-branch --cov-fail-under=85
python -m pip_audit -r requirements.txt --progress-spinner off
git diff --check
```

PostgreSQL selectors require explicitly configured disposable loopback test URLs,
not production. The task runner removes provider credentials and prevents commerce
`.env` loading. The full suite uses its separate Flagsmith test database and unique
evidence schemas. Native/SDK/provider opt-in skips are recorded, never counted as
genuine sponsor or payment success. No current remote CI or hosted rollout is claimed.

Anonymous `ifdeal.tech` checks timed out from this environment; read-only Cloud Run
configuration still reports00044-ber ready/100%traffic. Cloud SQL metadata confirms
automated backups, seven retained and deletion protection; three latest backup jobs
report SUCCESSFUL. PITR remains false. No hosted restore, data/schema/grant change,
model inference, user provisioning, payment, push, deployment or submission occurred.

QDay is operator-confirmed submitted; operator requested no further receipt checks.
Cortensor's original official GitBook now confirms18December2026 Pacific; exact
cutoff and dedicated PR repository remain unverified. The Chromium DoraHacks check
stopped at HTTP405 human verification; the older v2 timeline is still TBD.

## QDay documentation/media checkpoint — 10 December 2026 UTC

Invoice Payments package now includes judge overview, official-rules mapping,
architecture, implementation/new-work disclosure, scoped security notes,
paste-ready current-candidate form copy, judge reproduction steps and a2–4minute
recording script. Eight actual visual captures (five labeled local app pages and
three authored cards/diagram renders), SVG,385word narration and estimated subtitles
are prepared. No audio file is claimed: ElevenLabs connection/scopes are confirmed
but speech-generation tools are absent despite reattachment. Operator requests
plugin-only generation; no API fallback or generation charge occurred.

Fresh Python3.14.9 focused checks: **463passed,0failed,0skipped,2warnings in333.56s**,
including21browser cases, real disposable PostgreSQL and cryptographic signatures.
Wallet/RPC/identity boundaries remain synthetic. Local EDR contract/ABI/replay
checks, unsigned planner, compilation, configured Ruff and pipcheck pass.
Gitleaks flags two occurrences of one reviewed public token-runtime SHA256, no
unresolved credential; no suppression added. Diffcheck passes after whitespace fix.
A capture-helper profile leak was corrected without changing application assertions.

Four fresh read-only RPC calls confirm chain44005, tUSD8 code1496bytes/6decimals
and the recorded runtime digest. They do not prove a deployment or invoice payment.
Sample plant stock100and generated merchant UUID remain simulated/unmapped; no
commercial goods or delivery claim is made. Actual fixture screenshots use SKU-1 /
2tUSD8with a fixed2023clock, not the prepared plant/1tUSD8invoice.

**Package preparation is improved; the entry is not SUBMISSION READY.** Operator
form access is reported, not submitted. Deployment/runtime verification, candidate
organization/policy/operations and activation approval, genuine wallet settlement/
recovery, audio/final video, approved public artifacts and form confirmation remain.
Public checkout is not changed. No source push, hosted change, chain write, test-token
spend, real model inference or unrelated submission modification occurred.
[Package](submissions/qday/README.md) · [exact evidence](evidence/qday_submission_packaging_2026-12-10.json).

## QDay offering terms draft — 10 December 2026

Physical demo SKU `DP-PLANT-008` + 1 tUSD8 terms wired into
`docs/hackathon-mania/submissions/qday/`. Merchant recipient set to
`0xacA92E438df0B2401fF60dA7E4337B687a2435DA` (≠ buyer). Router placeholder remains;
draft still rejected by `read_checkout_manifest` until router is filled.
Focused draft tests: `tests/commerce/test_qday_offering_terms_draft.py`.
No deploy, payment or public checkout. See OFFERING_TERMS.md / METAMASK_DEPLOY.md.

## QDay Aevum preparation — 10 December 2026

Branch `hackathon-mania` at `35b0d3f` (docs checkpoint); no commit/push for this
prep. Official deadline still **11 December 2026, 08:00 UTC**.

Read-only RPC (`https://rpc-test.qday.info`): chain `0xabe5`/44005, block
5339950, buyer `0x8C885F09623149d94771F79a9bc3E316a8b5889C` holds **1 tQDAY** and
**5 tUSD8**, token decimals 6 / code present, gas 1 gwei, nonce 0.
Live tUSD8 runtime SHA256 `631d41fff4e5478a8f19ecdbbb60bd8bf3ed344ba21c85a1f1ee539cfcb8b3b8`.

Unsigned planner `node scripts/plan_qday_deploy.cjs`:
runtime SHA256 `d3bcfebeeb9925c263cb4b24da742513113bc0caa10e3cfe84c92599a5efa864`
(matches historical local pin), estimated create gas 635737, recommended limit
762884, bounded fee ≈ **0.00076288 tQDAY** at 1 gwei. `--broadcast` refused.

Focused acceptance: **17 passed**
(`tests/commerce/test_qday_deployment_plan.py`,
`tests/commerce/test_qday_offering_gates.py`). Combined with invoice protocol +
checkout config: **103 passed**. Local EVM
`npm --prefix integrations/aevum test` passed with
`public_deployment=false`. `.venv` Ruff clean on new Python; compileall ok.
No genuine payment, hosted activation or submission.
[Exact evidence](evidence/qday_aevum_prep_2026-12-10.json).

## Main-platform increment9fcea60 — 4 December 2026

Canonical Python3.14.9, actual expendable PostgreSQL17.12, pinned Node22/Omni and
Chromium. Full **2515passed,5live opt-in skips,41warnings in600.28s;89.57% overall
line coverage**, including94 E2E cases. Prepared Reactive **592passed in214.27s;
90.22% selected lines+branches**, threshold85. Scopes overlap. Root focus84passes
uses actual role/schema/browser infrastructure; independent22passes/no material
findings cover activation/navigation without rerunning PostgreSQL. Compile377
tracked Python files, configured Ruff, pipcheck, staged code Gitleaks and diffcheck
pass. No project-wide type checker is configured.

Native pinned Node22 checks also pass: Reactive local EVM authorization/callback
checks,6compiler and16deployment tests; QDay local EVM ABI/receipt/replay atomicity;
Terminal3 SDK/transport51tests at97.24% selected JS lines. Provider keys were
stripped and no installation or external chain/provider operation occurred.

Initial full run:1690pass/3skips/1setup error in297.83s. A test-wrapper URL string
replacement mutated the test username. No application/test assertion was weakened.
Structured database selection passed2focused cases, followed by the complete
successful rerun. Trace-exposed task-only loopback credentials were revoked and
private failure logs/XML redacted; no hosted/operator credential changed.

The inventory covers175primary Python modules/1353functions/261classes/122route
candidates.133modules have configured line-coverage data;276function spans fall
outside it. These are measurement limits, not proof of unused code or exhaustive
functional correctness. Duplicate candidates retain domain context; only one
identical mapping getter was safely consolidated. Actual local navigation at320
and1280px has no overflow/page errors. No private sign-in was attempted by root.

Fresh read-only hosted health/readiness200,catalog0; Cloud Run00044-ber image matches
the historical4d943dc artifact and has a stale source label. New code was not
deployed. Native balances remain0 on all3Reactive chains; no real model call,
transaction, public posting or Flagsmith experiment traffic. [Commands, hashes,
recovery and proof boundaries](evidence/reactive_platform_integration_2026-12-04.json).

## Final activation-preparation verification — 4 December 2026

Runtime01845af; fresh canonical Python3.14.9, PostgreSQL17.12 on task-owned
loopback databases, pinned Node22/Omni, real Chromium:

- Full: **2,491passed,5live opt-in skips,44warnings in668.67s;89.54% overall lines**,
  including94 E2E cases. All3 explicit disposable database fixtures configured.
- Prepared Reactive: **568passed in216.57s;90.20% selected lines+branches**, threshold85;
  includes8 browser cases. Counts overlap the full suite; local prepared CI only.
- Independent scoped reviews:40 plan/UI,24 security-patch and30 pricing cases,
  with zero remaining material findings; counts overlap, no whole-platform certificate.
- Dependency RED10fail/14pass includes a harmless real browser exploit control;
  GREEN24pass. Fresh160 installed pins match exactly, pipcheck clean. Fresh
  pip-audit reports0known vulnerabilities across159 audited dependencies.
- Configured Ruff/changed-file compilation/diffcheck pass; Gitleaks8.30.1 scans
  eight local commits/134110bytes,0leaks. No project-wide type check is configured.
- Actual local profile health/readiness, mobile/desktop rendering, owner UID lookup
  and separate backup/restore pass. Operator reports the dashboard loads and
  authentication is true; no private cookie inspection is claimed.

Tests use synthetic chain/model/wallet/identity data except explicitly identified
local infrastructure, Firebase lookup and39 actual read-only public RPC observations.
Five opt-ins remain unrun, not sponsor success. Live observation is BLOCKED by gas0
on3chains. No real transaction/model execution, hosted acceptance, remote CI,
push/deployment or submitted Flagsmith traffic. [Exact commands, hashes, RED/debug
history and scope](evidence/reactive_activation_preparation_2026-12-04.json).

## 4 December 2026 — operator preparation97422f2

Actual Python3.14.9, Node22.23.5, pinned Omni3ade0dcf, task-owned PostgreSQL17.12:

- Focused profiles/offline planner: **63 passed in8.53s,92.44% selected line+branch
  coverage**, threshold85. Real disposable schemas; injected Firebase identity.
- Prepared Reactive CI command: **521 passed in206.10s,89.86% selected line+branch
  coverage**, threshold85; eight browser cases. This is local, not remote CI.
- Final historical-manifest pin/CI YAML follow-up:41passed in1.14s (overlapping).
- Node build/deployment:22passed in5.209s; compiler and isolated local EVM only.
- Contract authorization/deduplication:pass with documented NODE_PATH. Initial
  direct invocation failed MODULE_NOT_FOUND solc because that path was omitted.
- Configured repository Ruff, changed-file compilation, pipcheck and diffcheck pass.

No full-codebase rerun on this source; prior2,411-pass report remains specific to
4a5a6b4. No live model/transaction evidence or new independent review follows from
these checks. Root diff/security review completed; independent agent credit failure
is retained as a review gate. No full new Gitleaks/type-check claim.
[Commands, hashes, scope and failures](evidence/reactive_operator_preparation_2026-12-04.json).

## Reactive operating checkpoint — 30 November 2026

## 4 December 2026 — service availability regression

RED `93fd62e`:6failed16passed in10.03s. GREEN `4a5a6b4`:79passed in71.65s,
85.98% selected line/branch coverage. Independent advisor/service/existing PG suite:
64passed in38.30s; scopes overlap and must not be added. Actual PostgreSQL17.12
uses only fresh task-owned loopback test schemas; all chain/model data are synthetic.
CI YAML regression1pass, changed-module compilation/Ruff/pipcheck pass. Dedicated
Gitleaks is unavailable, not claimed. Final full actual3.14.9 regression passes
**2,411 tests /5 live opt-in skips /43 warnings in1,059.29s**,
**89.05% overall lines**, including **94 browser cases**.
No hosted change, provider call, funds/signature, deployment or submission occurred.
[Exact evidence](evidence/reactive_services_2026-12-04.json).

## 30 November 2026 — Reactive foreground acceptance checkpoint

Runtime `cf21614`. Prepared Reactive CI command under actual Python 3.14.9:
**474 passed in 228.33s; 89.74% selected line/branch coverage**, before the final
UI safety-precedence correction. Final workspace/PostgreSQL/Chromium scope:
**25 passed in 39.33s**. Wallet/journal/routes/RPC/injected-browser scope:
**83 passed in 33.27s; 89.41% selected line/branch coverage**. Independent worker
scope: 30 passes plus four adversarial probes; store scope: 75 passes; independent
final wallet scope: 77 passes plus the reproduced-and-fixed UI safety probe.
These scopes overlap; do not add their counts.

Compilation, Ruff, both pinned-environment dependency checks, staged Gitleaks and
local contract/build/deployment tests pass; npm audit reports no vulnerabilities.
The two broad parallel attempts were interrupted: Python 3.13 had 1,464 passes;
Python 3.14 had 1,468 passes and four browser timeouts. Neither is a completed
full regression. Severe memory pressure and tool-runtime replacement were
observed; no tests were removed or timeouts increased. A single-process 3.14
rerun passes **2,397 tests /5 live opt-in skips /43 warnings in 596.22s**,
**89.08% overall line coverage**, including **94 Chromium cases**. This resolves
the 3.14 browser failures without application/test changes or increased timeouts.
Current full 3.13 acceptance is not claimed. Five provider opt-ins remain separate
from local verification.

Actual local HTTP health/readiness/catalog/login responses pass, including three
sample disclosures and protected-page redirect. Actual Firebase identity lookup
passes; no operator browser sign-in, wallet approval, funds or model execution is
claimed. [Commands, diagnostics and limitations](evidence/reactive_foreground_checkpoint_2026-11-30.json).

Source `36fdfe6` on `hackathon-mania`; local only. Canonical Python dependencies
now contain 160 unchanged pins. Fresh actual Python 3.13.5 and 3.14.9 installations
pass dependency consistency and 224 SDK/projection contracts each. Runtime images
still project the original 114 core pins (131 with QDay). Projection contracts 22
pass at 97.22% selected line/branch coverage; known-vulnerability audit is clear.

Implemented immutable operating deployments, expiring/revocable grant epochs,
atomic discovery cursors and leases, append-only observations/reconciliation, and
claim/queue/quota binding. Fixed runtime role/catalog write privileges, stale
catalog publication after post-model checks, and legacy-worker cutover bypass.
The operating schema is additive 016; 014 is unchanged. Actual disposable PG 17
backup/restore and direct restricted LOGIN tests pass. Final affected integration
scope: 15 passes; discovery: 28 passes at 87.69% selected line/branch coverage.
[Commands, earlier failures, hashes and limits](evidence/reactive_operating_checkpoint_2026-11-30.json).

Discovery uses bounded fixed endpoint/contract/topic filters and a shared 500-read,
15-minute soft budget. These are components, not a completed foreground watcher.
Scheduling/search progress, private wallet setup and result UI, isolated sample
profile, L2 surcharge preflight and genuine authorized execution remain engineering
and external gates. New independent review is pending: delegated reviewers returned
a workspace credit error. Native ECC skills work; standalone Codex CLI and the
Chrome MCP executable remain unavailable. Playwright is the installed browser QA path.

Final full local regressions pass on both actual Python versions: 2,151 passed,
8 skipped and 44 warnings each; line coverage 89.07% (3.13) / 88.99% (3.14).
Each includes 86 browser cases. Three skipped database cases subsequently pass
separately on both interpreters; five live opt-in checks remain unrun.
[Final verification](evidence/reactive_candidate_verification_2026-11-30.json).
An earlier superseded full run was interrupted and is not counted as passed. No new source push, deployment, funding, wallet signature,
external model call, sponsor transaction or Flagsmith experiment traffic occurred.
Hosted 4d943dc/00044 remains unchanged; public payments remain disabled.

## 30 November — explicit cross-version CMC depth bound

## Reactive-first execution — 30 November 2026

Approved [execution plan](REACTIVE_EXECUTION_PLAN_2026-11-30.md) now takes priority.
REDc9ed702 established missingpublisher/dependency/store behavior. Originpublisher
and60-secondtimestampcooldown now pass localEVM and independent review; existing
callbackauth/dedup preserved. Independent genuinecompiler tests6pass.
[Exact source/results/limits](evidence/reactive_publisher_2026-11-30.json).
This is local contract engineering, not deployment or sponsor evidence. Parallel
work: canonicalrequirements and newoperatingstore. No inference/funding/signing,
hostedmigration/deploy or submission occurred. Hosted4d943dc/00044 unchanged.

## Current verified release — 30 November 2026

Runtime **4d943dc /00044-ber** is pushed and serving https://ifdeal.tech at100%.
Free original toolkit downloads and bounded CMC parsing are released. Full local
**1983 passed /5 explicit live skips /44 warnings,88.87% lines**; all7 exact-source
CI jobs pass. Actual domain downloads, responsive browser states and old-to-new
guest session/CSRF continuity pass. Independent scoped release review is clear.
[Current release and remaining engineering](HOSTED_RELEASE_2026-11-30.md) ·
[Exact evidence](evidence/staging_release_2026-11-30.json).
Payments/hosted CMC remain off; catalog0. No remaining sponsor submission or
whole-platform production readiness is claimed. Earlier dated entries below are
historical where they differ. Runtime remains pinned even after docs-only commits.

Failed Python3.14 deep-JSON candidate1b87b02/CI46354067749 is preserved;
explicit depth32 guard fixed it in4d943dc. Original regression retained. Actual
PG test cluster stopped after verification; existing Flagsmith infrastructure/results
untouched. Provider boundary mocks and real read-only CMC evidence remain separate.

Exact-source CI46354067749 caught a Python3.14 mismatch:30k nesting parsed
successfully although3.13 rejected it. Added iterative container-depth limit32
and explicit32/33/429boundary regressions.90 scoped tests pass,91.72% combined
coverage;6 standalone real Python3.14.9 parser probes pass. Old full run was
interrupted at1509passes because its runtime was superseded, not marked complete.
Old candidate00043-wif stays zero-traffic;00040-geq remains live pending corrected
CI/full acceptance. No financial/provider/hosted flag is enabled.

## 30 November 2026 — Public tools and CMC safety candidate

Implemented `/tools` with three free original MIT ZIP resources, fixed download
allowlist, digest/size verification, generic failure, attachment headers, strict
CSP and responsive checksum details. Separate from merchant inventory/payments;
operator-delegated store default is DealPilot Tools. Commercial drafts remain
inactive; no fictitious stock, service payment or delivery SLA.

CMC transport now bounds success/error reads at64KiB, closes responses, preserves
429 under malformed/interrupted bodies, and contains decode failures. Shared exact
price parsing bounds coefficient/scale/integral digits before formatting; bounded
status conversion rejects fractional/tiny-underflow values. Independent review
found and repaired numeric amplification and parser errors. **87 focused passes**,
91.45% selected lines+branches;toolkits100%. Build/lint/pip/diff pass.
[Candidate evidence](evidence/toolkits_cmc_hardening_2026-11-30.json).

Full candidate/CI/hosted checks pending at this checkpoint. Previous hosted runtime
remainsc9117cc/00040-geq. Public payments and CMC remain off. Genuine Telegraph
receipts, chain evidence, paid offerings and operating acceptance remain open.

# 2026-11-29 — Original offering artifact validation

Base `19330ce`; native ECC product-capability guidance. Three inactive service
models pass both `MerchantCatalog._validate_products` and `parse_catalog_csv`
with equal contents. All3 ZIPs/17 members match source hashes/sizes and CRC,
include the unchanged MIT license, and reject unsafe paths/symlinks/formula cells.
The blank buyer-fill catalog worksheet contains no invented rows and is correctly
rejected as completed inventory. Rubric weights total100. Validator header typo
corrected and full artifact checks rerun; [record](../pilot/offerings/VALIDATION.json).

`PYTHON_DOTENV_DISABLED=1 /tmp/dealpilot-verify-nov29/bin/python -m pytest -q
 tests/commerce/test_published_catalog.py tests/commerce/test_merchant_catalog.py
 tests/commerce/test_service_requests.py`: exit0, **20 passed in14.60s**,Python3.13.5.
Local deterministic regression only; no live merchant import, hosted change,
provider request, service payment support or genuine settlement inferred.

# 2026-11-29 — Exact deployed source c9117cc

[Sanitized full evidence](evidence/staging_release_2026-11-29.json) ·
[Deployment/scope](HOSTED_RELEASE_2026-11-29.md).

- RED:26 readiness failures; GREEN49 affected tests; selected26 tests100% combined
  line/branch coverage; independent27 tests pass. Counts overlap.
- Full: `PYTHON_DOTENV_DISABLED=1 [explicit isolated PostgreSQL fixture URLs;
  provider keys absent;live opt-ins unset] python -m pytest -q -rs --cov=ai
  --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations
  --cov-fail-under=80 [private JSON coverage/JUnit]`: exit0, **1939 passed,5 skipped,
  45 warnings in479.25s**,88.67994% lines. Actual UTF8 PostgreSQL17.12/Chromium;
  provider,identity,model and chain doubles. The5 live opt-ins were not executed.
- First full run had2 safety-fixture errors from the wrong Flagsmith test DB name
  and was interrupted by the operator agent. Corrected isolated fixture2/2 passes;
  complete full rerun above supersedes it. No frozen experiment traffic generated.
- Compile,Ruff,pipcheck,requirements.lock vulnerability audit,diffcheck pass.
  Three new source commits secret-scan0;242 image files verified by SHA256.
  Four image-directory alerts are generated-manifest hashes, independently
  recomputed;0 source-file alerts, no suppression added.
- Exact [CI46289712719](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46289712719):
  all7 jobs pass. Python3.14 core1799/29skips/36warnings,83.27% lines. Optional SDK,
  WASI/local EVM/signature, browser and PostgreSQL jobs are separate local evidence.
- Two fresh container app processes and actual old→new hosted guest session/CSRF
  continuity pass. Public health/readiness/catalog200; anonymous session401;
  protected pages302; empty catalogAI409 and checkout503. Desktop/mobile six-page
  probes before and after promotion show no overflow/uncaught JS error.
- Fresh CMC: one successful bounded urllib API request, current stable-ID USD
  validation and cached second read; two prior requests resets retained.
  [Provider result](evidence/cmc_reference_2026-11-29.json). No inference/payment.

No fresh real hosted login, provider settlement, hosted restore, customer adoption
or additional submission is inferred. Older checkpoints below retain their own
source/env limitations.

# Test evidence

## 2026-11-29 — PostgreSQL escrow persistence candidate

Source `54e06f8`; RED `dbc6759`:46 failed because backend absent. Initial GREEN
45pass/1failure diagnosed as test account-alias mismatch; helper corrected.
Expanded51/54-pass runs preceded final role hardening. Final focused **58passed
in34.68s**,137/140 lines and39/42 branches,**96.70% combined**. Revised snapshot
transport test separately1pass; count overlaps. Actual isolated PostgreSQL17.12,
synthetic provider/account/grant data; no real provider calls. Root private logs:
`/tmp/dealpilot-escrow-pg-nov29/green-final.log`, focused JUnit/coverage in that folder.

Independent review corrected read-context writes without lock and privileged
session/NOINHERIT membership escalation. Final adapter17pass; independent actual
DB selection9pass/6.24s plus restore1pass/1.64s. The10 selected DB tests overlap
root tests. No remaining critical/high scoped review finding; this is not an
all-platform audit. Matching-version Docker service backup-tool path is configured
for CI but not executed locally; hostpg_dump/psql restoration was executed.

Compile, whole-project Ruff, pipcheck, locked dependency audit and diff pass;
Gitleaks16 local commits through54e06f8 reports0 findings. Full new-source Python
regression passes: **1,913 passed /5 genuine-provider opt-in skips /38 warnings in579.83s;88.74% overall line coverage**; actual isolated PostgreSQL and Chromium.
All five genuine-provider opt-ins remained unset; those tests were skipped.
No runtime source changed during the run. Snapshot/schema checks were local;
no exact-source CI or hosted persistence is claimed. Only the task-owned test
cluster was stopped afterward; pre-existing services/data remain untouched.
[Hashes, commands and review limits](evidence/telegraph_postgres_2026-11-29.json).

## 2026-11-29 — Scoped shipping control increment and restored read-only account

Source `690d814`; Python3.13.5, verified `/tmp/dealpilot-verify-nov29` environment.
New feature RED49 failures at73e9fbf. Independent review exposed8 additional
place-label failures against the provisional shipping implementation (tests
checkpoint616fea1); source not checkpointed at that provisional point. GREEN317
selected passes in6.37s. Selected3 modules:257/273 lines,96/108 branches,
92.65% combined; independent final selection161 passes. Counts overlap.
[Exact commands, source hashes and limits](evidence/telegraph_shipping_2026-11-29.json).

Compilation of ai/commerce/paypal_checkout/web/core/scripts/tests/integrations,
whole-project Ruff, pipcheck, requirements.lock audit and diff check pass. Locked
dependency audit reports no known vulnerabilities. No dependency changes.

Full exact-runtime regression: **1,855 passed /5 genuine-provider opt-in skips /
38 warnings in772.19s;88.58% overall line coverage**. Actual isolated PostgreSQL
17.12/UTF8 and Chromium; synthetic financial/provider/identity/model data. No Python,
CJS,dependency-lock or TOML source changed during the run. Compilation,Ruff,pipcheck,
locked dependency audit and diff checks pass. No new-candidate CI or live settlement
claim. [Exact commands, hashes and limits](evidence/telegraph_shipping_2026-11-29.json).

Actual replacement-key GETs: balance200 (1USDC available/escrow,0debt), payment
methods200 (email account, default escrow, Solana x402 capability). No paid POST,
wallet action, new account or fabricated network/contract/receipt binding.
[Account evidence](evidence/telegraph_account_restored_2026-11-29.json).
Native ECC skills are advertised and applied in this fresh session; scoped CLI
list confirms enabled2.2.3. Hooks not run; browser tools registered but not invoked.
Independent receipt research still lacks a complete current proof/ABI/payer-binding
contract; matching provider accounting must not be relabeled settled payment.

## 2026-11-29 — Final local candidate and Reactive offline build

Source `d43848e6d9ff846e7a63ddf7ad0946a43568b429`; Python code unchanged from4fa3f11 while separately tested
CJS build landed. Final full command with all three explicitly disposable DB URLs:
**1,794 passed /5 skipped /38 warnings,537.58s,88.59% lines**. The five skips are
Aevum/BCH/Cortensor/Reactive/Telegraph opt-in genuine-provider probes. Actual
PostgreSQL17.12/UTF8 and Chromium; synthetic identities/catalog/payment/model
boundaries. [Commands, hashes and limits](evidence/post_flagsmith_candidate_2026-11-29.json).

Reactive six-module Python112 passes with91.65% selected line+branch coverage;
independent runtime35 passes plus adversarial checks. Compiler6 actual pinned-lib
checks, independent6, local EVM suite, node syntax and npm audit pass. Guarded
artifacts match separate invocations byte-for-byte; no deployed-runtime claim.
[Build source/hash evidence](evidence/reactive_local_build_2026-11-29.json).

Whole-project Ruff/compilation/pipcheck pass. Requirements.lock audit and Reactive
npm audit report no known vulnerabilities. Exact-candidate CI remains unrun. Real
x402 optional signer SDK compatibility is not verified; warnings are not hidden.
One own-cluster restart failed because task socket/port options were omitted;
dependent run interrupted, explicit options/connectivity verified, then final
successful run. This did not stop any preexisting service or use hosted data.

Scoped merchant review: original mixed selection34 passes/4 environment errors;
correct interpreter rerun of those4 passes. Additional18 inline synthetic smoke
assertions were not retained as a script; not presented as a reproducible artifact.
[Independent review record](evidence/merchant_scoped_review_2026-11-29.json).

Fresh read-only Cloud Run revision/digest corroborates the historical deployment;
its inherited SHA label is stale. No deploy/push/spend/post/experiment traffic.

## 2026-11-29 — Telegraph credential and HTTP hardening

Runtime source `face066b4557eae68ace39b614810e882501f90b`, local Python3.13.5. [Exact commands/results](evidence/telegraph_hardening_2026-11-29.json).

- Credential binding/global hold cap/migration suite:80 passes, independent80 passes.
- Focused combined suite:189 passes in4.84s;90.30% selected lines/branches.
- Full normal suite with core+integration line coverage:1,542 passes /246 skips /
  38 warnings in441.52s;80.43%. Real browser journeys use synthetic provider data.
- Separate actual PostgreSQL17.12/UTF8 regression:232 passes in116.98s,15 modules,
  isolated loopback `dealpilot_test` and `dealpilot_flagsmith_test`; original
  Flagsmith experiment is never used. Selections overlap; do not sum counts.
- Compilation, whole-project Ruff, dependency consistency, requirements.lock audit,
  new-commit Gitleaks and diff validation pass. Tracked archive scanner initially
  reports12 historical non-secrets; unscoped directory includes20 ignored private
  matches. [Classification](evidence/secret_review_2026-11-29_post_flagsmith.json),
  not an assertion of a zero-finding unscoped scan or historical key revocation.
- Independent scoped review repaired explicit nesting bounds, unusual Decimal
  exponent handling and fractional extension behavior. Fractional timestamp test
  uses a signer double, not a real x402 SDK; unknown numeric extensions fail closed.
- Additional PG run first failed SQL_ASCII driver decoding, then dedicated fixture
  name protection (96 pass/1error). Only new disposable databases were corrected;
  final232 passes. Initial interrupted/error attempts are not counted as passes.
- Current public schema GETs and hosted route GETs are genuine read-only evidence.
  Paid transport remains off; replacement key's payment-method401 is retained.
  No inference, wallet signature, provider purchase, deployment, push or post.

No standalone type check/all-language rebuild/real-provider settlement/current CI
claim. The38 warnings include existing SQLite resource and UTC deprecation debt.
Historical 1,557-test optional-environment results below are separate checkpoints.

## 2026-11-29 — Verified isolated Flagsmith setup

Implementation `7aed5a6bcad94e7533fecff008e96439798e43c1`; local evaluation only.

- `/tmp/dealpilot-verify-nov29/bin/python -m pytest -q flagsmith/test_bootstrap.py`:
  **17 passed in0.42s**. Synthetic; no provider/event claims. Two new export tests
  failed before implementation, then passed with secure recovery.
- Same interpreter Ruff on both helper/test files: pass. Compilation, wrapper shell
  syntax, diff and actual-secret exclusion checks: pass.
- `./flagsmith/compose ps -a`: migration exited0, three services running, DB healthy.
  Both port8000/8001 liveness200, dashboardHTML200; loopback-only publications.
- Official CLIv2.0.0 installer verified release checksum; no startup file edits.
  `flagsmith auth status --json` exit0 (master, host-scoped credential source).
  `flagsmith project list --json` exit0 and expected project ID/name match.
- Actual local API: expected admin identity/privilege, unique named CLI admin key,
  and both warehouse states/configurations independently retrieved and verified.
- Independent source review repaired/checks recovery and credential handling;
  final export rereview reports no material findings. No real private data read by
  reviewer. Private handoff and all secrets ignored/mode0600.

Previous runtime failures remain in [setup evidence](../../flagsmith/setup-evidence.json).
No flag, exposure, conversion, experiment result or submission readiness is proved.
Broader application tests and unrelated draft SDK/UI changes were not rerun here.


## Verified Terminal 3 checkpoint — 9afb513

Source `9afb5139c4e229f2f0ec0ffa9760fe212e68ca92` passed all six
[CI jobs](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46233323767).
Python 3.14 core: 1,432 passed / 14 skipped, 83.00% line coverage. Dedicated
private quote preparation: 15 passed, 30/30 lines and 8/8 branches. SDK: 51 passed,
97.24% lines; Rust: 16 passed and WASI build/capabilities/audit passed. Optional
QDay: 175 passed; Reactive: 122 passed; OpenMinion: 94 passed. Selections overlap.
Local fresh Python 3.13 full: 1,557 passed / 5 opt-in live skips, 87.99% lines.
[Exact artifact hashes and limits](evidence/terminal3_protected_2026-11-29.json).
No hosted activation or genuine protected workflow is claimed. CI/local component
hashes are retained separately; bitwise reproducible builds are not claimed.


## 2026-11-29 local private procurement candidate

51 Node tests pass97.24% selected line coverage/89.05% branch. Actual pinned SDKs;
synthetic responses.23 Python checks pass20.74s,97.44% combined line/branch;
helper100%, actual disposable PostgreSQL17.6 and synthetic buyer/catalog.
16 native Rust tests pass; pinned1.91.1 Clippy/format, WASI build, actual
wasm-tools1.240.0 validation and exact capability allowlist pass. No HTTP import.
Independent51 Node,19 PG (4 additional adversarial),16 native, independent component
build, real worker shutdown and final15 stable-retry PG pass. No remaining material
finding in this local scope. Rust native line coverage is not measured.

Fresh Python3.13.5 install matches all114 core pins plus optional QDay/Reactive/
OpenMinion. Initial old.venv run lacked Firebase Admin and was interrupted; it is
not final-candidate evidence. One install command used an absent optional filename
before correction; a diagnostic run was interrupted to isolate coverage files.
Final separate-file full run: **1,557 passed, 5 opt-in live skips, 38 warnings
in 464.17s; 87.99% line coverage (8,831/10,036)**. Actual disposable PostgreSQL
and Chromium; synthetic provider/merchant/identity data. Full-project branch
coverage is not claimed. Source/CI and artifact hashes are retained in
[machine evidence](evidence/terminal3_protected_2026-11-29.json).
Core/QDay/Cortensor pip audits, npm audit and RustSec cargo-audit report no known
vulnerabilities. Compile, Ruff, dependency and syntax checks pass.

Genuine credential-free default transport verifies signed manifest but rejects
attestation; public quote endpointHTTP400. No key, grant, protected contract,
credit transfer or actual adoption. Fresh hosted HTTPS health/readiness200/catalog0;
no deployment or real account sign-in repeated. These observations do not establish
submission or live-money production readiness.

## Verified e1f0a2d CI and genuine T3 onboarding — 2026-11-28

[CI46142162425](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46142162425) passed all6 jobs on exact source
`e1f0a2d2273d979f43ec734e61d9a11a8daaf859`. Python3.14 core1409 passed/14 skipped,
190.042s,82.95% line coverage (8245/9940). Dedicated retention26/0,4.513s,100%
new-module41/41 lines and18/18 branches. Official stateless SDK34/0,0.203s,
95.87% line/88.64% branch; optional QDay175/0,33.864s,92.56%; Reactive122/0,
13.472s,92.64%. Selections overlap. Provider/business inputs remain synthetic;
[retained artifact hashes](evidence/access_cleanup_2026-11-28.json). Local frozen
full1534/5 opt-in live skips,87.97% remains the separate Python3.13 result below.

**Genuine account setup, separate from tests:** supplied DID authenticated as the
developer; initial memberships empty. One org and one private agent created once,
using the actual pinned full SDK5.44.1 verified encrypted admin session. Fresh
sessions confirmed org admin, roster and private card; direct contract grants0.
Agent key saved privately; no agent credit transfer/delegation/publication or
useful business protected workflow. Onboarding is metered; exact per-operation
credit usage not measured. Optional TLS-key attestation remains unavailable, so
no opaque-key confidential transport/protected execution/adoption is claimed.
[Sanitized SDK observations](evidence/terminal3_provisioning_2026-11-28.json).
No hosted changes or real password/session tests were repeated.

The following candidate notes describe the earlier pre-provisioning state.

## Current candidate — bounded retention and T3 identity setup

Frozen Python3.13.5 runtime: **1534 passed/5 skipped/37 warnings in765.01s**,
**87.97%** line coverage (8802/10006). Actual disposable PostgreSQL17.6/Chromium;
synthetic catalog, identities, wallets and settlement/model inputs. Full-project
types/branch coverage not claimed. Five opt-in genuine-provider probes skipped.
Focused retention26 pass8.38s; new module41/41 lines and18/18 branches,100%,85% gate.
Independent26 in7.01s, two real CLI/SQLite contention probes and one separate
audit-lock rollback probe pass. Public order status is a projection; preservation
tests compare actual financial rows. An earlier full run was stopped after the
preflight repair; its partial result is not used as final evidence.

T3 exact minimal identity policy and no-escalation checks:34 passed,95.87% line /
88.64% branch over boundary/CLI, actual0.8.0 SDK and synthetic HTTP. Independent33
before final test-only additions pass. Previous39816f8 exact-source
[CI46140334766](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46140334766)
passes all6 jobs: SDK31/0,95.73%; Python3.14 core1383/14 skips,181.386s,82.87%.
No old CI result is substituted for the new candidate.

Ruff, compileall, pipcheck, core pip audit, SDK npm audit and syntax/diff checks
pass. New exact-source CI and staged secret scan follow commit;
[source/commands/artifact hashes](evidence/access_cleanup_2026-11-28.json).
One exploratory migration command used nonexistent paths and ran no tests;
actual migration regressions ran in the final full suite.

Separate **genuine unauthenticated** T3 diagnostics: SDK5.44.1 signed trust
manifest verification and encrypted keyless handshake passed, no unsafe trust.
Optional TLS-key attestation returned400 over HTTPS; it is not verified. No key,
authenticated DID, organization, protected operation, grant/funding or adoption
is claimed. [Evidence](evidence/terminal3_public_trust_2026-11-28.json). Algorand's
public capability GET200 is [metadata only](evidence/algorand_protocol_metadata_2026-11-28.json),
not x402 implementation or payment. No hosted deletion/deployment occurred.

## Verified39816f8 — initial Terminal 3 stateless SDK discovery

Pinned Node22/official `@terminal3/t3n-client`0.8.0: **31 passed/0 failed/0 skipped
in0.389s**,95.73% line,88.00% branch,84.62% function coverage over the SDK boundary
and CLI;85% line gate. The real SDK runs against injected synthetic HTTP. No
credentialed account call, protected invocation, adoption or TEE proof occurred.
Independent31 tests at95.65% before the provenance-only CLI change and a separate
real-timer abort probe passed. Fixed stalled reads/cancellation and org ownership
ambiguity. Final rerun includes untracked runtime source reporting.

`npm ci --prefix integrations/terminal3 --ignore-scripts`, npm audit (zero known
vulnerabilities), both Node syntax checks, Ruff, compileall, pipcheck and diff
checks pass. Python runtime is unchanged from ddcca3d; its full results below
are carried, not represented as a fresh full run. New six-job exact-source CI
and staged scan are tracked in [SDK evidence](evidence/terminal3_sdk_reads_2026-11-28.json).

## Verified ddcca3d — Reactive correlation and governed inference

[Exact-source CI46139262359](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46139262359)
passed all5 jobs: Python3.14 core1383 passed/14 skipped,198.136s,82.80%
(8195/9897); focused Reactive122/0,10.522s,92.64% (478/516); optional QDay175/0,
49.630s,92.56% (672/726); both local EVMs and pinned OpenMinion contracts pass.
Counts overlap; interpreter-specific coverage denominators differ from local3.13.

Python3.13.5 frozen runtime: **1,507 passed /5 skipped /38 warnings in362.32s**;
**87.92% line coverage** (8,759/9,963). Actual local PostgreSQL17.6/Chromium and
existing local signatures; synthetic identities/catalog/wallets/RPC/model inputs.
Five opt-in live Aevum/BCH/Cortensor/Reactive/Telegraph probes were skipped; no
types or branch-coverage result is claimed. Existing warnings remain.

The backup/restore test was added after full suite collection, then passed
separately. Final **122 focused checks passed in36.04s**, **93.03% coverage**
(507/545) across verifier, transport, advisor, worker and operator CLI;85% gate.
This includes actual PostgreSQL dump/restore/reopen/replay, synthetic model/RPC,
quota/concurrency/crash, authorization, schema drift and retained-evidence
integrity cases. Independent121 focused +8 adversarial probes +1 restore passed.
Earlier development failures exposed a wrong legacy FK table name, immutable
mapping copy validation and test fixtures that did not actually mutate data or
capture the original bound method; repaired and reverified, not hidden.

Compileall, Ruff, pipcheck, core/Reactive pip audits, local EVM and npm audit
pass. A fresh pinned core+Reactive environment passed imports/Keccak/help and
contains no wallet signer. Source/artifact SHA256s, commands, exact-source CI and
staged secret scan are retained in [current evidence](evidence/reactive_advice_2026-11-28.json).
Overlapping test sets are never summed into one suite count.

Actual new transport read-only chain-ID requests match all three testnets at
2026-11-28T11:14:39UTC. This is connectivity metadata only: no deployed correlated
loop, wallet operation, genuine associated model execution or new hosted release.

## Previous source — efdc841, protected QDay wallet workflow

Frozen Python 3.13.5 run: **1,392 passed /5 skipped /38 warnings in 329.82s**,
**87.65% line coverage** (8,364/9,542). Actual isolated PostgreSQL 17.6, local TLS
Chromium and real local ECDSA; identities, offerings, wallet transactions and
settlement RPC are synthetic. All optional wallet/goods/HTTP/browser cases ran.
The five skips are explicitly opt-in Aevum/BCH/Cortensor/Reactive/Telegraph live
probes. Existing resource warnings remain; types/branch coverage not claimed.

Final [exact-source CI 46130534505](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46130534505)
passed all five jobs. Python 3.14 core: **1,267 passed /14 skipped**,149.116s,
**82.42%** (7,827/9,496); optional wallet/goods/HTTP/browser: **175 passed /0 skipped**,
34.525s, **92.56%** (672/726), above its85% gate. Counts overlap across jobs;
never sum them. Local EVM/SDK jobs also pass. Existing Node20-target action
runtime deprecation annotations are not suppressed.

The initial384d688 optional CI job failed1/174 (173 passed) on concurrent
settlement: separate READ COMMITTED order/receipt reads mixed snapshots. A
forced-overlap regression failed locally 2.46s; efdc841 uses one JOIN snapshot
and validated listing fields. The final affected goods/HTTP/TLS suite passed
**66 cases in 62.02s**, independently 7 race cases plus 1 listing probe. Earlier 125
pre-repair affected cases and pre-repair full runs are supplementary, not final
candidate evidence. Other review repairs cover first permission events,
concurrent/late wallet requests, invoice/protocol substitution, unsupported
merchant terms before signing, member revocation and truthful activation copy.

Compilation, Ruff, dependency consistency, core/optional pip-audit and redacted
staged secret scans pass. The optional nonroot image builds from 216 allowlisted
runtime files; SDK imports and every source hash match efdc841 with network off.
It contains no `.env`/docs/tests and was not published/deployed. Anonymous hosted
HTTPS check 09:23:20 UTC returns health 200/readiness 200/catalog 0/QDay404; it is
not this new candidate or a wallet/sign-in/payment test.

[Machine evidence, hashes and limits](evidence/qday_wallet_checkout_2026-11-28.json) ·
[Wallet reproduction](QDAY_WALLET_CHECKOUT.md). No genuine QDay payment, router
deployment, hosted migration or public activation is claimed.

## Previous source — d3f1499, optional QDay goods financial boundary

Frozen full Python 3.13.5 run: **1,318 passed /6 skipped /38 warnings in397.14s**;
**87.44% line coverage** (8,141/9,310), actual isolated PostgreSQL and Chromium.
All47 new goods cases ran. Five skips require opt-in external provider probes;
the separate `EVIDENCE_TEST_POSTGRES_URL` was unset for one existing ledger case.
That case then passed in1.01s against the same disposable local database; this
does not turn the full run into1319/5. Branch coverage/types not claimed.

Independent47 focused cases passed130.93s, plus5 adversarial probes31.38s.
Tests include local EOA signatures, real PostgreSQL concurrency and actual local
pg_dump/restore; RPC settlement data/identities/offerings are synthetic. New
goods-module full-run line coverage is89% (261/293). Compilation, Ruff, pipcheck,
core/optional dependency audits and staged redacted secret scan pass. The earlier
153-case affected run overlapped final test additions and is supplementary only.
Source [CI 46122723087](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46122723087)
passed all five jobs. Python 3.14 core:1,213 passed/12 skipped,176.412s,82.71%
coverage; separate optional wallet/goods job:102 passed/0 skipped,21.043s,91.10%
critical coverage (85% gate). Both EVM jobs and SDK pass. Existing action runtime
deprecation annotations remain; warning-free CI is not claimed. Hosted source
remains7878875/00038 with financial controls off.

Genuine bounded read-only funding observation:1 tQDAY/5 tUSD8 on chain44005,
block4326196, six decimals and canonical block-hash recheck. No actual operator
signature, router deployment, transfer or commerce settlement was performed.
[Exact scope, repairs and artifacts](evidence/qday_goods_orders_2026-11-28.json) ·
[Funding evidence](evidence/qday_wallet_funding_2026-11-28.json).

## Current source — 7878875, scoped wallet proofs and owner operations

Frozen local full run: **1,272 passed / 5 skipped / 38 warnings in 312.16 seconds**,
Python 3.13.5, **87.33% line coverage** (7,863/9,004 lines), actual disposable
PostgreSQL 17.6 and Chromium. Five skips are explicit opt-in network/provider probes;
all other provider/identity/RPC data in this run are synthetic. No funds moved.
Project-wide type/branch coverage and warning-free operation are not claimed.

55 focused real-local-signature/PostgreSQL proof cases pass; scoped coverage
95.38%. Independent review repeated 43 wallet and 12 quote cases plus adversarial
checks. Repaired malformed-signature exception conversion. Six owner operations
SQLite/PostgreSQL/browser cases pass, independently 6, including 320/1280 keyboard
navigation and denial/no-store. Initial implementation/fixture failures and their
root causes are preserved in [evidence](evidence/qday_wallet_proofs_2026-11-28.json).
The earlier 1266-case run preceded operations and is superseded for final acceptance.

Compilation, Ruff, pipcheck, core/optional pip-audit and staged redacted secret scan
pass. Exact-source [CI 46116602853](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46116602853)
passed all five jobs. Python 3.14 core: **1,213 passed / 11 skipped**, 180.854s,
85.46% line coverage. Optional wallet job: **55 passed**, 6.793s, **94.80%**
critical-module coverage (85% gate); both EVM and SDK jobs passed. Core excludes
the optional verifier SDK; the dedicated job installs and tests it explicitly. Source-only
224-file image and no-traffic 00038 probes passed; promoted-domain probes passed
at 06:33 UTC. Financial configuration remains off; rollback 00036 retained.
No wallet/journal hosted migration, genuine operator-wallet signature/network transaction, fresh password
login or merchant product is claimed. New read-only PayPal OAuth and Aevum token
metadata are connectivity observations, not settlement or verified token source.

## Previous source — 39cb235, internal PostgreSQL journal

**1,211 passed / 5 skipped / 38 warnings in 229.12 seconds**, Python 3.13.5,
**87.07% line coverage**. Real isolated local PostgreSQL 17.6 and Chromium ran.
New Aevum journal line coverage: 89.92%; branch/types not claimed. 42 focused PG
cases pass in 9.96s, independently **42** in 10.36s. Chain and provider results are
synthetic; no funded provider workflow or public wallet action was executed.

Compilation, Ruff, pipcheck, requirements.lock audit, staged secret scan and diff
checks pass. The first draft PG run exposed 3 code defects and 1 fixture error;
all repaired. Independent review also repaired retained-proof validation and
constraint/trigger/function drift, including WHEN(false) and trigger arguments.
Actual local pg_dump/restore recovered retained plans/receipt observations; new
plans remained denied. This does not prove hosted restore or payment settlement.

The earlier in-progress full run was stopped at 1,022 passed / 3 skipped after
review changed code. It is excluded from final acceptance. The new full run
above used frozen source. Remaining ResourceWarnings/deprecations are not hidden.

Exact-source [CI 46108784161](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46108784161)
passed all four jobs: Python 3.14 core **1,207 passed / 9 skipped**, 87.12% line
coverage; SDK **94 passed**; QDay/Reactive local EVMs, audits and secret scan.
Source-only container preflight passed with actual disposable PostgreSQL,
synthetic provider configuration, public account pages and protected-route denial;
no automatic journal schema was created and stock stayed unchanged. No-traffic
and promoted-domain checks passed on 00036-pob at 2026-11-28 04:48 UTC: valid
HTTPS, public pages, protected denial, 320px layout, popup empty-catalog guidance,
CSRF and pre-rollout anonymous session continuity. Public catalog remains empty;
no model invocation, new password sign-in, hosted journal migration or payment.
Runtime configuration is unchanged, traffic 100%, rollback 00033-juc.
[Evidence](evidence/qday_postgres_journal_2026-11-28.json) ·
[Journal guide](QDAY_POSTGRES_JOURNAL.md).

## Test-only follow-up — deterministic affiliate expiry

[Documentation CI 46109468905](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46109468905)
failed one existing browser case: **1 failed / 1,206 passed / 9 skipped**,
177.01 seconds. The five-second synthetic offer had legitimately expired before
browser navigation. No product or journal source had changed.

The test now shares a fixed server/browser clock, proves the valid external
referral, then advances exactly to expiry and verifies both automatic browser
removal and server API denial. No longer depends on Chromium starting in five
seconds. Production clock/expiry code and all original safety assertions remain.
**3 focused cases pass in 3.59s**, independently **1 browser case in 3.36s**;
Ruff and compilation pass. Independent review found no material issue.
Official [Playwright Clock guidance](https://playwright.dev/python/docs/clock)
supports fixed Date while leaving interval timers running. The failed run is
retained in checkpoint evidence, not relabeled as green.

Correction **a0a6291** passed [CI 46109965919](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46109965919)
in all four jobs. Actual Python 3.14 artifact: **1,207 passed / 9 skipped**,
160.175 seconds, **87.12% line coverage**; SDK, both local EVMs, audits and
secret scan pass. All 218 source-only runtime-image files match the deployed
39cb235 snapshot, so no new application deployment was necessary.

## Previous hosted application — 45d30c7, internal QDay dispatch reservation

Full frozen source: **1,168 passed / 5 skipped / 39 warnings in 216.09 seconds**,
Python 3.13.5, **87.0134% line coverage**. Actual disposable PostgreSQL and Chromium.
Identity/finance/provider results use doubles except separately named historical
probes. No new funded provider workflow is claimed. New reservation module has
94.85% line coverage; types/branch coverage and warning-free release not claimed.

Exact-source [CI 46051802129](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46051802129)
passed all four jobs: Python 3.14 **1,164 passed / 9 skipped** in 167.574 seconds,
87.01% line coverage; pinned SDK **94 passed**; QDay and Reactive local EVMs;
compile/Ruff/pipcheck/core+optional audits/available-history secret scan. Downloaded
JUnit/coverage artifacts confirm counts. Action Node20 deprecation annotations
remain nonblocking; runner forces those actions to Node24.

**205 focused QDay tests pass**, independently 205 in 2.12 seconds plus additional
old-writer, PK/rowid REPLACE, floor/actor/schema/history/expiry probes. Review
repaired store-floor bypass and historical blank-actor acceptance; no remaining
material finding in the internal trusted-caller scope. Global policy epochs,
wallet ownership, different-order identity and hosted settlement remain gates.

An isolated abrupt child exit after commit followed by a fresh process recovered
the identical persisted plan and rejected a competing router. Zero RPC/provider
calls/funds. This verifies local SQLite reservation persistence only. It is not a
hosted financial restart, settled receipt or genuine Aevum transaction.

Source-only image passed local PostgreSQL boot, no-traffic HTTPS/CSRF/mobile and
promoted-domain checks. Public source 45d30c7/revision 00033 is at 100% traffic,
settings unchanged. The first post-promotion probe wrongly expected a catalog
mapping instead of its existing JSON-list API; corrected probe passes. Cookie/CSRF
continuity assertion had already passed before that probe error. No app patch or
fabricated success. Empty catalog 409 invokes no model; protected routes deny
anonymous access. Real password sign-in remains historical on 75b1eb7.

Follow-up 41aee98 closes the new malformed-schema test's SQLite connection and
clarifies hosted durability docs; runtime/image unchanged. **32 focused tests
passed** afterward. [Follow-up CI 46052535686](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46052535686)
passed all four jobs. A final test-only abrupt-exit regression is now codified: 33 reservation cases
pass (independently 33 in 0.95 seconds), and 206 combined QDay cases pass in 2.26s.
No application runtime change. The full source 45d30c7 run's 39 warnings
remain its exact result, not retroactively edited.

[Evidence](evidence/qday_dispatch_2026-11-27.json) ·
[Release](RELEASE_CANDIDATE.md) · [Protocol/gates](QDAY_INVOICE_PROTOCOL.md).


## Previous application — bbc2d97, QDay protocol and merchant UI

Frozen application source a446bbb: **1,136 passed, 5 skipped, 38 warnings in
333.78 seconds**, Python 3.13.5, **86.86% line coverage**. Actual disposable
PostgreSQL and Chromium ran. Provider/financial identities are doubled except
separately named genuine probes. bbc2d97 changes only the local EVM clock;
production expiry checks remain unchanged. Existing ResourceWarnings remain.
Project-wide types and branch coverage were not run or claimed.

Exact-source [CI 46049627079](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46049627079)
passed: Python 3.14 **1,132 passed / 9 skipped** in 174.087 seconds, 86.91% line
coverage; pinned SDK **94 passed** in 15.270 seconds. QDay local EVM, compile,
Ruff, pipcheck, core/optional audits and available-history secret scan passed.
Downloaded JUnit and coverage artifacts confirm these counts.

Focused final protocol tests: **58 passed**, module line coverage 94.26%.
Independent review previously ran 56 protocol cases; root added two historical
observation-recheck cases and reran all 58. Merchant review ran 23 focused cases
and manual negatives; the final 9 browser checks passed at 320/390/1280 as
applicable. CSV overflow was reproduced and repaired without changing CSV syntax.
No remaining material finding in the scoped independent review.

Local EVMs execute compiled Solidity against synthetic token/system fixtures,
using generated disposable accounts. QDay verifies Python/Solidity agreement,
receipt/calldata, allowance, token failures, reentry and replay atomicity; Reactive
checks owner, authenticated caller, event identity and callback deduplication.
The agent and root independently reran both suites on fe39fed; both passed.
Both package audits report **zero known vulnerabilities**. No public transaction
or operator wallet is involved. The new dedicated Reactive CI job pins the
reviewed official Omni library revision; see
[CI 46050707784](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46050707784).
All four jobs passed: core 1,132/9 skipped in162.247 seconds,86.85% coverage,
optional SDK 94 and both EVM jobs. Nonblocking action Node20 deprecation annotations
remain; the runner forced those actions to Node24.

Failures preserved: missing module/form requirements first failed acceptance
checks; corrected. A mixed-source intermediate run saw 2 failed/982 passed/5 skipped
before being stopped; a fresh frozen full run passed. Initial QDay CI used a host
clock inconsistent with the simulated chain; test clock fixed and superseding
CI passed. Old optional Reactive tool audit found 10 vulnerabilities, including
1 critical; clean pinned EDR replacement removed them. No security suppression.

Genuine read-only Aevum RPC on a446bbb confirmed chain 44005, code present and
6 decimals. It did not independently review token/proxy implementation or execute
a transfer. Local image preflight used disposable PostgreSQL and a sentinel key.
No-traffic then promoted 00030 checks pass HTTPS, health/readiness, public pages,
secure anonymous session, CSRF, invalid-token denial and mobile layout. Domain
check at 18:36 UTC confirmed protected pages redirect and anonymous session 401.
Empty catalog advice returns 409 without invoking the model. Real operator
password sign-in is historical on 75b1eb7, not repeated on this candidate.

See [sanitized evidence](evidence/qday_protocol_2026-11-27.json),
[protocol](QDAY_INVOICE_PROTOCOL.md) and [release](RELEASE_CANDIDATE.md).


## Previous application candidate — cb58080, 2026-11-27

Full final local run: **1,075 passed, 5 skipped, 38 warnings in 294.34 seconds**,
Python 3.13.5, **86.81% line coverage**. Actual disposable PostgreSQL and Chromium
ran. Providers and finance use doubles except separately named genuine probes.
Five opt-in live tests skipped. Branch coverage and project-wide types not claimed.

Exact-source [CI 46042987218](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46042987218)
passed: Python 3.14 core **1,071 passed / 9 skipped**, optional pinned SDK
**94 passed**. Core line rate 0.8680. Compilation, Ruff, dependency consistency,
core/optional vulnerability audits and available-history secret scan passed.
Local source scans found no leaks. The initial run had four UI-contract failures;
all affected checks and the full suite passed after correction.

Scoped independent review validated 20 distinct account/route/browser checks,
12 page and three keyboard-menu checks; a final six-case review covered the safe
legacy redirects. No remaining material scoped finding. Existing SQLite
ResourceWarnings remain; a warning-free release is not claimed.

Genuine hosted operator sign-in, session read, owner/moderation access, reload and
logout passed on 75b1eb7 / 00024-xow. Managed request metadata confirms the sequence;
passwords/tokens/cookies were not accessed by the agent. Current 00027 / cb58080
changes only public legacy redirects; anonymous session continuity across that
rollout passed. Real password login was not repeated on 00027. Actual Firebase SDK
loading and anonymous HTTPS/cookie/CSRF/revocation checks also passed. A provider
configuration read/update/readback confirmed the 12-character policy and existing
email privacy protection. No new account, email or financial transaction was
created by the agent during this checkpoint.

The final live popup check waited for the actual recommendation POST and completed
rendering: HTTP 409 with “No verified merchant catalog is published yet.” Loading
cleared with no page errors. It did not invoke a model. Review corrected a probe
that had previously matched the loading text prematurely.

See [sanitized evidence](evidence/hosted_accounts_2026-11-27.json) and
[release candidate](RELEASE_CANDIDATE.md). Runtime readiness 200 is not a claim
that merchant data, production operations or hackathon requirements are complete.


## Previous local source — 00dd90d, 2026-11-27

**1,069 passed, 5 skipped, 39 warnings in 196.50 seconds**, Python 3.13.5,
**86.78% line coverage**. Actual disposable PostgreSQL and Chromium ran; identity,
financial and sponsor providers are doubled except separately named genuine
probes. Opt-in live probes skipped. Compile/Ruff/pipcheck/diff checks passed.
Exact-source [CI 46028392471](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46028392471)
passed: Python 3.14 core 1,065 passed / 9 skipped, optional SDK 94 passed; both
dependency audits and secret scan passed. No new deployed revision is claimed.

QDay checks: 115 passed, five existing warnings, 91.15% adapter line coverage and
100% new helper Python line coverage. Independent review ran 113 checks plus two
startup/transaction cases. See [scoped evidence](evidence/qday_replay_2026-11-27.json).
A third real OpenMinion sample run passed while recording a genuine 110.8-second
local video; [provenance](evidence/cortensor_recording_2026-11-27.json). The video
is unpublished, contains no credentials and is not a deployed-product claim.
Branch coverage, project-wide type checks and genuine payment are not claimed.

## Previous SDK source — 87dddde, 2026-11-27

Full final suite: **1,040 passed, 5 skipped, 39 warnings in 242.44 seconds**,
Python 3.13.5, **86.71% line coverage**. Actual disposable PostgreSQL and Chromium
ran; provider/identity/financial boundaries use doubles except named separate
live probes. Five opt-in provider tests skipped. ResourceWarnings remain; branch
coverage and a project-wide type-check gate were not run.

A fresh core-development plus optional-SDK environment installed successfully,
pipcheck passed, and all 96 focused advisor/output/diagnostic/actual-SDK local-HTTP
checks passed in 18.01 seconds. Scoped independent review passed 89 checks, then
13 depth edges and 4 encoding/finalization contracts. Compile, Ruff, pipcheck,
core/optional lock audits and available-history secret scan pass. Current CI is
[run 46026625713](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46026625713);
both jobs passed: Python 3.14 core 1,036 passed / 9 skipped, optional SDK 94 passed.
Dependency audits and secret checks also passed on that source.

Two real OpenMinion/Featherless sample runs passed, each with three upstream
requests, observed catalog tool, strict SKU JSON and completed finalization.
Earlier failed runs are preserved. Operator-led local Firebase session creation
and its authenticated read also succeeded; email delivery was operator-reported.
No user password or cookie was accessed. These facts do not enable hosted accounts,
create merchant inventory or verify settlement. Public image remains `85fa789`.

See [checkpoint](evidence/cortensor_checkpoint_2026-11-27.json),
[real session](evidence/account_local_session_2026-11-27.json),
[model pass](evidence/cortensor_hybrid_2026-11-27.json),
[reproduction](evidence/cortensor_hybrid_repeat_2026-11-27.json) and
[Cortensor package](submissions/cortensor/README.md).

## Historical source results below


[Exact-source CI 45996700235](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/45996700235)
passed: Python 3.14 core 970 passed / 7 skipped; optional SDK job 73 passed.
Dependency audits and secret scan passed. The local results below also execute
the optional SDK in the same environment and therefore have a different skip count.

Latest final source `5347144`: **972 passed, 5 skipped, 28 warnings in 182.57 seconds**;
86.70% line coverage. Both disposable PostgreSQL environment variables were set
in the same full run, including Chromium. [Machine-readable scoped results](evidence/tenant_orders_2026-11-27.json)
include the exact command, module coverage, separate independent review passes,
local backup/restore/new-process recovery, image and deployed-domain checks.
These finance/identity results use doubles. A separate real SDK attempt failed
strict selection; see [failed evidence](evidence/cortensor_finalization_2026-11-27.json).

The local image harness initially expected an HTTPX session over HTTP to send its
Secure cookie; CSRF correctly rejected it. Chromium was used instead, preserving
Secure cookies and application CSRF. Its actual empty-catalog response is 409.
A system-Python browser probe lacked Playwright; rerunning the pinned environment
passed. Neither issue required weakening runtime controls. Initial uncommitted
order code lacked the new service at the failing acceptance run; review found
three implementation issues, repaired with meaningful regression tests.

Older runs below retain their own dated scope and do not supersede this result.

Latest 2026-11-27 tenant-order verification: [source `aea7e7d`, commands, exact
scopes, independent review and limitations](TENANT_ORDERS_2026-11-27.md).
47 focused local PostgreSQL/Chromium checks pass; broader pre-refinement run
947 passed / 5 skipped / 26 warnings; final service/route/configuration checks
39 passed. These payment and identity results use doubles. No new sponsor
settlement or genuine buyer-approved PayPal capture is claimed.

Date: 2026-11-16. Environment: local virtualenv, Python 3.13, dependencies from `requirements-dev.txt`. `x402[evm]==2.28.0` is installed in that virtualenv only.

## Deterministic

```bash
.venv/bin/python -m ruff check integrations/telegraph tests/commerce/test_telegraph.py tests/integration/test_telegraph_live.py web/commerce_routes.py config.py
.venv/bin/python -m pytest tests/commerce/test_telegraph.py -q
.venv/bin/python -m pytest tests/commerce tests/security tests/test_config.py -q
```

Observed: ruff passed. Telegraph file: `14 passed`. Broader set: `226 passed, 1 skipped`. The skip is the live Telegraph test, which does not run unless `TELEGRAPH_LIVE=1`. These tests use a scripted transport. They are not chain evidence.

## Live and unpaid

```bash
TELEGRAPH_LIVE=1 .venv/bin/python -m pytest tests/integration/test_telegraph_live.py -q
```

Observed: `1 passed` in about 10 seconds. The dev node returned miner `CRYPTO_PRICE_USD` and HTTP 402 for an ask with no `PAYMENT-SIGNATURE`. Networks included `eip155:11155111` and `eip155:84532`. `paid` is false. See `evidence/telegraph_unpaid_ask.json`.

## Live Aevum chain id

```bash
AEVUM_LIVE=1 .venv/bin/python -m pytest tests/integration/test_aevum_live.py -q
```

Observed on 2026-11-16: `1 passed`. `https://rpc-test.qday.info` returned `0xabe5` (44005). `paid` is false. See `evidence/aevum_chain.json`. An earlier call without a user agent received HTTP 403. No transaction was sent.

```bash
.venv/bin/python -m ruff check integrations/aevum tests/commerce/test_aevum.py tests/integration/test_aevum_live.py
.venv/bin/python -m pytest tests/commerce/test_aevum.py -q
```

Observed: ruff passed. `7 passed`. These tests use a scripted RPC.

## Live OpenMinion echo

```bash
CORTENSOR_LIVE=1 .venv/bin/python -m pytest tests/integration/test_cortensor_live.py -q
```

Observed on 2026-11-16: `1 passed` in about 8 seconds. SDK `openminion==0.1.20`, provider `echo`, selected SKU `HP-2`, quote `25.00`, `model_backed` false. See `evidence/cortensor_echo.json`. This is not a Cortensor model run. The package is installed in `.venv` only.

Unit tests: `tests/commerce/test_cortensor.py` — `4 passed`.

## Resource close and coverage

```bash
.venv/bin/python -W always::ResourceWarning -m pytest tests/commerce/test_coinmarketcap.py tests/commerce/test_terminal3.py tests/commerce/test_reactive.py tests/commerce/test_bch.py tests/commerce/test_telegraph.py tests/commerce/test_aevum.py -q
.venv/bin/python -m ruff check integrations tests/commerce/test_coinmarketcap.py tests/commerce/test_terminal3.py tests/commerce/test_reactive.py tests/commerce/test_bch.py tests/commerce/test_telegraph.py tests/commerce/test_aevum.py tests/integration/test_reactive_live.py tests/integration/test_bch_live.py web_dashboard_clean.py
.venv/bin/python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations --cov-fail-under=80 -q tests/commerce tests/security tests/test_config.py
```

Observed on 2026-11-16: ruff passed. The sponsor file run was `41 passed` and printed no unclosed-SQLite or unclosed-event-loop resource warning. The coverage command was `257 passed`, total coverage 80.51%. This is not a GitHub Actions result. The signer happy path is still untested because it needs a funded purchase.

## CoinMarketCap, Terminal 3, Reactive, and BCH

The 41 passing tests include 5 CoinMarketCap, 5 Terminal 3, 3 Reactive, and 4 BCH tests, plus the Telegraph and Aevum files. CoinMarketCap used a scripted transport. No `CMC_API_KEY` was present, and no price was fetched. Terminal 3 decisions set `sdk_called` false. Reactive results set `observed_testnet_hash` null. BCH results set `checkout_complete` false.

## Live Lasna chain id

```bash
REACTIVE_LIVE=1 .venv/bin/python -m pytest tests/integration/test_reactive_live.py -q
```

Observed on 2026-11-16: `1 passed`. `https://lasna-rpc.rnk.dev/` returned `0x512577` (5318007). No transaction was sent. See `evidence/reactive_lasna.json`.

## Live Bitcoin Cash chain tip

```bash
BCH_LIVE=1 .venv/bin/python -m pytest tests/integration/test_bch_live.py -q
```

Observed on 2026-11-16: `1 passed`. `https://api.blockchair.com/bitcoin-cash/stats` returned `best_block_height` 977651. The test did not request a transaction. `checkout_complete` is false. See `evidence/bch_chain.json`.

## Browser signup and balance recheck

On 2026-11-16 the public pages were opened and no form was submitted:

- `https://pro.coinmarketcap.com/signup/?plan=0` shows email, name, password, and plan. No account was created.
- Terminal 3's claim dialog offers Google sign-in or an email, plus name, industry, and role. No key was shown.
- `https://anna.partners/register` asks for an email verification code. No account was created.
- `https://chipnet.bch.ninja/` asks for a Chipnet address. No address was entered.
- Sepolia `eth_getBalance` for `0x8f262935A5Bc86e831Be3bf9055D8c99CC9b944D` returned `0x0` from `https://ethereum-sepolia-rpc.publicnode.com`. Base Sepolia returned `0x0` from `https://sepolia.base.org`. No transaction was sent.

## Offline storefront lifecycle

```bash
.venv/bin/python -m compileall -q .
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations --cov-report=term --ignore=tests/e2e -q
.venv/bin/python scripts/run_web.py --offline --port 5000
```

Observed on 2026-11-16: compileall passed, ruff passed, and pytest reported `287 passed, 8 skipped` at 81% coverage. pyright is not installed and was not added. `tests/e2e` was excluded because Playwright's Chromium binary is not installed. A secret scan for private-key blocks and AKIA-style tokens found no match outside ignored files. `.env` was not printed.

The browser then used `http://127.0.0.1:5000`:

- `/shop` listed eight catalog products. The assistant query "a compact desk lamp under $30" returned the lamp at 24.99 USD and the disclaimer "deterministic ranking, not AI". A second query, "mini whiteboard for desk notes", returned the whiteboard at 21.40 USD.
- A cart with one lamp at quantity 2 quoted 49.98 USD. A later cart with the plant and two lamps quoted 59.97 USD. After a restart, quote `51ec52bb-26a7-4545-8250-33f415f98bdb` still showed the plant and one lamp at 34.98 USD.
- "Check checkout" returned "PayPal sandbox is not configured on this server". No PayPal approval page opened and no order was created.
- `/orders/not-a-real-order` rendered "Order not found" and "No payment was recorded."
- At a 390px viewport, the shop and cart document scroll width stayed 390.

The first server start logged `table merchant_products already exists` and fell back to in-memory storage. That path was fixed before the restart that kept the quote.

## Not run

- A signed Telegraph retry.
- A PayPal buyer-approval page. Offline mode has empty PayPal credentials, so checkout is rejected before an order exists.
- PostgreSQL suite.
- An Aevum tUSD8 transfer. The faucet requires an existing mainnet balance, which was not used.
- A CoinMarketCap quote. `CMC_API_KEY` is unset.
- A Terminal 3 ADK handshake or `invoke()`.
- A Reactive compile, deployment, or callback transaction.
- A BCH payment lookup or broadcast.
- `anna-app`, because Node is v20.19.2 and `@anna-ai/cli` 0.1.64 requires Node 22 or newer.
- GitHub Actions for this uncommitted tree.

## Delivery checkpoint — 2026-11-20

- Baseline started at `76c0b1df9de90aa82ae2b2ecd383f45ab75cc574`, before the CMC source edits. `PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY='' FEATHERLESS_API_KEY='' python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations --cov-report=term -q`: 597 passed, 10 skipped, 84% overall; 16 warnings including unclosed SQLite connections. PostgreSQL was not configured. Browser or external scenarios skipped by environment are not considered verified.
- Compileall on `ai commerce paypal_checkout web core scripts tests`, `pip check`, `ruff check .`, and `pip_audit -r requirements.lock`: passed locally; audit reported no known vulnerabilities at execution time.
- A single read-only authenticated CMC v3 BTC ID 1 request using the worktree `.env` succeeded at 2026-11-20 17:42:10 UTC, source update 17:41:02 UTC. This records connectivity and validation only, not provider settlement, contest entitlement, or adoption. No secret or price is stored here.
- CMC quota regression tests first failed on the old implementation (five failures) and passed after the fix; focused `pytest tests/commerce/test_market_references.py tests/commerce/test_cmc_transport_security.py tests/commerce/test_coinmarketcap.py -q`: 45 passed. Tests are mocked.
- Independent review was requested, but the reviewer reported no filesystem or shell tools and performed no review. No remote CI run, public deployment, transaction, publication, or submission was performed.
- Candidate working-tree run after the CMC changes, same pytest command with `-rs`: **603 passed, 10 skipped, 84% overall coverage, 16 warnings**. Skips were five separately opted-in live sponsor probes and five PostgreSQL cases. Checkout-service coverage was about 72%; the 85% critical-path goal is not met uniformly. The run is against uncommitted code based on `76c0b1d`, not a final release commit.
- A separately created PostgreSQL 17 instance with a private Unix socket and UTF-8 database ran `tests/integration/test_payment_postgres.py tests/commerce/test_evidence_ledger.py`: **29 passed**, including the five PostgreSQL cases omitted above. The first attempt used SQL-ASCII and failed driver initialization with four errors; a new UTF-8 cluster resolved the environment issue. Both clusters were stopped and removed. No production database was used.

## 2026-11-21 webhook hardening

Before the fix, the new invalid-webhook-identity test reported 7 failures and 1 pass: malformed JSON values caused 500s and malformed or oversized identifiers reached verification after coercion or truncation. After the fix, `PYTHON_DOTENV_DISABLED=1 python -m pytest tests/security/test_web_security.py tests/commerce/test_checkout_service.py tests/commerce/test_market_references.py tests/commerce/test_cmc_transport_security.py -q` passed **93 tests** with one deprecation warning. Ruff and `git diff --check` passed. PayPal verification was mocked; this is not genuine signed webhook evidence. Working tree is based on `76c0b1d`, with the prior CMC change and this additional fix uncommitted. An independent reviewer reported that filesystem tools were unavailable and did not review source.

Full working-tree rerun on 2026-11-21, including the webhook and prior CMC edits: `PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY='' FEATHERLESS_API_KEY='' python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations --cov-report=term -q -rs` returned **611 passed, 10 skipped, 16 warnings, 85% rounded total coverage**. Five skips required separately opted-in sponsor probes and five required PostgreSQL configuration. Checkout-service coverage was 72%; web commerce routes 70%. The local test run used no real PayPal webhook, sponsor payment or production database. Compileall, Ruff and `git diff --check` passed. Exact candidate remote CI and independent financial review remain outstanding.

## 2026-11-21 Telegraph live unpaid probe and response attribution

On branch `hackathon-mania`, working tree based on `1f65a9f`, the former live test was corrected to call discovery and issue an explicitly unsigned ask directly: `PYTHON_DOTENV_DISABLED=1 TELEGRAPH_LIVE=1 python -m pytest tests/integration/test_telegraph_live.py -q -rs` returned **1 passed**. It contacted the public development node, found `CRYPTO_PRICE_USD`, and received HTTP 402 with a parsed Sepolia option. No signer or wallet was used and no payment occurred. This result does not establish receipt authenticity, settlement, buyer approval, or submission completion.

New scripted tests exposed seven provider/response correlation failures and then two malformed-signal-hash failures before correction. After correction, `pytest tests/commerce/test_telegraph.py tests/commerce/test_telegraph_security.py tests/commerce/test_telegraph_ledger.py tests/commerce/test_telegraph_chain_evidence.py -q` returned **89 passed**. These tests use simulated provider and verifier responses. A prior full-suite run was interrupted after source edits, so its partial results are not candidate validation. Independent review was requested, but the agent lacked filesystem access and performed no review.

Full candidate working-tree run after the Telegraph source and test changes: `PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY='' FEATHERLESS_API_KEY='' python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations --cov-report=term -q -rs` returned **620 passed, 10 skipped, 16 warnings, 85% rounded overall coverage**. Five skips were opt-in live sponsor probes and five required PostgreSQL; the unsigned Telegraph probe was run separately as recorded above. No signed payment, genuine paid response, or production verification was performed. This run predates only documentation edits. Independent review is still missing.

## Anjoman read-only balance preparation — 2026-11-21

On a working tree based on `85122b9`, `python -m pytest tests/commerce/test_anjoman_balance.py tests/commerce/test_telegraph.py tests/commerce/test_telegraph_security.py tests/commerce/test_telegraph_ledger.py tests/commerce/test_telegraph_chain_evidence.py -q` reported **105 passed**. These are mocked tests. Compilation, Ruff and `git diff --check` passed. Running `python scripts/check_anjoman_balance.py` with no configured Anjoman key failed closed with the generic missing-key message; no authenticated external call, paid request or transaction was performed. Independent reviewer reported no filesystem tools and did not review the change.

## Anjoman authenticated read-only check — 2026-11-21

At approximately 03:22 UTC, using the user-configured `TELEGRAPH_API_KEY` from
the ignored `.env` in the main checkout, `AnjomanBalanceClient.get_balance()`
returned effective balance 1 USDC, escrow balance 1 USDC and agent debt 0 USDC.
The client and executable code were from `09e5bce2b5cf85631b8a931c136a67eebfeb8823`
on `hackathon-mania`. This was a read-only request to the documented account balance
endpoint: no paid ask, signature, purchase or transaction occurred. The key was
not copied into the worktree or printed. The displayed account network and token
are user-reported; the balance endpoint response does not independently establish
network, token contract, or ownership. API-key access does not imply competition
eligibility or authenticated receipt verification.

## Telegraph Sepolia read-only diagnostics — 2026-11-21

On the working tree based on `d953ac1`, an operator-approved read-only check
queried the [documented public Sepolia RPC](https://anjoman.ai/docs/protocol/addresses-and-params).
The RPC returned chain ID 11155111, nonempty code for the documented Diamond,
and the Diamond's `usdcToken()` returned the documented Sepolia test token. The
new `python scripts/check_telegraph_testnet.py` reproduced those checks without
credentials or signing. This relies on the selected RPC and does not prove the
API-key account, escrow balance or any payment belongs to this chain.

A separate unauthenticated read of the development node's documented account
ledger endpoint, using the public smart-wallet address supplied by the user,
returned `available=0`, `balance=0`, and `credited=0`. A fresh authenticated
read-only Anjoman API balance check returned effective and escrow balance 1 USDC,
debt 0. These observations are not reconciled; no transfer, withdrawal, signed
message or paid request occurred. The endpoint returned other fields not retained
here. The user was asked to obtain the provider's clarification on the discrepancy.
The official docs say that the prior Diamond is retired and that balances do not
carry over; do not assume that this explains the observed discrepancy.

`pytest tests/commerce/test_telegraph_network.py tests/commerce/test_anjoman_balance.py tests/commerce/test_telegraph.py tests/commerce/test_telegraph_security.py tests/commerce/test_telegraph_ledger.py tests/commerce/test_telegraph_chain_evidence.py -q` returned **113 passed**. Those tests use doubles. Compilation, Ruff and `git diff --check` passed. An attempted independent reviewer had no filesystem or web access and did not review code.

Anjoman `/agent/chat` request preparation was added separately: it accepts only
supported reference assets and decimal limits up to 0.05 USDC and produces the
[documented request fields](https://anjoman.ai/docs/using/api-keys), including
`maxSpendUsd`. The function performs no HTTP, authorization, settlement or receipt
verification. `pytest tests/commerce/test_anjoman_chat_request.py tests/commerce/test_telegraph_network.py tests/commerce/test_anjoman_balance.py tests/commerce/test_telegraph.py tests/commerce/test_telegraph_security.py tests/commerce/test_telegraph_ledger.py tests/commerce/test_telegraph_chain_evidence.py -q` returned **133 passed** with mock/deterministic data; compilation, Ruff and diff checks passed. Independent reviewer reported no filesystem access and did not review it.

## Anjoman payment method — 2026-11-21

An authenticated read-only `GET https://backend.telegraphprotocol.com/agent/payment-methods`
returned HTTP 200 with one listed method, `escrow`. No key or full response was
recorded. No network or token contract was included in the observed fields. This
is account-access evidence only, not a purchase, settlement, or account-to-chain
attestation. The user separately confirms the supplied public address is the smart
wallet and reports a zero wallet balance with 1 USDC in account escrow.

## Anjoman escrow reservation, 2026-11-21

Working tree based on `5e0234e`: system Python focused suite across escrow, request builder and Telegraph tests: **144 passed**, one pytest configuration warning. Focused Ruff using `/home/watcher/work/DealPilotAI/.venv/bin/python -m ruff check integrations/telegraph/escrow_ledger.py tests/commerce/test_anjoman_escrow_ledger.py` passed; compileall passed. All escrow reservation tests are deterministic and make no external requests. This does not establish actual authorization, provider payment, account network, receipt authenticity, or production readiness. An independent review has not been completed.

Full current working-tree run with `PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY='' FEATHERLESS_API_KEY='' /home/watcher/work/DealPilotAI/.venv/bin/python -m pytest -q`: **675 passed, 10 skipped, 6 warnings**, including configured browser tests, in 131.91 seconds. Full repository Ruff passed. Skipped tests and live provider payments are not verified by this run. This is local evidence, not CI or an independent security review.

## Account job lookup, 2026-11-21

Working tree based on `e627b0d`: focused Anjoman job, escrow ledger, balance and request-builder tests: **67 passed** with mocked provider responses; focused Ruff passed. No live job lookup, paid call, receipt verification or independent review was performed.

Expanded deterministic Telegraph regression including the new job client: **164 passed**; repository-wide Ruff and Telegraph compilation passed. No genuine job or paid response was tested.

## BCH CashAddr validation, 2026-11-21

On a working tree based on `393a119`, four new negative cases failed against
the original prefix/alphabet-only validation. After implementation, `python -m
pytest -q tests/commerce/test_bch.py tests/commerce/test_aevum.py
tests/commerce/test_anjoman_escrow_ledger.py tests/commerce/test_anjoman_jobs.py`
using the project virtual environment returned **50 passed**. Whole-repository
Ruff, focused compilation and `git diff --check` passed. Test vectors include
the [CashAddr specification](https://github.com/bitcoincashorg/bitcoincash.org/blob/master/spec/cashaddr.md)
and [BCH encoding documentation](https://documentation.cash/protocol/blockchain/encoding/cashaddr.html).
No live payment, independent security review or trusted-chain verification
was performed.

## QDay invoice canonical recheck, 2026-11-21

Working tree based on `70ba161`: three new recheck tests initially failed
because the method was absent. After implementation, `PYTHON_DOTENV_DISABLED=1
/home/watcher/work/DealPilotAI/.venv/bin/python -m pytest -q
tests/commerce/test_aevum_bound_invoices.py tests/commerce/test_aevum.py`
returned **80 passed** using simulated RPC results. Full Ruff and focused
compilation passed. No genuine Aevum payment or independent review was performed.

## Telegraph dispatch payload binding, 2026-11-21

Working tree based on `44d30da`: the payload-binding regression initially failed
because dispatch did not accept or check the payload. After implementation,
the escrow, request builder, job lookup, Telegraph ledger and QDay bound invoice
test files returned **133 passed**. Whole-repository Ruff passed. Tests use no
live payment or settlement. Independent review is still required.

## Experimental Anjoman transport, 2026-11-21

Working tree based on `d935b77`: focused Telegraph, QDay and BCH tests returned
**214 passed**. Responses and POST transport were mocked; no provider request or
wallet transaction occurred. Repository-wide Ruff, Telegraph compilation and
`git diff --check` passed. Not an independent review or evidence of settlement.

## Reactive callback receipt verification, 2026-11-24

Working tree based on `1966ba5`: full local suite with `PYTHON_DOTENV_DISABLED=1
DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY='' FEATHERLESS_API_KEY=''` and the
project virtualenv: **727 passed, 10 skipped, 6 warnings** in 137.03 seconds,
including configured browser tests. Full Ruff, targeted compileall and diff
checks passed. Tests of the callback use RPC doubles; no deployed contract,
network callback or financial operation was observed.

An independent source review identified the reorganization race and untrusted
deployment configuration. The first was repaired and re-reviewed; deployment
pinning, L1 finality and full-loop correlation remain open. The reviewer could
not recompute the ABI topic; the coordinator independently compared local
ethers `id()` with `eth_utils.keccak()` and observed matching topic
`0xbf700e8aecbb18ffe62b520c3fb5a3f03e0b2e55131f8b0606c93974a0d957e7`.
No actual sponsor execution or independent provider receipt was tested.

## Reactive advice bridge, 2026-11-24

Working tree based on `5f54de5`: focused Reactive, Cortensor, Telegraph and
QDay regression returned **162 passed** with mock/injected RPC and model
responses. Full repository Ruff and targeted compileall passed. Independent
review identified a title prompt-injection concern and missing product context;
regression tests cover title isolation and refusal when the event product is
absent from the first eight candidates and from the actual model context after a changed second search. Versioned end-to-end catalog consistency remains open.
No genuine model invocation, deployed contract or sponsor payment occurred.

Full local working-tree run after the advisor and AI context changes, with
`PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY=''
FEATHERLESS_API_KEY='' /home/watcher/work/DealPilotAI/.venv/bin/python -m pytest -q`:
**733 passed, 10 skipped, 6 warnings** in 102.27 seconds, including configured
browser tests. This is not final-candidate CI, a genuine model call or live chain
evidence. The independent reviewer rechecked the model-context guard and noted
that deterministic fallback may omit the target product and must remain labeled.

## Telegraph shared identifier reservation cap, 2026-11-24

Working tree based on `bb00fbd`: two new multiple-grant tests initially failed.
After the shared cap was added, an existing expiry test exposed the intentional
new cumulative hold behavior; its second reservation was reduced so it still
tests expiry without exceeding the shared cap. An independent reviewer identified
pre-existing over-cap reservations; a dispatch-time check and regression were
added. The focused Telegraph, Reactive and QDay suite returned **131 passed**;
full Ruff and Telegraph compilation passed. Tests use no provider transport.
Exact identifier and single SQLite database only; no authenticated account/key
binding, renewable spend allowance or settlement evidence is established.

## Escrow cancellation and Reactive replay journal

Working tree based on `e321b32`: focused Reactive, Telegraph and QDay
regression: **158 passed** using mock or deterministic data. Full repository
Ruff, targeted compilation and diff checks passed. Independent source review
found no additional material defect within the local primitive scope after
negative tests and numeric bounds were added. Neither workflow is wired to an
authenticated worker or verified provider, and no testnet transaction or model
call was performed. The earlier full suite was run before these changes.

## QDay transfer association safeguards, 2026-11-24

Working tree based on `7c0d83a`: a new overlapping-invoice regression first
failed because an ordinary matching ERC-20 transfer was called paid. Following
the fix, the focused Aevum, Telegraph and Reactive suite returned **140 passed**
using deterministic fixtures and RPC doubles. Full Ruff, Aevum compilation and
`git diff --check` passed. Independent source review identified and verified
repairs for legacy transaction-binding reset and historical paid-state exposure.
Raw historical database records are preserved; old binaries and direct database
access do not apply the projection. The legacy and bound stores do not share a
replay namespace. No real Aevum transfer, wallet approval, or invoice-specific
on-chain verification was performed.

Full regression on the same code changes, before the checkpoint commit:
`PYTHON_DOTENV_DISABLED=1 DEMO_MODE=true AI_PROVIDER='' OPENAI_API_KEY=''
FEATHERLESS_API_KEY='' /home/watcher/work/DealPilotAI/.venv/bin/python -m pytest -q`
returned **753 passed, 10 skipped, 6 warnings in 93.01 seconds**. This is local
working-tree evidence, not exact-commit CI or a real payment.

## Firebase staging preparation, 2026-11-26

Working tree based on `c72a065`: four new staging guard cases initially failed;
a guard was added, then `PYTHON_DOTENV_DISABLED=1 python -m pytest -q
tests/security/test_staging_entrypoint.py tests/security/test_web_security.py
tests/commerce/test_web_routes.py` returned **45 passed, 3 warnings**. Ruff on
the changed Python files, JSON parsing, and `git diff --check` passed. Tests
mock application construction for the guard; they do not establish a running
cloud service. Firebase reports the newly created project's billing disabled.

Local container build `podman build -f deployment/Dockerfile -t
dealpilotai-staging-local .` succeeded with image ID beginning `595a70194638`.
A container inspection reported no `/app/.env` or `/app/commerce.db` and UID
10001. Importing the staging entrypoint with `DEMO_MODE=true` exited with the
expected guard error. This is a local image from the working tree; it was not
uploaded, is not an exhaustive secret scan, and was not tested with PostgreSQL.

## Isolated PostgreSQL staging smoke test — 2026-11-26

Image built from an allowlisted Git-tracked snapshot at `4bd4496` (no local
`.env`, database, documentation, or test artifacts) was run against a disposable
local PostgreSQL 17 container. Observed `/api/health` 200, `/shop` 200,
`/api/users` 403, `/api/ready` 503, and independently queried the database to
confirm the `merchant_products` migration table existed. Readiness is expected
to fail without PayPal credentials. The first attempts used an incorrect Podman
port command and wrong health path; another attempted to infer storage readiness
from an INFO log that was not emitted. The corrected test checks the database
schema directly. These observations are local, not external payment evidence.
The tested image was uploaded to the project's private Artifact Registry.

## Firebase staging deployment — 2026-11-26

Application source `4bd4496`, Cloud Run revision
`dealpilotai-staging-00001-kbv`, image digest
`sha256:5faac2c764df4c2e54a8d3e98f6d7f97dcd2c0bbb7d7d7ea645befa5e714fc1e`;
Hosting version `7501b57b1e283662`. Real HTTPS checks through Firebase Hosting:
`/`, `/shop`, `/api/health` 200; `/api/users` 403; `/api/ready` 503 with
`commerce_storage=true` and `paypal_credentials_present=false`. Playwright
headless Chromium loaded `/shop` at 1280px and 390px with status 200 and the
expected store title. The first browser attempt used system Python and failed
with `ModuleNotFoundError: playwright`; rerunning in the repository's virtual
environment passed. These checks do not prove payment, sponsor behavior,
submission eligibility, full browser flows, or production security.

## Assistant and storefront repair — 2026-11-26

Live staging before this change returned catalog suggestions with `fallback=true`
and `provider=deterministic-fallback`. A new aggregate-provider-limit regression
initially failed (21 calls across 21 actors); after the repair the provider is
limited to 20 calls per process token bucket per minute. This limit resets on
restart and is not a spending guarantee. A provider output limit regression
verified `max_tokens=768`. Focused AI, web and popup checks returned 64 passed,
14 deselected; the two new provider-limit tests separately returned 2 passed.
Popup browser tests covered desktop and mobile; results use fake or deterministic
providers. A separate user-authorized real Featherless request with model
`Qwen/Qwen3-8B` produced one catalog-grounded result with `fallback=false`; the
configured 27B model returned BadRequestError. These calls are not payment or
hackathon submission evidence. Full Ruff, JS syntax and diff checks passed.

## Live assistant deployment — 2026-11-26

Application commit `bf34860`, Cloud Run revision `dealpilotai-staging-00002-86n`,
image digest `sha256:107a1f56735f0c1c79bb4811dfc709959eeea1e3e1c136011578912d67db50e5`.
After the final code change, focused pytest returned **65 passed, 14 deselected,
2 warnings**. The committed image passed an isolated PostgreSQL smoke check:
health and shop 200, protected users 403, readiness 503, schema present. In a
real Playwright session against the Firebase URL, the popup opened on 1280px and
390px viewports and closed with Escape. One user-authorized provider request
returned HTTP 200, `provider=featherless`, `fallback=false`, one grounded item.
This is model-inference evidence only, not evidence of a payment or sponsor
settlement. Configuration inspection showed one max instance, no retries, no
PayPal credentials, and both CMC and Telegraph disabled. On the domain, Google
reported ownership active and certificate validating; an HTTPS client still
reported a certificate verification failure at the time of this check.

## Merchant workspace and domain checkpoint — 2026-11-26

On working tree based on `cb84e13`, isolated focused pytest across merchant
catalog, identity routes, browser account flows and web routes returned 42 passed
and two datetime deprecation warnings. Browser tests exercise product creation,
escaped product names, stock changes and logout. These are local tests with test
accounts; merchant accounts are disabled on staging. Ruff, JavaScript syntax and
`git diff --check` passed. A separate real mobile browser request against
`https://ifdeal.tech/shop` returned HTTP 200, Featherless `fallback=false` and
one grounded result; HTTPS certificate verification succeeded. This is model
inference evidence only, not evidence of settlement.

## Custom-domain deployed verification — 2026-11-26

App commit `fc13fb6` deployed as Cloud Run revision
`dealpilotai-staging-00003-jvz` with image digest
`sha256:35d202255f1f47e14483717d7f7b23f07dec7fe55f3b5c5335e1fed4efa432df`.
HTTPS returned certificate verification 0; `/shop`, `/platform`, and
`/api/health` returned 200, `/api/users` 403 and `/api/ready` 503. A real
mobile Playwright session showed the platform page and assistant popup; one
user-authorized inference returned HTTP 200, Featherless, `fallback=false` and
one item. Escape closed the dialog, with zero page errors. Cloud Run reports one
maximum instance, merchant accounts, CMC and Telegraph disabled, and no PayPal
client credentials. Evidence does not demonstrate payment settlement or
production readiness.

## Frontend synchronization audit — 2026-11-26

The new Playwright regression first failed because popup selection left the
inline control stale. After the fix, the selected storefront and owner browser
suite returned 19 passed. The non-browser suite returned 748 passed, 10 skipped
and six datetime deprecation warnings. Compilation, Ruff, `pip check`, JS
syntax and diff checks passed. Tests used isolated test fixtures; no payment or
sponsor settlement occurred. Dependency audit results are recorded separately.

The locked dependency audit `python -m pip_audit -r requirements.lock` returned
no known vulnerabilities. Application commit `5af4f56` was deployed as Cloud
Run revision `dealpilotai-staging-00004-699`, image digest
`sha256:7d91de8b001a48938482e65de9a681c79c774ae9cb690a1d74fa9f6f242a725b`.
A mobile Playwright request on `https://ifdeal.tech/shop` returned HTTP 200 with
`provider=featherless`, `fallback=false` and one item; Escape closed the popup
and no browser page errors were observed. `/platform` returned 200 with valid
TLS, and `/api/users` returned 403. This is a model-inference test, not payment
or sponsor evidence. Selection synchronization was tested with local fake
recommendations because public staging checkout remains disabled.

## Invitation registration — 2026-11-26

The invitation-to-sign-in browser test failed first because the owner invitation
form did not exist (test checkpoint `43b0270`). After implementation, the
merchant accounts, identity routes, account browser and web-security tests
returned 58 passed and one datetime deprecation warning. Checks cover CSRF,
one-use replay, in-process throttling, protected sessions and a separate
browser's registration and login. No email delivery, independent security review,
public account rollout or shopper account was verified. Ruff, JS syntax,
compileall and diff checks passed.

## Shopper identity and session boundary — 2026-11-26

ECC TDD checkpoints: `4ee635d` and `6b8d656` recorded tests that failed on the
missing modules; `c1dd8bd` and `96dd20f` added the implementations. Running
`python -m pytest -q tests/commerce/test_shopper_identity.py
 tests/commerce/test_firebase_shopper_session.py --cov=commerce.shopper_identity
 --cov=commerce.firebase_shopper_session --cov-report=term-missing` returned
20 passed, 95% combined statement coverage (98% mapping, 92% session adapter).
Firebase SDK calls were test doubles, not real provider verification. Ruff and
compileall passed. SQLite was used; PostgreSQL, browser, real email and
revocation at Firebase remain untested.

## Shopper account investigation — 2026-11-27

On branch `hackathon-mania` based on `900a31f`, the existing untracked shopper
session route and SDK-double tests returned 22 passed in a fresh Python 3.13
environment with Firebase Admin 7.8.0 and the pinned dependencies. `pip check`
reported no broken requirements. The real Admin SDK initialized with an
explicit Firebase project and an invalid-token request failed closed; no real
provider login was verified. A local disposable PostgreSQL 17 container using a
database named `dealpilot_test` ran the new shopper identity concurrency and
restart test: 1 passed. The container was removed. No production database was
used. Account routes remain unregistered and public accounts disabled.

## Account and consolidation verification — 2026-11-27

The prior locked dependency audit returned no known vulnerabilities. The
relocated checkout passed 80 focused merchant, shopper and web-security tests
with one datetime warning. Guest-order grant tests first failed on the missing
module at checkpoint `79993a2`; the implementation passed four SQLite tests.
Shopper identity and competing guest-order claim tests passed on a disposable
PostgreSQL 17 `dealpilot_test` database (2 passed). The first PostgreSQL attempt
failed during initialization because `pg_isready` briefly succeeded before a
server restart; a new disposable container was tested only after repeated real
authenticated connections succeeded. The container was removed. Combined
shopper/claim tests passed 26. No real Firebase user or email was tested. The
services and routes remain unregistered in the deployed application.

The consolidated primary checkout retained its original `.env`; its configured
SQLite file did not exist. The archived recovered `commerce.db` passed SQLite
`PRAGMA integrity_check` and was restored using an exclusive-create operation.
A second integrity check passed. Account tests used disposable databases rather
than the restored database.

## Shopper UI and claims — 2026-11-27

TDD checkpoints `4b2a1dd`, `14d307c`, `ff5400c` and `35f0c26` recorded
failing tests; subsequent commits implemented server-derived claim identities,
claimed-order reads without reconciliation, a gated account UI and an isolated
Firebase Admin runtime. Browser coverage exercises email verification, resend,
login, local logout and recovery with SDK doubles. A read-only Identity Platform
configuration lookup returned HTTP 403; email/password and domain configuration
were not verified. A live mobile assistant request at `https://ifdeal.tech/shop`
returned HTTP 200, Featherless, `fallback=false`, one catalog item, and zero page
errors. This is inference evidence only, not account or payment evidence.

The 2026-11-27 focused shopper, merchant, web and browser/security suite returned
82 passed, three datetime deprecation warnings. Ruff, JavaScript syntax and diff
checks passed. The Identity Toolkit API was enabled in the existing Firebase
project after its prior disabled-service response. The subsequent project-scoped
configuration GET returned 404; real Firebase registration and email delivery
remain unverified and public account routes are not enabled.

Deployed app commit `1675a46` as Cloud Run revision
`dealpilotai-staging-00005-gg9`, image digest
`sha256:6bd18e47e5beaf48973c274b5449246e18de0274cf2709208216e7631a770629`.
The built image imported Firebase Admin and shopper modules successfully. A live
mobile browser observed shop HTTP 200, one Featherless result with
`fallback=false`, zero page errors and shopper account HTTP 404 (feature not
registered). The service retains one maximum instance with merchant accounts,
CMC and Telegraph disabled. This proves neither provider registration nor
payment settlement.

## Firebase local wiring — 2026-11-27

The authenticated project configuration read returned HTTP 200 and confirmed
email/password enabled and `ifdeal.tech` authorized; no account credentials or
verification codes were read. The new wiring tests failed before implementation
and then passed. The focused account, commerce, browser and security suite
returned 85 passed, three datetime deprecation warnings. Ruff, compileall and
`git diff --check` passed. The browser account test uses provider doubles; no
real signup, email delivery, recovery or revocation has been exercised.

## Real shopper registration diagnostic — 2026-11-27

The user reported a missing verification email. A read-only Firebase Admin lookup
confirmed no account existed for the supplied email; no password or verification
code was recorded. ADC initially lacked a quota project and the lookup failed
with permission denied; after setting the existing Firebase project as the ADC
quota project, the lookup succeeded. A browser diagnostic intercepted the
provider request using test-only input; it confirmed the UI reached Firebase but
could not determine the original signup failure. The signup page now reports
network and policy failures more clearly, shows an SDK-loading state, and asks for
at least 12 password characters. The focused browser and route suite passed 10
tests. A user-led registration, verification and sign-in remain pending.

## Real Firebase registration — 2026-11-27

At the user's explicit request, a local browser submitted one real Firebase
email/password registration using an ephemeral generated password. The UI
reported account creation and a verification-email request. An independent
Firebase Admin lookup confirmed the account exists and is not yet email
verified. Actual email delivery, verification and server-side sign-in are pending
user action. The generated password was not stored or logged; the user must set
a new password through the recovery flow before signing in. No payment was made.

The user reported that the Firebase verification link failed. An independent
Firebase Admin lookup immediately afterward reported that the real test account
exists, is enabled and has `email_verified=true`. The project configuration has
no custom verification action URL, and its default Firebase action endpoint
returned HTTP 200 without an action code; this does not establish why the user
saw a failure. Password recovery and actual account sign-in are pending. No
verification link, code, password or account identifier was recorded.

The user reports successful password recovery and sign-in in the local shopper
page on 2026-11-27. A separate Firebase Admin lookup confirmed that the account
is enabled and email verified. The user-reported browser result is not yet an
independently observed server-session or order-claim test. No password, account
identifier, recovery link or code was recorded. Public shopper accounts remain
disabled pending release gates.

On 2026-11-27 the user reported `authenticated: false` on the local shopper
session endpoint. The root cause has not been established. The server process
predated the ADC quota-project correction, so a restart was requested. A TDD
regression confirmed that provider failures log only their exception category,
not tokens or exception messages; shopper session, claim and browser checks
returned 21 passed. No successful real server session is claimed yet.

2026-11-27: `/tmp/dealpilot-account-check-venv/bin/python -m pytest -q
tests/e2e/test_shopper_account_ui.py tests/commerce/test_shopper_session_routes.py
tests/commerce/test_firebase_shopper_session.py` returned 19 passed. Browser
tests use SDK doubles; they demonstrate that a rejected session confirmation
does not display a false success message and that the sign-out button is hidden.
This is not evidence of a successful real Firebase session. A fresh local demo
on port 5056 awaits the user's sign-in and session check.

2026-11-27: On source commit `4eb0ccf`, the staging cookie regression plus
shopper route and browser checks passed (14 tests). The broader command
`/tmp/dealpilot-account-check-venv/bin/python -m pytest -q tests/security
tests/commerce` returned 757 passed, 1 skipped, and 3 datetime deprecation
warnings. Ruff passed for the changed staging source and regression test. These
results do not verify a real shopper account or payment.

The image from `4eb0ccf` was built by Cloud Build
`4d2ac926-58a3-49ed-acee-d37126de69ac` and deployed as staging revision
`dealpilotai-staging-00006-tej`. Candidate health and shop returned 200, two
CSRF requests retained the same token, and a real Featherless call returned
200 with `fallback=false` and zero items. After promotion, `ifdeal.tech`
returned health 200 and retained the CSRF token using `__session`. A mobile
Chromium test of the assistant popup returned 200 from Featherless with no page
errors, but zero catalog items. No payment or real account test was performed.
The live catalog endpoint also returned HTTP 200 with an empty list.

## Platform checkpoint — 2026-11-27

Environment: isolated Python 3.13 environment at
`/tmp/dealpilot-account-check-venv`; local disposable PostgreSQL 17 container,
loopback port 35327, database `dealpilot_test`. No hosted data was used by tests.

- Compilation and repository Ruff checks passed; pip reported no broken
  requirements; `pip_audit -r requirements.lock` found no known vulnerabilities.
- Full coverage run initially returned 843 passed, 6 skipped and one failed
  PostgreSQL competing-order-claim test. Investigation found that psycopg returned
  `rowcount=-1` for a successful INSERT SELECT. Claims now verify INSERT RETURNING
  instead. The focused PostgreSQL/claim/browser rerun passed 10 tests.
- The following full coverage run returned **845 passed, 6 skipped, 24 warnings**
  and **86%** aggregate line coverage across ai, commerce, paypal_checkout, web
  and integrations. Warnings include existing unclosed SQLite connections and
  datetime deprecations; they remain review items, not suppressed successes.
- The latest service-aware AI prompt and grounding checks passed with their
  focused regression suite: 51 passed. A final exact-candidate run is still
  required before release.
- Local browser tests exercised service requests, community posting and private
  shopper/merchant support at mobile width. They use identity/provider doubles
  and synthetic test data, not real registrations, customers or payments.
- SQLite and actual local PostgreSQL migration repeat/concurrency checks passed;
  existing merchant records were retained and altered migration checksums rejected.

One real Featherless request against an isolated synthetic database catalog
initially fell back after JSONDecodeError. After the documented Qwen
`chat_template_kwargs.enable_thinking=false` request option was added, the
bounded rerun through `scripts/platform_ai_smoke.py --live --env-file .env`
returned `verified=true`, `fallback=false`, model `Qwen/Qwen3.8-27B`, expected SKU
`TEST-LAMP` and exact price `12.50 USD`. The default provider endpoint was used,
automatic retries were zero and output remained capped at 768 tokens. No live
inventory or production records were created. Source reference:
[Featherless chat template options](https://featherless.ai/docs/chat-template-kwargs).

The new real Firebase shared-session browser check is pending at local port
5057. No new public account activation, cloud schema upgrade, sponsor payment,
production release or hackathon submission is claimed by this checkpoint.

## Final local platform suite and browser inspection — 2026-11-27

Source `0327938` passed **851 tests, 6 skipped, 24 warnings**, with **85.95%**
line coverage (86% rounded), against a fresh disposable PostgreSQL 17 database.
The command used the five coverage packages above and included browser tests.
The skipped opt-in cases are not sponsor or real-account evidence. Machine-readable
summary: `evidence/platform_verification_2026-11-27.json`.

A separate real Chromium request loaded the local account page and both Firebase
13.4.0 modules with HTTP 200, no failed requests or page errors, a stable CSRF
token and one `__session` cookie. The fresh browser was unauthenticated (401);
this does not verify the user's actual sign-in or new Firebase server session.
The available browser automation cannot attach to the user's existing IDE browser.

A subsequent shared admission cap limits new browser-session creation to 120 per
minute across workers. Existing sessions remain usable. Its focused regression
suite returned **11 passed**; Ruff and diff checks passed. That later source
change was not included in the full-suite revision above. The original chat ZIP
was removed only after checksum validation; no archive source was copied.

## OpenMinion adapter repair — 2026-11-27

The optional SDK was absent from the platform environment. Installed the official
OpenMinion 0.1.22 wheel under existing core constraints; pip check passed. Its
wheel SHA-256 was `5f3ec671b74febf07818350aadcd4bfbf4c54d0706fcbfba6572605781683f4b`.
`requirements-cortensor.txt` pins the resolved optional runtime dependencies.

Ten regression cases initially failed: invalid query/budget handling and the
missing explicit READ_ONLY/idempotent tool declaration. They pass after repair.
The actual SDK with a local HTTP provider double exposed an SDK-added
`openminion: ` presentation prefix. Removing exactly that known envelope fixes
strict downstream JSON parsing; prose, duplicate fields and unknown SKUs remain
subject to the original validator. Custom profile names are not normalized.
The local SDK test also observed five provider requests despite two loop steps.
The smoke script now uses a loopback transport guard capped at six upstream
requests, each at most 1024 output tokens, and one attempt per SDK provider step.
The real key remains outside the child runtime. These are request/token bounds,
not a dollar spending cap.

Two earlier real SDK attempts executed the catalog tool but failed the model
output check; the second non-thinking prompt change did not resolve it. They
are failures, not completed model-backed workflow evidence. After the envelope
and transport fixes, **62 focused tests passed**, including the actual optional
SDK with a local provider double and negative guard tests. A further real run
is pending on the repaired source. No production inventory was written.

The repaired real OpenMinion run on `849b1aa` returned **verified=false**,
`model_backed=false`, a recorded catalog tool call and four upstream requests
under the hard six-request cap. Its 190-character final output was non-JSON.
The exact result is preserved in `evidence/cortensor_model_2026-11-27.json`.
This remains an engineering failure, not a missing-provider-key blocker or
a completed sponsor workflow. Further unchanged paid retries were stopped.
See CORTENSOR_RUNTIME.md for the next diagnostic step.

The optional pinned runtime vulnerability audit also found no known
vulnerabilities. A current-secret-value scan against tracked working files
found no matching ignored configuration secrets; full Git history was not
scanned in this checkpoint and historical revocation remains open.

## Exact committed-source regression and startup repair

Source `849b1aa` passed **871 tests, 6 skipped, 26 warnings**, with **86.21%**
coverage. This includes disposable PostgreSQL, browser journeys, actual optional
OpenMinion SDK with a local HTTP provider double, and guard tests. It does not
include a completed real OpenMinion model selection.

A subsequent ECC security pass found that `create_app` caught and ignored a
failure from `apply_security`. A regression test first failed with DID NOT
RAISE while the application continued after logging the security failure.
Startup now propagates that failure before routes/background work can run.
The focused security/staging/session/platform rerun passed **37 tests**, with
one existing datetime deprecation warning; repository Ruff passed.

## Rejected no-traffic candidate — fixture catalog, 2026-11-27

Source `8dbd9cf` passed 872 tests, six skipped, with 86.19% coverage and built
a clean allowlisted image. It was deployed as revision
`dealpilotai-staging-00008-jeq` with zero public traffic. Mobile Chromium
returned an actual Featherless response with four recommendations: investigation
showed the non-demo legacy path had loaded repository JSON fixtures. This is
not legitimate merchant inventory or useful real-merchant evidence. The candidate
was rejected and its review URL tag removed; the prior public revision retained
100% traffic. No payment or submission was performed.

The source also called legacy inventory upsert during catalog initialization.
That path may have overwritten/inserted legacy fixture inventory in the shared
staging database; its previous values were not captured. Do not claim that no
database writes occurred. Existing records have not been silently removed.
Legacy inventory needs an operator audit before pilot checkout; it is not an
authoritative published tenant catalog.

Regression tests now reject fixture loading or seeding outside explicit offline
mode, preserve existing legacy stock/version, and reject empty-catalog inference
without consuming model quota. The approved platform continues to use its live
tenant catalog. The first regression failed before the source correction; the
focused affected suite passed (25 tests), and Ruff passed. A replacement candidate
must pass full verification before promotion.

The service-wide Cloud Run maximum was three while the revision maximum was one.
The service-wide maximum was corrected to one, matching the approved staging
limit. This remains a capacity limit, not a hard dollar spending cap.

## Final corrected staging verification — 2026-11-27

Application source `9f30473`: **874 passed, 6 skipped, 26 warnings**, **86.13%**
coverage under Python 3.13.5. The prior `3e2d970` run had one historical-order
fixture failure and 873 passes. That test now creates its historical quote
explicitly while asserting the non-demo app catalog is empty; its ownership
and no-reconciliation assertions were preserved. The affected suite passed
32 tests, then the final full suite passed.

One skip required EVIDENCE_TEST_POSTGRES_URL instead of TEST_POSTGRES_URL. The
isolated-schema PostgreSQL roundtrip passed separately against the disposable
database, and CI now supplies its variable. The other five skipped live cases
are Aevum, BCH, Cortensor echo, Reactive and Telegraph unpaid discovery. They
were not treated as live passes.

Fresh pinned container installation passed. Anonymous opaque session/CSRF state
survived a full container process restart; a local PostgreSQL dump/restore kept
schema checksums and one browser-session row. The corrected container returned
zero catalog items and left eight existing disposable legacy inventory rows
unchanged. These are local tests with synthetic data, not hosted recovery or
real Firebase authentication.

After no-traffic verification, revision `dealpilotai-staging-00011-zum` from
`9f30473` was promoted to 100%. Pinned image digest:
`sha256:0ee811e4cc6aaefda4dc43408214487b9eb0a147b981c7d19c36a552059d4ceb`.
Service/revision maximum instances are both one. The ordinary custom-domain
browser initially saw a cached Firebase 404 while a fresh-query control and
HTTP requests succeeded. Hosting version `ad2a47f09080f8f1` was released from
`deployment/firebase/firebase.json`, after which ordinary-URL mobile Chromium
root/shop returned 200, the popup showed the expected empty-catalog guidance
(409), no page errors occurred and there was no horizontal overflow. HTTPS and
CSRF persistence passed through `ifdeal.tech`. Health 200, payment readiness
503, protected users 403; account/community/messenger remain unregistered (404).

A fresh real Admin SDK lookup confirmed the existing account is enabled and
email-verified. The staging service account's custom role was created/bound with
only the two documented Firebase session permissions. This does not prove a
browser's ID-token/session-cookie exchange. That gate stays open.

Compilation, Ruff, pip consistency, core and optional dependency audits passed.
Type checking is not configured/run; full Git-history secret scanning and
independent review are not completed. Existing resource/datetime warnings remain.
Machine-readable summary: `evidence/platform_candidate_2026-11-27.json`.

## Account safety increment — 2026-11-27

Base source `9f30473`; working patch, not deployed. ECC security/verification
guidance applied; this is a source self-review, not an independent assessment.

- Principal quota regression failed with 201 instead of expected 429 before the
  fix. Verified identity now shares 30 platform writes/minute across cookies.
- Legacy ownership tests failed by losing the original guest. The opt-in
  cutover now retains only a valid signed actor; journal+session insert are one
  transaction. Invalid/expired cookies, expired/disabled windows, replay after
  logout/restart, admission limits, rollback and SQLite/PostgreSQL races pass.
- Integration test migrates an existing v6 database to v7 without invalidating
  its encrypted browser session; old SQL files remain unchanged.
- Explicit order-claim regression verifies buyer/state unchanged and no grant
  before consent. No live provider, payment or hosted-account evidence claimed.
- Focused command: `TEST_POSTGRES_URL=<disposable dealpilot_test> python -m
  pytest tests/security/test_guest_session_cutover.py
  tests/security/test_server_sessions.py tests/security/test_shared_request_limits.py
  tests/integration/test_browser_sessions_postgres.py
  tests/integration/test_platform_migrations.py tests/commerce/test_platform_routes.py
  tests/commerce/test_community_routes.py tests/commerce/test_shopper_session_routes.py
  tests/test_config.py -q`: **39 passed**.
- Ruff, compilation, pip check and diff whitespace checks pass. Full final
  candidate regression remains pending at this checkpoint.

## Full account candidate and deployment — 2026-11-27

Application `509719abcd8018354e209d988747796fceeecf24`: **889 passed, 5 skipped, 25 warnings,
86.36% coverage** in 175.39 seconds. Both `TEST_POSTGRES_URL` and
`EVIDENCE_TEST_POSTGRES_URL` named the disposable local `dealpilot_test` database
in this one run. Commands/artifacts and exact opt-in live skips are in
[evidence](evidence/account_security_2026-11-27.json). No live opt-in sponsor test
was converted to passing mock evidence.

- Full command: `TEST_POSTGRES_URL=<disposable> EVIDENCE_TEST_POSTGRES_URL=<same>
  python -m pytest -q --cov=ai --cov=commerce --cov=paypal_checkout --cov=web
  --cov=integrations --cov-report=json --cov-report=term --junitxml=<artifact>`.
- Compilation, Ruff, dependency consistency and core/optional pip-audit pass.
  Current ignored secret values match no tracked file. Full-history secret scan
  and configured typechecking were not run.
- Additional actual SDK/local HTTP-double command:
  `PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/commerce/test_cortensor.py
  tests/commerce/test_cortensor_output.py
  tests/integration/test_cortensor_sdk_contract.py
  tests/security/test_cortensor_smoke_guard.py --junitxml=<artifact>`:
  **62 passed**. New optional CI job pins SDK 0.1.22; no GitHub run claimed.
- Verified source snapshot container leaves eight existing disposable legacy
  inventory rows unchanged, exposes zero products, AI 409 and disabled accounts.
- Registry digest resolution fixed a rejected local-manifest deployment. The
  actual remote digest was pulled and its image ID/source label matched before
  the corrected no-traffic deployment. Previous serving traffic stayed intact.
- No-traffic review passed, then revision `dealpilotai-staging-00014-toz` was
  promoted to 100%; separate service read confirms it. Normal mobile Chromium
  `ifdeal.tech` root/shop 200, popup 409 guidance, no page errors/overflow.
- Real account metadata remains verified; actual browser sign-in still absent.
  The fresh local 5057 browser page is 200 with stable CSRF and opaque cookie;
  an anonymous session correctly returns 401/false. No private user browser
  session is accessible, so no authenticated true claim is made.
- Today's hosted automatic backup succeeded; no hosted restore, migration, owner
  grant, catalog invention, transaction or submission occurred.

## Tenant quote and inventory increment — 2026-11-27

Based on `d044a67`, working source not deployed. Initial acceptance collection
failed because TenantReservations did not exist. Integration tests then exposed
public availability ignoring holds and manual adjustments consuming held units;
both were fixed. A separate migrated-SQL insertion test reproduced an incorrect
foreign-key table name in new migration 008; it was corrected before any hosted
application. Previously applied migrations 003–007 were not edited.

`TEST_POSTGRES_URL=<disposable dealpilot_test> python -m pytest
tests/commerce/test_tenant_reservations.py tests/commerce/test_reservation_routes.py
tests/integration/test_tenant_reservations_postgres.py
tests/integration/test_platform_migrations.py tests/e2e/test_platform_journeys.py
-q`: **29 passed**. PostgreSQL inventory cases use generated isolated test schemas
inside the explicitly expendable database, never the hosted database.

Tests cover authoritative prices/ownership, strict quantities, idempotent input
binding, expiry/restart/release, stale prices, cross-tenant SKU isolation, one
active hold per buyer/product, last-unit competition, merchant-adjustment races,
cancellation during a waiting reserve, audited expiry, composite FK protection,
HTTP consent/CSRF and mobile browser flow. Identity and merchant data are test
fixtures; no provider purchase, paid order or fulfillment is claimed.

Ruff, compilation and whitespace checks pass. Full regression and independent
review remain pending at this checkpoint. Public flags remain off.

## Full tenant inventory candidate — 2026-11-27

Application `d6e5c80c10870a1b21171e111692d7fa5253bfa9`: **913 passed, 5 skipped, 26 warnings**
in 180.27 seconds; **86.55% total line coverage**, **91.95%** for the new
reservation module. Both disposable PostgreSQL variables were set in the same
run. Exact scope and command are recorded in
[evidence](evidence/tenant_inventory_2026-11-27.json). Five opt-in sponsor
network probes remain skipped; no payment or adoption is implied.

Compilation, Ruff, pip check, core pip-audit and whitespace checks pass. The
current ignored secret-value check matches no tracked file. No configured type
check was executed. No independent review was performed.

The tested source-only container preserved eight disposable legacy inventory
rows and exposed an empty catalog with AI 409 guidance. Canonical registry
digest/source identity was verified. Candidate `00016-zew` passed at no traffic,
then promoted to 100%; a separate service read confirmed traffic. Ordinary
mobile `ifdeal.tech` root/shop and assistant guidance passed without page errors
or overflow. New public account and reservation routes are deliberately 404.
Hosted migrations and genuine authenticated reservation/customer data remain absent.

## Full available-history secret scan — 2026-11-27

Pinned Gitleaks 8.30.1, official archive checksum verified. Initial full-ref scan
with 100% redaction/inline allows ignored: exit 2, 17 potential matches. Source
review classified all as non-secret test idempotency keys/password fixtures,
empty-key shell commands, source-manifest hashes and vendored detection patterns.
Exact historical fingerprints only were recorded in .gitleaksignore. Rerun:
exit 0, zero unreviewed. A newly generated synthetic token still produced exit 2.
No actual credential was printed, exercised, revoked or implicitly cleared by
the scan. Historical credential rotation and independent review remain gates.
See SECURITY_SCAN_2026-11-27.md and evidence/secret_scan_2026-11-27.json.

## Account recovery and supported affiliate feed — 2026-11-27

Candidate based on 5347144; exact new source commit is recorded in the release
checkpoint after commit. Python 3.13.5 in the existing pinned account-check
virtualenv, optional OpenMinion 0.1.22. Full command used the explicitly disposable
localhost PostgreSQL `dealpilot_test` in both TEST_POSTGRES_URL and
EVIDENCE_TEST_POSTGRES_URL:

```bash
python -m pytest -q --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations --cov-report=json:/tmp/dealpilot-affiliate-account-coverage.json --cov-report=term --junitxml=/tmp/dealpilot-affiliate-account-junit.xml
```

Result: **1,019 passed, 5 skipped, 36 warnings in 198.53 seconds**. Coverage and exact
source are recorded with the final checkpoint. Existing five opt-in live probes
remain skipped; provider/financial results in this suite are doubles. Actual
PostgreSQL schema/lease/concurrency and Chromium checks ran.

Focused account/affiliate result 50 passed; independent reviewer reran 50 passed
in 20.81 seconds. All material review findings were repaired and retested.
Compilation, whole-repository Ruff, pipcheck, both changed JavaScript syntax
checks, diff whitespace and core-lock pip-audit pass. No lockfile changes.

A separately capped real Featherless call selected `desk lighting` from three
operator-owned strings using Qwen/Qwen3.8-27B, one request/256 output tokens,
15 second timeout/zero SDK retries. No Amazon data/customer input/provider purchase
was involved. `affiliate_topic_2026-11-27.json` retains its working-source hash.
This is live topic-selection evidence only, not an authenticated Amazon catalog,
merchant recommendation, sponsor completion or scheduled hosted execution.

Real Firebase Admin lookup confirmed the existing requested account is enabled
and email-verified. After correcting a cached-template/new-script local mismatch,
Chromium loaded the actual Firebase SDK and ready UI without errors or mobile
overflow. No user password was entered; actual email delivery and password-to-
website-session verification remain open.

Final source is 85fa789a6d79d09bd7b9f2fe4c9c8db92f34841c, coverage 86.68%.
[CI 46000463857](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46000463857)
passed at that exact SHA: Python 3.14 core 1,017 passed/7 skipped; separate pinned SDK
job 73 passed. JUnit artifacts were read to confirm zero failures. Available-history
Gitleaks passed at this source with no new exclusions. The registry image was
pulled and matched to the tested local image config/source, then candidate and
ordinary ifdeal.tech HTTPS/mobile checks passed. Popup submit independently
observed 409 and the final message `No verified merchant catalog is published yet.`,
not merely its intermediate searching state; Escape closes it. Hosting job and
finalized version, image digest, revision and remaining gates are saved in
[release evidence](evidence/account_affiliate_2026-11-27.json).

Follow-up after operator-reported Firebase credential rejection: existing
`tests/e2e/test_shopper_account_ui.py` and
`tests/commerce/test_shopper_session_routes.py` reran **14 passed in 23.69 seconds**.
Provider doubles verify the controls, not real recovery delivery or private sign-in.
No application change, deployment, Amazon request or AI call was made in this
follow-up. Creators credential ID/secret/version remain absent on a presence-only
local check; an intent to save them does not close the access gate.


## 2026-11-29 — verified Track01 experiment and actual provider results

Branch hackathon-mania; runtime72884d2; helper/test376ba87. Official SDK6.3.0,
durable identity/scoped claims, render acknowledgment, deterministic authoritative
budget treatment and server persisted-quote conversions implemented. Independent
security review repaired namespace/schema/transport/Decimal/secret-init findings.
93 focused checks pass with94.12% scoped combined coverage; independent UI28,
disposable PostgreSQL2, broad working suite1428 passed/244 skipped/6 warnings.
Actual local Flagsmith205 exposures/102 conversions reconcile with durable ledger
and102 quotes. Main200 browser contexts plus4 diagnostic and1 video identities.
No event deletion or forced assignment; diagnostic failures preserved. Real
results show no demonstrated winner; traffic/catalog/ranking are synthetic.

The helper's status display misread the results envelope;4 new regressions and
actual GET verify the correction, raw responses retained. Registration and form
access operator-confirmed. Actual recording/report/package prepared. Public
candidate/video approval, CI and actual submission remain. Hosted merchant,
financial and production operations unchanged. See submissions/flagsmith/README.md.

Final source376ba87 rerun:1,439 passed/246 skipped/6 warnings in865.50s.
Fresh isolated dependency install/pipcheck plus93 focused passes in12.16s;
core and optional lock audits report no known vulnerabilities. Gitleaks scanned
176 commits and submission assets without findings. Credential-source exclusion
passed70 candidate files; a prior generic key-field match was only the public
variation enum. Actual dashboard confirms flag/50-50 rollout/exposure totals;
its billing-period404 and uncomputed separate chart are disclosed. No settings,
refresh or rollout controls were clicked. See Track01 evidence for limitations.

Final offline artifact guard68027e6 preserves existing evidence, uses per-output
JSON and validates WebM containers;6 new guards pass and the full focused99-test
suite passes in12.11s with94.12% coverage in the clean environment. No runtime
experiment/commerce change since72884d2. The reviewed MP4 is126.96 seconds; full
decode and app/control/quote/dashboard/report frame review passed. Original and
intermediate recordings are retained; no new experiment events were generated.
Source/video publication approval, exact-candidate CI and submission still pending.

Package868064a clean archive contains no commerce.env or private credentials;
fresh pinned environment, generated isolated config and Compose validation pass.
116 focused/bootstrap checks pass in17.44s. Final Gitleaks178 commits:0 findings;
no exclusions added. No new provider instance, production operation or publication.
See submissions/flagsmith/evidence/fresh-export.json. Publication approval remains
pending, with exact public-candidate CI and actual submission still required.

## 2026-11-29 — Narrated media candidate

Starting source `aa32f9f`; media/documentation changes only. One ElevenLabs
eleven_v4 speech take completed; Scribe transcription matches all 330 words of
NARRATION.md. Caption timing is monotonic, with 39 blocks of at most two lines.
All twelve layout bounds checks and per-scene encoders passed after documented
local editing repairs. The final video/audio FFmpeg decode with `-xerror` exited0.
Chromium loaded WATCH.html, advanced playback and sought to 3/38/52/86/125 seconds;
all returned readyState4 and no media error. Final container: H.264/AAC,
1920×1080,132.68s. Narration: −16.29 LUFS integrated, −1.26 dBTP true peak.
The original silent edit retains SHA256
`0a499c03599d806069f361367dd5ca19820e510c7ff2ff986d195d35220564ff`.

No application test rerun, new experiment traffic, publication, deployment or
submission is claimed. [Media provenance](submissions/flagsmith/evidence/narrated-video-provenance.json)
records inputs, output hashes, voice/model, transcript, exact checks and failures.
Gitleaks scanned the public submission directory (~20.30MB), exit0, no leaks.
Private signed download URLs are ignored. Package artifact/provenance hashes
and unchanged silent-video hash were independently recomputed and passed.
