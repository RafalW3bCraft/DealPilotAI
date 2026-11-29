# Verification report

Runtime source `72884d2`; final helper/test candidate `68027e6567de3e34b53ae808e5392fdd35af3690`. Linux,
Python 3.13 verification environment; CI is configured for Python3.14, not yet run
on this unpublished candidate. No private credentials were supplied to tests.

| Check | Observed result | Scope |
|---|---|---|
| Final focused SDK, ledger, Flask, adversarial, runner, admin and recording guards |99 passed in12.11s|Native SDK protocol mocked; meaningful failures and authority boundaries|
| Scoped line+branch coverage |94.12%, threshold85% passed|integrations.flagsmith and web.experimentation|
| Independent focused review |89 passed in 12.65s|Before the later4-test admin display fix; runtime unchanged|
| Independent Chromium experience tests |28 passed in 223.39s|Mocked API responses; actual browser rendering/ack/cart behavior|
| Dedicated PostgreSQL17.6 integration |2 passed in 6.85s|Restart/migration and8 concurrent claims each; synthetic SDK|
| Broad application regression during implementation |1428 passed,244 skipped,6 warnings in 578.02s|Historical working implementation; not exact final-candidate CI|
| Bootstrap plus admin regression follow-up |21 passed in 6.34s|Private temporary fixtures only|
| Compilation, whole-repository Ruff, pipcheck |Passed|Final helper follow-up|
| Optional requirements-flagsmith.txt audit |No known vulnerabilities|Pinned optional SDK dependency set|
| Real local provider flow |205 exposures,102 conversions computed|Real Flagsmith, synthetic traffic; not mocked|
| Fresh isolated virtual environment |Pinned install and pipcheck passed;93 focused tests passed in12.16s|No existing site-packages or root dotenv|
| Secret scan |176 Git commits and13.11MB of submission assets; no leaks found|Gitleaks; actual-secret exclusion also passed|
| Final broad source376ba87 regression |1439 passed,246 skipped,6 warnings in865.50s|Actual final source; includes browser tests; skips are not passes|
| Core requirements.lock audit |No known vulnerabilities|Final source dependency audit|
| Credential-source scan |70 candidate files passed|Admin/CLI/environment/root/local secrets; no new ignore rules|
| Final candidate CI |Not run|Branch publication approval needed|

Exact focused command:

```sh
python -m pytest -q tests/commerce/test_flagsmith_experiment.py tests/commerce/test_flagsmith_routes.py tests/commerce/test_flagsmith_workflow.py tests/commerce/test_flagsmith_workflow_adversarial.py tests/commerce/test_flagsmith_runner.py tests/commerce/test_flagsmith_admin.py tests/commerce/test_flagsmith_demo.py --cov=integrations.flagsmith --cov=web.experimentation --cov-branch --cov-fail-under=85 --cov-report=term-missing
```

Browser: `python -m pytest -q tests/e2e/test_flagsmith_experience.py` after installing
Chromium. PostgreSQL: `python -m pytest -q tests/integration/test_flagsmith_postgres.py`
with the dedicated guarded local database documented in README. The disposable
container and its anonymous volume were removed; existing services were preserved.
A container-name cleanup assertion initially expected Docker's leading slash;
read-only Podman inspection resolved it before the owned container was removed.

Independent review repaired experiment/environment isolation, absent schema
constraints, credential-bearing redirects/proxies/netrc, unbounded Decimal
expansion and concurrent secret initialization. No material blocker remained for
the frozen local run. A later operator-helper output bug read outside the API's
results envelope;4 synthetic regressions plus a real GET confirmed the correction.
Raw responses and actual results were preserved. No runtime authority changed.

No configured project type-check gate exists for this scoped Python change.
The244 broad-suite skips are not counted as successes; optional/live tests are
kept separate. Coverage is not financial or production certification. Historical
CI or SDK mocks never replace actual current sponsor evidence.

A generic field-name scan initially matched the public variation name in
`variants.0.key` and `feature.multivariate_options.0.key`. Inspection of field
origins distinguished configuration enum keys from credentials. The final scan
used actual admin, CLI, environment, evaluation and root/local credential sources;
it passed without printing values or adding exclusions. Gitleaks also passed.

Final broad warnings are six retained legacy `datetime.utcnow()` deprecations in
database_simple.py; no warning was suppressed. Optional integration skips remain
outside the success count. The fresh clean environment independently installed
the pinned requirements and passed93 focused tests in12.16s.

The final source68027e6 changes only the offline recording helper and its tests
since the full376ba87 run. It preserves prior evidence, uses output-specific
records, rejects existing/broken-symlink outputs and enforces the actual WebM
container. Six guard regressions were written before the fix; the expected red
import failure was observed, then10 combined admin/recording tests passed.
The final clean-environment focused suite is99 passed in12.11s with94.12% scoped
coverage. No runtime experiment/commerce code changed after72884d2. Exact remote
candidate CI remains separate and pending publication.

Final package868064a was exported with `git archive` into a clean path without
commerce.env or operator credentials. Using the fresh pinned environment,
configuration generation and Compose validation passed, then116 focused/bootstrap
checks passed in17.44s. No second provider stack was started. A final history
scan covered178 commits with no leaks found. [Fresh export evidence](evidence/fresh-export.json).

## Narrated media verification — 2026-11-29

Media changes only; no application regression or published-candidate CI is
claimed for this edit. The one ElevenLabs speech take completed successfully.
Scribe transcription exactly matches all 330 script words; 39 caption blocks have
monotonic timestamps and at most two lines each. All twelve slide layouts fit
the canvas. Each scene encoder and final assembly exited 0 after the recorded
editing failures were repaired.

The final H.264/AAC MP4 is 1920×1080 and 132.68 seconds. Full FFmpeg video/audio
decode with `-xerror` passed. Chromium loaded WATCH.html, advanced playback and
successfully sought to 3, 38, 52, 86 and 125 seconds with no media error. Final
audio measures −16.29 LUFS and −1.26 dBTP; no clipping detected. The original
silent video and provider captures retain their earlier hashes. No experiment
events, public upload, rollout or submission were generated during editing.
See [narrated provenance](evidence/narrated-video-provenance.json).
