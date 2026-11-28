# Verification scope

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
