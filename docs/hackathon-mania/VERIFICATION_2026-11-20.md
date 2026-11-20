> **Git recovery notice:** The repository metadata was replaced after the earlier
> checks below. The referenced historical commit objects are unavailable in the
> current clone, and their trees cannot be compared with this recovered snapshot.
> The surviving and recovered source files matched in a recursive comparison that
> excluded Git metadata, secrets, caches, logs, coverage files and SQLite databases.
> Treat the old test results as historical until checks are rerun at a new commit.
> The old local evidence ledger was not found; one separate commerce database was
> recovered using SQLite's backup API and contained catalog data but no orders or
> captures. No provider settlement was recovered or inferred.

# Verification checkpoint

Baseline at `787666b`: 287 passed, 8 skipped, 80.89% coverage, excluding browser tests.
A later working-tree run produced 530 passed, 5 skipped and 83.50% coverage, including
16 browser tests and PostgreSQL contention checks. Further changes were made after
that run; it is a checkpoint, not final acceptance. A final full run is in progress.

The live CMC BTC response is documented in the submission package. Telegraph and
Aevum tests use simulated provider or RPC evidence; no sponsor settlement occurred.
The worker reviews were design/source reviews without access to independent tool
execution. Full tenant isolation, an independent real-settlement verifier, invoice
binding, sponsor SDK execution and submission gates remain open.

The first dependency audit reported CVE-2026-126190 in Soup Sieve 3.0.4. The lockfile
was updated to 4.0.0 and a repeat audit is running. A broad offline secret scan
returned findings in fixture values, hashes and caches; findings need manual triage.
No claim of a clean scan or remote CI is made here.

The complete rerun against commit `f3147b58682f6c686bca8cf487db97e94ac40669`
passed: **541 passed, 5 skipped, 83.83% coverage**. It included Playwright browser
scenarios and a disposable PostgreSQL 17 instance, including last-unit inventory
contention. The 80% overall gate passed. Critical paths vary: Telegraph ledger 94%,
Telegraph settlement 83%, merchant identity routes 82%, and checkout service 71%
in the earlier coverage run; the requested 85% critical-logic target is not met
uniformly and must not be represented as passed.

The repeated `pip_audit -r requirements.lock` found no known vulnerabilities after
upgrading Soup Sieve to 4.0.0. Ruff, compilation, pip check, strict mypy for the new
interface module, and git diff checks passed. The offline tracked-file secret scan
excluded fixtures, old evidence, the managed ECC bundle and lockfile; its remaining
flags were the explicitly synthetic CI database credentials and demo secret fallback.
The newly supplied CMC key was checked absent from the staged commit. This is not a
complete historical-secret audit. Remote GitHub CI was not executed.

A local SQLite evidence ledger (`evidence-ledger.sqlite3`, ignored by Git) was previously reported to contain the commit, environment, commands, timestamps and results. The file was not found during recovery, so those records are unavailable. Since this paragraph is a later docs-only
commit, the exact tested code revision remains the commit named above.

## Recovery follow-up

On the post-review implementation commit `09ae5d172e530d91aaa4a02df0ebd50912de20b4`,
`pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov=integrations
--cov-fail-under=80 -q` passed with **582 passed, 5 skipped, 84.53% coverage**.
The run used the local Chromium runtime and disposable PostgreSQL 17 instance.
Ruff, Python compilation, pip check, strict mypy for `commerce/interfaces.py`, and
`git diff --check` passed. No remote CI, genuine Telegraph transaction, or
independent provider-consumption authentication was performed. The approval to
run a pilot and the complete submission gates remain outstanding.

The fresh worker reviews covered actual implementation source and generated isolated
patches; their own focused tests were executed and the coordinator ran the combined
suite. The read-only chain verifier deliberately cannot assert consumption was
verified, and the sponsor spending feature remains disabled.

## Recovered branch validation

Against recovered commit `d7be9749ba4125d4ad719c89e7d0f1ef7e44f7e0`, the full
suite passed: **600 passed, 5 skipped, 84.59% overall coverage**. This run included
Playwright desktop/mobile scenarios and local PostgreSQL payment contention tests.
The 80% overall gate passed. A previous trial run produced two browser failures after
the non-demo legacy portal was disabled; the mocked browser checkout fixture was
corrected to use the labeled demo, and separate non-demo denial tests remain.

Compilation, Ruff, strict mypy for `commerce/interfaces.py`, pip check and Git fsck
passed. `pip_audit -r requirements.lock` reported no known vulnerabilities. An offline
tracked-file secret scan excluded managed ECC files, historical evidence, fixtures
and the lockfile; remaining alerts were the CI's synthetic credentials and demo
secret fallback. This is not a historical-secret audit. No remote CI, sponsor
settlement, publication or deployment ran. A fresh local evidence ledger was created
for this recovered commit; it does not reconstruct the missing historical ledger.

The current source checkouts and their recovered Git history were copied into a
verified private local Git bundle, with the existing SQLite catalog database backed
up separately. The inaccessible host-share checkout still needs owner-side recovery.
Critical-logic line coverage is not uniformly at the requested 85%: checkout service
was 71.51%, while storage was 92.48%, merchant accounts 96.47%, Telegraph ledger
92.09%, purchase flow 86.89%, and settlement parsing 97.37%. These figures do not
establish genuine provider verification or pilot readiness.

## Reactive local contract verification

On commit `fc667c2`, a separate local Ganache run compiled the three prototype
contracts with Solidity 0.8.29 against official Omni library revision
`3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8` and passed owner/callback authorization
and duplicate-event checks. `pytest tests/commerce/test_reactive.py -q` passed
three tests. Ganache fell back to its JavaScript implementation because its native
µWS binary was unavailable. Direct test package versions were pinned; transitive
npm dependencies were not locked. No live subscription, transaction, callback, or
deployment was executed. The full 600-test result above applies to `d7be974`;
the Reactive contract commit has targeted tests, not a new full-suite result.
