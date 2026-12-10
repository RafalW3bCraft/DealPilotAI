# Judge reproduction guide

Current scope: implemented Invoice Payments code, local infrastructure checks
and TestNet activation preparation. Genuine Aevum deployment/settlement is pending.

Read [overview](README.md), [rules](RULES.md), [disclosure](NEW_WORK.md),
[architecture](ARCHITECTURE.md), [test report](TEST_REPORT.md) and
[asset captions](assets/README.md).

## Local protocol reproduction — no wallet required

Use Python 3.14, pinned canonical dependencies and Node 22:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm --prefix integrations/aevum ci --ignore-scripts
PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q \
  tests/commerce/test_aevum.py tests/commerce/test_aevum_bound_invoices.py \
  tests/commerce/test_aevum_invoice_protocol.py \
  tests/commerce/test_qday_deployment_plan.py \
  tests/commerce/test_qday_offering_gates.py \
  tests/commerce/test_qday_offering_terms_draft.py \
  tests/security/test_qday_checkout_config.py tests/security/test_qday_rpc_budget.py
QDAY_TEST_PYTHON="$PWD/.venv/bin/python" npm --prefix integrations/aevum test
node scripts/plan_qday_deploy.cjs > /tmp/qday-unsigned-plan.json
```

No public transaction is broadcast. The planner's placeholder token is an offline
gas-estimation fixture, not actual tUSD8. It writes ignored build artifacts.

## Local PostgreSQL/browser reproduction

Provision an expendable local PostgreSQL database named`dealpilot_test`. Set
`TEST_POSTGRES_URL` privately. Never use staging/production. Fixtures create/drop
unique test schemas. Install matching Playwright Chromium, then:

```bash
.venv/bin/python -m playwright install chromium
PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q \
  tests/integration/test_aevum_journal_postgres.py \
  tests/integration/test_aevum_wallet_proofs_postgres.py \
  tests/integration/test_qday_goods_orders_postgres.py \
  tests/integration/test_qday_checkout_http.py \
  tests/e2e/test_qday_checkout.py tests/e2e/test_qday_wallet_controls.py \
  tests/e2e/test_qday_wallet_connection.py
```

Real local DB/browser/signatures use synthetic identities, wallet and RPC.
Displayed PAID fixtures are not Aevum receipts. Missing DB means explicit skips,
not successful integration verification. Coverage scopes and results are recorded
in TEST_REPORT.md; no whole-platform acceptance follows from these checks.

## Actual TestNet run — later approved step

Use [MetaMask guide](METAMASK_DEPLOY.md) and [wallet guide](../../QDAY_WALLET_CHECKOUT.md)
after review/approval. Supply real deployment/payment hashes, runtime pins,
invoice-correlated receipt and restart recovery. Existing`ifdeal.tech`is not a
QDay demonstration until the exact candidate/configuration is accepted. No final
demo/video URL is available in this package yet.
