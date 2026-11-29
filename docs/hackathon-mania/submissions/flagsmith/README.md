# DealPilotAI — Experiment-Driven Commerce

Toggle Wars **Track 01 — Test Something Real**. One question: does showing the
recommended basket's authoritative prices, budget and remainder help shoppers
reach quote review? The event is `cart_quote_created`, never a payment claim.

[Narrated demo video](DEMO_NARRATED.mp4) · [Local video player](WATCH.html) · [Captions](DEMO_NARRATED.srt) ·
[Narration script](NARRATION.md) · [Original silent edit](DEMO.mp4) ·
[Results](RESULTS.html) · [genuine local evidence](LIVE_EVIDENCE.md) ·
[implementation](IMPLEMENTATION.md) · [tests](TEST_REPORT.md) ·
[submission checklist](SUBMISSION_CHECKLIST.md) · [judge guide](JUDGE_GUIDE.md) ·
[release gates](FINAL_RELEASE_GATE.md).

## Reproduce on Linux with Python 3.13 / 3.14

Use a fresh `hackathon-mania` checkout and Docker/Compose v2 (reviewed local runtime:
rootless Podman 5.4.2 + Docker Compose 2.26.1). Preserve any existing local state.
Ports 8000/8001 must be free; never stop someone else's service to free them.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-flagsmith.txt
.venv/bin/python -m playwright install chromium
python flagsmith/prepare.py
./flagsmith/compose pull
./flagsmith/compose up -d
./flagsmith/compose ps -a
curl --fail http://127.0.0.1:8000/health/liveness/
```

Require migration exit0, DB healthy, app/processor running and health200 before
continuing. `prepare.py` generates new private secrets and uses reviewed pinned
image digests; it refuses to overwrite an existing `.env`. Root commerce `.env`
is never loaded. The local stack is excluded from application build images.

On minimal Linux hosts, Chromium also needs its system libraries. Review
`.venv/bin/python -m playwright install-deps chromium` before installing those
packages; the CI job uses the documented `--with-deps` installation route.

On a genuinely fresh instance, create/verify the local bootstrap administrator,
organization, project, environments and built-in warehouses:

```sh
python flagsmith/bootstrap.py admin
python flagsmith/bootstrap.py resources
python flagsmith/bootstrap.py warehouses
```

Existing users without saved authentication require operator inspection; never
reset data. The generated password stays in ignored mode0600 private files.
The local instance has no email service; it is an evaluation deployment.

Install official CLI v2.0.0 using https://get.flagsmith.com, inspect the installer,
and verify the reviewed SHA256 in `flagsmith/setup-evidence.json` before running
`sh <downloaded-installer> --version v2.0.0 --no-modify-path`. The installer checks
the release archive checksum. If its source checksum changed, stop and review;
do not silently switch download routes. No shell startup edits are required.

```sh
python flagsmith/bootstrap.py cli-key
source flagsmith/flagsmith.env
~/.local/bin/flagsmith auth status
~/.local/bin/flagsmith project list
python scripts/flagsmith_experiment_admin.py init
python scripts/flagsmith_experiment_admin.py configure
python scripts/flagsmith_experiment_admin.py prepare
```

These last commands are for a new experiment only. Existing completed steps must
be inspected/reused rather than replayed. Resource administration uses the official
CLI; its binding stays under ignored `flagsmith/private/`.

Review the flag, keyed variation, occurrence metric and 50/50 rollout. After the
operator approves this local Development experiment and the app changes:

```sh
python scripts/flagsmith_experiment_admin.py start
.venv/bin/python scripts/run_flagsmith_evaluation.py --port 5058
```

Open http://127.0.0.1:5058/shop. Ask for `desk lamp`, optionally enter `30.00`, select
a recommendation, and review the cart. Control has existing cards; treatment adds
the informational budget breakdown. Separate browser contexts receive real SDK
assignment. Both use identical catalog, validation and quote/payment rules.

In another terminal, collect fresh evidence without overwriting the included run:

```sh
.venv/bin/python scripts/flagsmith_traffic.py --sessions 200 --output /tmp/dealpilot-judge-traffic.json
```

Every identity follows the same predeclared, variant-independent quote policy.
Traffic is bounded1..300; no payment endpoint is called. Wait roughly a minute
for ingestion after traffic, then request a refresh **once**:

```sh
python scripts/flagsmith_experiment_admin.py refresh-results
python scripts/flagsmith_experiment_admin.py read-results
```

Read results again if computation is still pending; do not request another
refresh within five minutes. Raw responses/keys stay private. The dashboard is
http://localhost:8000; use the private handoff for credentials and environment keys.

## Verification

```sh
.venv/bin/python -m pytest -q tests/commerce/test_flagsmith_experiment.py tests/commerce/test_flagsmith_workflow.py tests/commerce/test_flagsmith_workflow_adversarial.py tests/commerce/test_flagsmith_routes.py tests/commerce/test_flagsmith_runner.py tests/commerce/test_flagsmith_admin.py tests/commerce/test_flagsmith_demo.py
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest -q tests/e2e/test_flagsmith_experience.py
```

The optional PostgreSQL test requires the explicitly dedicated loopback database
`dealpilot_flagsmith_test` in `FLAGSMITH_TEST_POSTGRES_URL`; arbitrary/prod URLs are
refused and each test uses its own temporary schema. See the CI job and test report.

## Stop / rollback

Disable `FLAGSMITH_EXPERIMENT_ENABLED` to retain control presentation. Never change
prices, account permissions or financial approval to make an experiment work.
Keep experiment/settings/identity secret frozen through collection. Optional
migration 010 is additive; disabling the feature leaves its ledger intact.

`./flagsmith/compose down` stops only this local project and preserves its volume.
`./flagsmith/compose down -v` destroys its data; it is not part of reproduction.
No production endpoint, model invocation, merchant inventory or payment readiness
is implied. Read the limitations and disclose pre-existing source in NEW_WORK.md.
