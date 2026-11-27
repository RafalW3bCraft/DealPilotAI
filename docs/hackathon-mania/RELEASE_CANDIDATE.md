# Platform candidate — NOT release-ready

Updated 2026-11-27, branch `hackathon-mania`.

- Full local suite source: `0327938`; 851 passed, 6 skipped, 24 warnings,
  85.95% aggregate line coverage. Python 3.13; isolated PostgreSQL 17 and Chromium.
- Subsequent source change: shared new-session admission cap; 11 focused tests
  passed. No exact-candidate CI run is claimed.
- Migration set: core 001/002, platform 003–006 with immutable checksum ledger.
  Applied locally to disposable databases only; hosted upgrade not performed.
- Feature switches: accounts/platform remain off in current staging. Platform
  financial checkout stays disabled even when the platform is enabled.
- Deployed revision/rollback target: `dealpilotai-staging-00006-tej`, source
  `4eb0ccf`, image digest
  `sha256:27760c0ffc7bdbff20281332d6b61c5e71bc264813e89bb186af97a9c3bd9d52`.
- Target: existing Firebase/Cloud Run staging project in us-central1.

Real anonymous Chromium checks loaded Firebase modules and retained local
CSRF/session state. Real authenticated shared-session login, provider permissions,
owner bootstrap, authentic merchant products, independent review and exact-candidate
CI remain required before public activation. `ifdeal.tech` still serves the
previous revision; the new workflows are local only.

No genuine sponsor settlement, hackathon completion, production release or
submission is claimed. See BLOCKERS.md, PRODUCTION_GATES.md and TEST_EVIDENCE.md.
