# Terminal 3 local test report

## Activity review at `90bc8cf`

`npm test --prefix integrations/terminal3` passed 97 tests, zero skipped. Node coverage reached 95.59% lines and 92.19% branches. This supersedes the Node count for the earlier build. The new suite exercises exact actor and operation matching, filtered pagination including empty pages, duplicate proofs, session loss, timeout and error redaction. It uses controlled activity pages. [Playback, access and transport evidence](../../evidence/terminal3_public_release_2026-12-16.json).

## 16 December 2026 · Local workflow at `8491b18`

**123 passed, no skips or failures** in 66.72 seconds with Python 3.14.9, PostgreSQL 17, Chromium and Wasmtime 51.0.0. Combined line and branch coverage was 98.70% for the five modules below, above the 85% threshold. The [run record](../../evidence/terminal3_local_workflow_2026-12-16.json) includes both observed decisions and media checksums. This focused rerun overlaps the earlier scope.

- The held quote, consent, database and release Wasm were real local implementations. The test host supplied identities, permissions, in-memory policy storage and synthetic receipts. For a USD 12.50 quote, the two independent limits of 1,250 and 1,249 cents yielded true and false. The test asserted withdrawal, denial, policy deletion, no order and unchanged unpaid status. A modified binary failed before loading.
- The [adoption checker](MEASUREMENT.md) passed synthetic cases for duplication, evidence conflicts, ineligible cohorts, measurement consent and privacy. There were no independent pilot extracts.
- A fresh export of the component at `8491b18` rebuilt byte for byte with offline locked dependencies. Wasm validation, decoded interface comparison and the import and export allowlist passed. A separate Node 22.23.5 rerun passed 79 tests with zero skips, 94.92% lines and 91.12% branches using controlled provider exchanges.
- Python compilation, repository Ruff checks, pip consistency and staged source secret scan passed. The new CI step requires three executed component tests on Python 3.14. The [first public workflow](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/49781912856) passed its Terminal 3 SDK job. Two other jobs flagged an outdated ws dependency. Follow-up `f6a970d` pins 8.23.0 in both test environments. Local npm audits and EVM checks passed, including 16 Reactive deployment cases.
- The 91.4-second narrated edit decoded completely. Chromium loaded 30 English cues, sought to the final line and played it with captions. The edited footage does not show remote execution.

## Earlier verification at `000b3b9d349de5e0b94b39006aa4c9289e8852a1`

| Scope | Result | Interpretation |
|---|---|---|
| Python 3.14.9, PostgreSQL 17, Playwright Chromium | 87 passed in 110.12 seconds. Combined line and branch coverage 98.81% across the four listed modules. Threshold 85%. | Actual Flask and database behavior, simulated identities and provider replies. |
| Node 22.23.5 | 79 passed, 0 skipped. 94.92% lines and 91.12% branches in Git. All 79 passed in a separate source export. | Pinned SDK boundary, signed-manifest controls, owner-session and grant checks with controlled exchanges. |
| Rust 1.91.1 | 16 native tests passed. Format and Clippy passed. | Local host context. Both remapped releases had identical hashes. Decoded WIT, capability check and wasm-tools 1.240.0 validation passed. |
| Restore and replay | A PostgreSQL custom archive was restored into a new empty disposable database. Both dispatch rows, both consents, all 11 migration records and all 10 audit rows matched before and after dispatch migration replay. | No production data or hosted restore. |
| Dependency and code checks | Ruff, compilation, pip consistency, Node syntax, Bash syntax and Gitleaks on the staged source diff passed. npm audit reported 0 vulnerabilities. Cargo Audit 0.23.0 found 0 vulnerabilities and no warnings against 1,651 advisories. | Scoped checks. No hosted certification or exact-commit remote CI. |
| Visual verification | Both 390 px and 1280 px flows passed. A separate Chromium recording captured review, choice, reload and withdrawal. | H.264, 1728 × 972, 30.6 seconds, 765 frames. Full decode passed. Chromium read six captions and sought to the withdrawal cue with HTTP range support. The first static server did not support seeking. |
| Public Testnet | Manifest 1795750395 verified. HTTPS attestation request returned 400 and the separate SDK attested check exited 1. | [Blocked external gate](LIVE_EVIDENCE.md). No private input, credit operation or protected comparison. |

## Scope and clean export

The wider development run passed 2,700 tests, skipped five opt-in live probes and emitted 44 warnings including unclosed SQLite connections and deprecations. It started before the final login-binding fix. The 87 Python cases above verified the corrected website at `7db58de`. The subsequent commit changes only the Node inspector and its test. No remote CI result is attributed to this candidate.

The first minimal export omitted the transport test file. With all three Node suites present, one test still failed because an archive lacks a Git index. The inspector now discards unrelated parent repository metadata. The tests require the real commit and tracked state in a checkout, explicit unknowns in an archive and the seven source hashes in both. A clean lockfile install followed by the final export run passed all 79 tests with 95.82% lines and 93.81% branches.

## Reproduce from the repository root

Use the [project setup](../../../../README.md), repository development dependencies, Chromium and a **disposable** PostgreSQL database named `dealpilot_test`. Configure `TEST_POSTGRES_URL` through the test environment only. Absent storage skips database cases. Reject a run with skips as proof of these checks. For the compiled cases use Linux x86-64, Python 3.14, Rust 1.91.1 with the wasm32-wasip2 target and a clean build directory. The pinned wheel is test-only. Keep the expected component digest fixed during verification.

```sh
python -m compileall -q ai commerce core integrations paypal_checkout scripts tests web
python -m ruff check .
python -m pip check
node --check static/js/platform.js
bash -n scripts/build_terminal3_component.sh
export CARGO_TARGET_DIR="$(mktemp -d)"
bash scripts/build_terminal3_component.sh
export T3_TEST_WASM="$CARGO_TARGET_DIR/wasm32-wasip2/release/dealpilot_procurement_vault.wasm"
python -m pip install --only-binary=:all: --no-deps --require-hashes -r tests/integration/terminal3-wasmtime.txt
PYTHON_DOTENV_DISABLED=1 python -m pytest -q \
  tests/integration/test_terminal3*postgres.py tests/e2e/test_terminal3_review.py \
  tests/security/test_t3_component_capabilities.py tests/commerce/test_terminal3*.py --cov=scripts.terminal3_adoption \
  --cov=web.terminal3_review --cov=commerce.terminal3_consent \
  --cov=commerce.terminal3_procurement --cov=commerce.terminal3_dispatch \
  --cov-branch --cov-report=term-missing --cov-fail-under=85
npm ci --ignore-scripts --prefix integrations/terminal3
npm test --prefix integrations/terminal3
npm audit --prefix integrations/terminal3 --audit-level=low
```

Use the [locked build and validation commands](../../TERMINAL3_PROTECTED_PROCUREMENT.md#build-and-reproduce-locally), then check [the expected hashes](COMPONENT_DEPLOYMENT.md). Run `cargo audit --json` inside the component directory. The verified Rust build used cached locked dependencies in offline mode. Its advisory database revision was `e6a4960f44887d97ef7978baf51dbfcb12c89ef2`.

Refer to [the candidate record](../../evidence/terminal3_candidate_2026-12-16.json) for the wider regression scope, [independent review](SECURITY_REVIEW.md) for the fixes, and [the earlier record](LOCAL_ACCEPTANCE.md) for historical runs. The test counts overlap with larger suites and do not measure adoption.
