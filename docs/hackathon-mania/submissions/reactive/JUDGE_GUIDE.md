# Reactive PriceGuard judge reproduction

Track: **Reactive Meets AI**. This package is under preparation, not yet ready
for submission. The exact current local runtime source and checks are recorded
in the [status ledger](../../STATUS.md); the public/deployed
baseline does not include this entire candidate. No deployed addresses or genuine
transaction/model results are supplied until they exist and are verified.

## Useful workflow and authority

A publisher-controlled price-guard signal is observed on Base Sepolia. A Lasna
reactive contract requests the authenticated Unichain Sepolia callback. The worker
checks all three canonical receipts and reviewed runtime pins before one bounded
catalog-grounded model call. The merchant catalog owns price, stock and SKU
authority. The recommendation cannot make purchases or change inventory.

The isolated profile supports either three labelled synthetic cable options or an
explicitly selected original MIT-licensed website source-kit evaluation service.
Services use their accepting-orders state rather than fictitious physical stock;
all checkout and payment paths remain disabled in this profile. Neither choice
establishes commercial inventory or an approved hosted listing. The model can
provide advice based on verified event context and fixed catalog prices; the
publisher's observed price is an unverified signal, not a verified market feed.

## Read-only verification without private accounts

Once genuine deployment/loop references are published, a judge can verify all
three receipt legs without Firebase credentials, a wallet, a model key or a
merchant session. Use a policy-only manifest containing `version:1` and the exact
origin/reactive/destination chain, contract, reviewed runtime hash and confirmation
fields. The final evidence pack must supply actual values; none exists yet.

```sh
python scripts/reactive_advice.py verify --manifest "$PUBLISHED_POLICY_JSON" \
  --origin-tx "$ORIGIN_TX_HASH" --origin-log "$ORIGIN_LOG_INDEX" \
  --reactive-tx "$REACTIVE_TX_HASH" --reactive-log "$REACTIVE_LOG_INDEX" \
  --callback-tx "$CALLBACK_TX_HASH" --callback-log "$CALLBACK_LOG_INDEX" \
  --output "$NEW_PRIVATE_VERIFICATION_JSON"
```

This contacts fixed public testnet RPCs and verifies canonical receipts, runtime
pins and correlation. It does not pay for inference, sign, broadcast or access a
merchant database. It verifies a time-bounded observation; later reorganizations
remain possible. A successful receipt verification alone does not prove a model
ran or that its recommendation was useful. Check the separately retained model
result, source candidate and private demonstration as well.

## Reproduce local engineering checks

Install the exact canonical `requirements.txt` in an isolated Python environment
and install Playwright Chromium. Use a dedicated loopback PostgreSQL database
named `dealpilot_test`, export its private `TEST_POSTGRES_URL`, and use compatible
PostgreSQL dump/restore clients. Never supply a production URL. Then run:

```sh
PYTHON_DOTENV_DISABLED=1 python -m pytest \
  tests/integration/test_reactive_foreground.py \
  tests/integration/test_reactive_foreground_store.py \
  tests/integration/test_reactive_workspace.py \
  tests/integration/test_reactive_main_registration.py \
  tests/security/test_reactive_platform_activation.py \
  tests/commerce/test_reactive_project_navigation.py \
  tests/commerce/test_reactive_wallet.py \
  tests/commerce/test_reactive_wallet_routes.py \
  tests/security/test_reactive_wallet_rpc.py \
  tests/security/test_reactive_foreground_cli.py \
  tests/security/test_reactive_sample_profile.py \
  tests/security/test_reactive_plan_cli.py \
  tests/integration/test_reactive_sample_catalog.py \
  tests/e2e/test_reactive_wallet_ui.py \
  tests/e2e/test_reactive_workspace_browser.py -q
```

These are real database/browser tests with synthetic chain/model/wallet inputs.
They do not contact a wallet, pay for inference or generate sponsor transactions.
The [pinned local EVM/build instructions](../../../../integrations/reactive/README.md)
separately reproduce contract compilation and authorization/callback tests.
Export the pinned `REACTIVE_LIB` path and put Node22 on PATH (or export its
absolute executable as `REACTIVE_NODE`) to include the genuine offline planning
CLI regression. This regression uses a synthetic deployer and never sends a
network transaction. Missing compiler prerequisites are an explicit test skip,
not evidence that deployment planning passed.

## Private demonstration and actual evidence gates

Follow the [operator guide](../../REACTIVE_LOCAL_OPERATOR.md) for a separate
UTF-8 sample database, existing verified Firebase account and loopback workspace.
Account authentication, current merchant membership and private/no-store responses
are required; a public actor string is not authorization. The original wallet
starts unfunded, and signing remains disabled without a genuinely observed,
reviewed preflight and explicit approval of the exact unsigned plan.

Before a qualifying recording, inspect the actual three chain transaction hashes,
contract addresses, runtime/constructor pins, canonical logs and the linked useful
nonfallback model result. Check grant expiry, source commit and retained run ID.
Do not mistake an SDK-shaped mocked response or RPC connectivity for this evidence.

Replay the same event and restart the worker: no second inference debit should
occur. Show a rejected wallet request, revoked/expired authority, unavailable
provider and persistent REVIEW state honestly. Historical results must remain
labelled without a fresh chain check; invalidated results are withheld.

[Evidence checklist](LIVE_EVIDENCE.md), [test scope](TEST_REPORT.md),
[security limits](SECURITY_NOTES.md), [prior-work disclosure](NEW_WORK.md) and
[recording sequence](DEMO_SCRIPT.md) define the final review. Public repository,
approved video under three minutes and actual form confirmation remain gates;
there is no fabricated submission or public video URL.
