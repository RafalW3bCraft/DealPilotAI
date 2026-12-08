# QDay wallet checkout — optional, not hosted

The protected browser workflow connects the canonical held goods quote to
`QDayOrders`. It remains disabled by default. It has not been enabled at
`ifdeal.tech`, and no genuine invoice payment is claimed. The supplied buyer
wallet's observed funding is documented separately in
[funding evidence](evidence/qday_wallet_funding_2026-11-28.json).

## Buyer and merchant workflow

1. An approved merchant publishes authentic physical goods through `/workspace`.
   An affiliate referral is not merchant inventory. Services use a separate
   manually fulfilled request workflow; this QDay rail currently supports goods.
2. The buyer signs into the verified account, reviews a merchant quote and
   explicitly approves its expiring inventory hold under `/reservations`.
3. Only held quotes with current, operator-approved merchant token terms show
   the QDay link. The page and challenge recheck eligibility, active policy and
   canonical scope before requesting a wallet signature. No fixed USD/tUSD8
   conversion is assumed.
4. Connect an EIP-1193 wallet on Aevum Testnet, chain **44005**. The wallet signs
   a readable ERC-191 control challenge, bound to the exact quote and current
   opaque server session. It is not payment consent. No key is collected.
5. The prepared invoice displays its payer, distinct merchant recipient, router,
   exact integer tUSD8 units, six decimals, policy epoch and deadline. The buyer
   explicitly consents before instructions are released. This persists a
   pending financial order before returning calldata.
6. **Two separate wallet prompts** authorize exact token allowance and invoice
   payment. The page checks network/account, invoice ID/protocol, parties,
   calldata, amounts and expiry. Permission events for the same initial account
   are supported; actual account/network changes invalidate instructions.
   Concurrent button events and repeat attempts within the page are blocked.
7. A returned transaction hash is only submitted, never paid. The buyer invokes
   server reconciliation, which independently verifies receipt, transaction,
   logs, block, confirmations and reviewed runtime pins before recording PAID
   and debiting stock exactly once. Uncertainty retains the stock claim.
8. `/qday/orders` shows a bounded account/organization-scoped list. Merchant
   staff record actual manual fulfillment; the buyer records completion only
   after delivery. Staff cannot authorize the buyer's wallet payment. Revoked
   membership and cross-organization access are denied. Lists omit wallet proof,
   browser session and consent credentials.

Cancellation or expiry releases only unsent prepared orders. Instructions
already released cannot be revoked by browser controls; after a lost response,
check the wallet and reconcile before considering a retry. Reloading permits
another explicit attempt, which can consume test gas even if the contract
rejects duplicate settlement. No automatic transaction retry is implemented.

## Protected routes

All routes require a freshly resolved verified account. JSON writes require the
shared database session, CSRF and account/session quotas. The server derives
identity and session binding; the client cannot supply them.

| Route | Action |
|---|---|
| `GET /qday/quotes/<quote>` | Eligible buyer-held quote, or existing QDay invoice redirect |
| `POST /api/qday/quotes/<quote>/wallet` | `{address}`: readable control challenge |
| `POST /api/qday/quotes/<quote>/proof` | `{proof_id, signature}`: independently verify control |
| `POST /api/qday/quotes/<quote>/order` | `{proof_id}`: atomic order preparation, no calldata |
| `GET /qday/orders/<order>` | Buyer-only immutable invoice and recovery page |
| `GET /api/qday/orders/<order>` | Buyer-only historical state; not a fresh chain check |
| `POST /api/qday/orders/<order>/authorize` | `{consent: true, consent_digest}`: persist exact consent, return unsigned instructions |
| `POST /api/qday/orders/<order>/reconcile` | `{tx_hash}`: fresh authoritative verification |
| `POST /api/qday/orders/<order>/cancel` | `{}`: cancel only an unsent order |
| `GET /qday/orders` | Minimal buyer/current-merchant fulfillment list |
| `POST /api/qday/orders/<order>/fulfillment` | `{state, version, reason}`: authorized audited transition |

Responses are non-cacheable with strict security headers. Proof/reconciliation
reads share persistent per-actor (10/minute) and global (30/minute) quotas.
Each request has at most twelve allowlisted read RPC calls, a 20-second **soft**
elapsed budget and a 1 MiB response cap. The official RPC transport uses a
five-second socket inactivity timeout. Slow trickles can exceed elapsed bounds;
hosting/worker capacity and request limits remain operational requirements.
Late results are rejected. There is no server broadcast method.

## Operator configuration and packaging

`.env.example` documents `ENABLE_QDAY_TESTNET_CHECKOUT=false` and
`QDAY_CHECKOUT_MANIFEST`. Neither the buyer address nor a private key belongs in
global signing configuration. The existing ignored `.env` is unchanged.

Enabling requires non-demo mode, managed platform schema, verified shopper
accounts, HTTPS origin and `ENABLE_MERCHANT_CHECKOUT=true`. This last flag is a
master new-checkout prerequisite; QDay also has its separate switch. PayPal's
`ENABLE_TENANT_PAYPAL_SANDBOX` remains independent and defaults off. Turning off
the QDay flag removes these routes; preserve a compatible internal reconciliation
path and financial history during any emergency shutdown. Never release pending
stock merely because routes are disabled.

Use a server-only bounded JSON manifest (version 1) with exactly these fields:

```text
version: 1
chain_id: 44005
asset_contract_address: 0x456569838f1d43009A91ebA4263147Afd7233483
policy: {router, runtime_sha256, token_runtime_sha256, min_confirmations}
merchant_terms: {canonical organization UUID: {SKU: {recipient, unit_amount, product_version}}}
```

This is a schema description, not a ready activation file. Values must come from
actual merchant approval and an independently reviewed deployment. Prices are
positive integer token units, versions must match the current published product,
recipients must differ from the buyer/router, and confirmations must be at least
twelve. Unknown/duplicate fields, oversize input and alternative networks/assets
are rejected. At most 100 organizations and 100 total product records are allowed.
The factory verifies existing schemas and the active shared policy; it never
migrates or publishes a policy. Public checkout uses only the official RPC URL.

Build the optional runtime from a committed allowlisted source bundle:

```bash
podman build -f deployment/Dockerfile --build-arg INSTALL_QDAY_VERIFIER=true \
  -t dealpilot-qday:<candidate> <runtime-source-bundle>
```

The default image profile omits the optional verifier. The `qday` profile in
canonical `requirements.txt` pins its dependencies; the Docker build generates
a temporary projection with the original core plus QDay packages. Do not build/upload secrets,
private notes, local databases, `node_modules`, or the repository history.

## Remaining activation and submission gates

Follow [goods accounting/migration requirements](QDAY_GOODS_ORDERS.md). Still
required: authentic merchant goods and distinct recipient/token price approval;
reviewed token implementation/proxy and router deployment/runtime pins; shared
policy publication; explicit PostgreSQL migrations, hosted role/grants and
restore/cutover with old-worker exclusion; operational canonicality monitoring
and authorized review resolution; hosted wallet journey and actual buyer-approved
testnet payment with correlated receipt. Owner operations now separately counts
QDay review flags, including historically PAID records; this is not monitoring
or resolution. No live-money readiness or submission completeness is certified.

## Reproduction and evidence classification

Install pinned canonical `requirements.txt`, plus Chromium
using `python -m playwright install chromium`. Set `TEST_POSTGRES_URL` only to an
isolated disposable database named `dealpilot_test`:

```bash
python -m pytest -q tests/integration/test_qday_checkout_http.py \
  tests/e2e/test_qday_checkout.py tests/e2e/test_qday_wallet_connection.py \
  tests/e2e/test_qday_wallet_controls.py tests/security/test_qday_checkout_config.py \
  tests/security/test_qday_rpc_budget.py
```

The complete browser journey uses local HTTPS, actual PostgreSQL and real local
ECDSA signatures. Firebase identities, offerings, wallet prompts/transactions and
RPC settlement data are synthetic. These are deterministic integration/browser
results, **not** genuine wallet payment or hosted evidence. See the current
[test ledger](TEST_EVIDENCE.md) for exact candidate results and limitations.

Protocol references: [QDay setup](https://qday.io/builder-challenge),
[EIP-1193 events](https://eips.ethereum.org/EIPS/eip-1193),
[ERC-191](https://eips.ethereum.org/EIPS/eip-191),
[MetaMask readable signing](https://docs.metamask.com/metamask-connect/evm/reference/json-rpc-api/personal_sign/).
