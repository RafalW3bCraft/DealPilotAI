# Verification scope · 15 December 2026 UTC

The [full focused command](FINAL_RELEASE_GATE.md#reproduce-the-technical-verification) covers the AI layer, OpenMinion SDK, tool trace, output validation, transport and package checks. The optional echo test uses no external inference. The [real executions](LIVE_EVIDENCE.md) are separate.

* Python 3.14.9 passed 199 cases in 48.08 seconds. Adding `--cov=ai.tools --cov=integrations.cortensor --cov-branch --cov-fail-under=85` measured 89.97%. Pytest reported six warnings. [SQLite reproduction](BUILDING_BLOCKS_AND_LEARNINGS.md#reproducible-resource-warning-for-sdk-maintainers)
* Python 3.13.5 passed the earlier 198-case suite from a clean source export. The first export omitted a catalog fixture dependency. Including the smoke module, catalog and schema files fixed the isolated test. The six package tests include a subsequent regression requiring the December model evidence.
* The canonical requirements contain 160 exact pins. `python -m pip_audit --strict --no-deps --disable-pip -r requirements.txt` found no known advisories for those versions. The judge profile projects 136 pins. Both Python environments passed `python -m pip check`.

Run `python3 scripts/verify_cortensor_package.py` before installing dependencies. Only the private original WebM can be absent. The narrated MP4 and caption file are required. The local release manifest pins the model runner at `0576ef0` and includes the verifier updated at `c217bad`.
