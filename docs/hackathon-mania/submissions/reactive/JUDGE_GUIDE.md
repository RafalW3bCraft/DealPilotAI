# Reactive PriceGuard judge reproduction

Track: **Reactive Meets AI**. This package is under preparation, not yet ready
for submission. Current local runtime source is `cf21614`; the public/deployed
baseline does not include this entire candidate. No deployed addresses or genuine
transaction/model results are supplied until they exist and are verified.

## Useful workflow and authority

A publisher-controlled price-guard signal is observed on Base Sepolia. A Lasna
reactive contract requests the authenticated Unichain Sepolia callback. The worker
checks all three canonical receipts and reviewed runtime pins before one bounded
catalog-grounded model call. The merchant catalog owns price, stock and SKU
authority. The recommendation cannot make purchases or change inventory.

The local demonstration profile contains three clearly labelled synthetic cable
options, not commercial inventory. Real merchants and commercial claims remain
separate. The model can suggest an alternative based on verified event context;
the event's price itself is only an unverified signal.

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
  tests/commerce/test_reactive_wallet.py \
  tests/commerce/test_reactive_wallet_routes.py \
  tests/security/test_reactive_wallet_rpc.py \
  tests/security/test_reactive_foreground_cli.py \
  tests/security/test_reactive_sample_profile.py \
  tests/e2e/test_reactive_wallet_ui.py \
  tests/e2e/test_reactive_workspace_browser.py -q
```

These are real database/browser tests with synthetic chain/model/wallet inputs.
They do not contact a wallet, pay for inference or generate sponsor transactions.
The [pinned local EVM/build instructions](../../../../integrations/reactive/README.md)
separately reproduce contract compilation and authorization/callback tests.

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
