# Verification scope

The 30 November local operating checkpoint is source `36fdfe6`. It retains
actual disposable PostgreSQL role/concurrency/restore checks and synthetic chain
and model inputs. The final affected integration scope passed 15 tests, discovery
passed 28 at 87.69% selected lines+branches, and the offline unsigned planner passed 16
local EVM tests. Earlier broader 104 tests passed at 87.54% selected lines+branches
before the final legacy-worker fence; these suites overlap and must not be summed.
See [exact commands and failure history](../../evidence/reactive_operating_checkpoint_2026-11-30.json).
Full actual Python 3.13/3.14 suites each pass 2,151 tests/8 skips /44 warnings,
including 86 browser cases; line coverage 89.07%/ 88.99%. Three skipped database cases
subsequently pass separately on both interpreters. Five live opt-ins remain unrun.
[Final local verification](../../evidence/reactive_candidate_verification_2026-11-30.json).
New independent review, remote CI and target execution remain separate gates.

Dependency consolidation preserves 160 exact pins. Fresh actual Python 3.13.5 and
3.14.9 installs pass 224 SDK/projection tests each and dependency consistency.
[Dependency scope and limits](../../evidence/canonical_dependencies_2026-11-30.json).
No genuine external provider, deployed transaction or submission proof is added.

## Original worker evidence

The initial independently reviewed worker passed121 focused checks and8 additional
adversarial probes. An actual disposable PostgreSQL backup/restore/reopen/replay
check passed separately. Synthetic catalog/RPC/model inputs are used; the model's
configured SDK path is exercised with a local SDK double, not an external provider.
The existing contracts also pass their pinned local in-memory EVM tests.

Current full-suite and exact-revision CI results belong in
[TEST_EVIDENCE](../../TEST_EVIDENCE.md) and
[checkpoint evidence](../../evidence/reactive_advice_2026-11-28.json).
Do not replace a current failure with an older result or sum overlapping suites.
No on-chain deployment, end-to-end sponsor transaction, hosted worker activation
or genuine inference result is claimed by this test report.
