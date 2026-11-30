# Tested commands and evidence scope

Use canonical `requirements.txt` and the supported Python environments from
README. CI runs the complete dependency set on Python 3.13 and 3.14. Historical
local/container verification below used Python 3.13.5.
The project `.venv` previously contained OpenMinion 0.1.20 and is not evidence that
the pinned 0.1.22 optional workflow works.

```bash
python -m compileall -q ai commerce paypal_checkout web core scripts tests integrations
python -m pip check
python -m ruff check .
python -m pytest -q
python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web \
  --cov=integrations --cov-report=term-missing
python -m pip_audit -r requirements.txt
```

Install Chromium with `python -m playwright install --with-deps chromium` before
browser tests. They are included in normal collection. Identity and payment
provider doubles exercise browser workflows; they are not real sign-in or money
movement. Synthetic merchant fixtures are confined to those test profiles.

Set both `TEST_POSTGRES_URL` and `EVIDENCE_TEST_POSTGRES_URL` to an explicitly
disposable PostgreSQL database named `dealpilot_test` when reproducing the full
database evidence. These variables must never contain production connection data.
The latest source `85fa789` run with both variables and Chromium passed 1,019 tests,
skipped five opt-in provider probes and reported 86.68% line coverage. Branch
coverage and standalone type checks were not run.
Exact-source [GitHub CI](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46000463857)
passed on Python 3.14: 1,017 passed / 7 skipped, with 73 passing optional SDK cases
in a separate Python 3.13 job. The extra two core skips are absent optional SDK
tests executed by that separate job.

For the actual OpenMinion SDK contract, install the canonical manifest in
the selected isolated environment and verify the exact SDK version:

```bash
python -m pip install -r requirements.txt
python -c 'import importlib.metadata as m; assert m.version("openminion") == "0.1.22"'
python -m pytest tests/commerce/test_cortensor.py tests/commerce/test_cortensor_output.py \
  tests/integration/test_cortensor_sdk_contract.py tests/security/test_cortensor_smoke_guard.py \
  tests/security/test_cortensor_diagnostics.py -q
```

Those 75 passing checks use a real SDK with a local HTTP provider double. The
separate bounded real-provider command requires explicit `--live` and private
configuration; the latest genuine attempt failed strict selection and remains
failed evidence. Do not rerun unchanged attempts or relabel a valid-looking
fallback SKU as a completed model response.

[Current evidence](hackathon-mania/evidence/account_affiliate_2026-11-27.json) separates
local tests, actual infrastructure, provider doubles, failed real attempts and
deployment. Full-history secret scanning uses the reviewed pinned Gitleaks binary
and exact historical non-secret exceptions; it does not prove historical database
credentials were revoked. No live provider, wallet, public submission or social
action runs implicitly in deterministic CI.
