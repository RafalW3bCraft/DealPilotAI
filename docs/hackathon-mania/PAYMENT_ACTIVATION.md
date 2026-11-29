# Payment activation and genuine evidence

The operator selected **QDay TestNet wallet checkout** on 2026-11-28. This is the
next activation target, not an authorization to invent merchandise, fund a
wallet, deploy an unreviewed contract or enable live-money payments. The current
public checkout controls remain off while the financial engineering gates below
are unresolved. PayPal's existing adapter supports sandbox only.

The opt-in protected QDay [wallet workflow](QDAY_WALLET_CHECKOUT.md) is now
implemented in source `efdc841`. Its control proof, exact consent, browser prompts,
settlement and manual fulfillment pass local tests with synthetic wallet/RPC
data. Public activation, real merchant token terms and genuine payment remain
separate gates; no hosted switch or environment was changed.

## Prepare a useful, authentic invoice

An approved merchant must publish authorized goods or manually delivered services
through `/workspace`; the platform owner reviews the merchant at `/owner`.
Supply a description/scope, price/currency, stock for goods and delivery terms.
For tUSD8, approve an explicit token-denominated amount and recipient; an external
USD market reference is not an executable settlement rate.

Amazon affiliate listings are external referrals. They cannot become merchant
stock or a QDay invoice for an Amazon purchase. `scraper.py` remains disabled by
the execution policy. Amazon's [official Creators onboarding](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/onboarding)
requires API registration/credentials in addition to an Associates account. All
three configured Creators credential fields were absent at this checkpoint.
Do not fabricate an offer, expiry, discount or permission to fulfill an item.

## Prepare the test wallet

**Funding confirmed:** on 2026-11-28, the operator supplied a dedicated public
buyer address; read-only RPC at block 4,326,196 confirmed **1 tQDAY and 5 tUSD8**.
[Evidence](evidence/qday_wallet_funding_2026-11-28.json). No signature or invoice
payment was performed. The next operator input is an authentic approved offering,
its explicit token price and a distinct merchant recipient, not another faucet
claim. A connected or funded address is not proof of wallet control.

The public endpoint needs no API credential. Local ignored `.env` uses the
existing supported variable only:

```dotenv
AEVUM_RPC_URL=https://rpc-test.qday.info
```

Chain ID and asset identity are deliberately pinned in
`integrations/aevum/config.py`; do not invent environment overrides for them.
Do not put buyer addresses, seeds or signing keys into global environment fields.
An actor's selected wallet belongs to its verified scoped session/order flow.
`AEVUM_INVOICE_DB` is legacy local observation history, not the hosted journal;
preserve any existing path and data. No environment flag can complete the missing
financial workflow. Setting the public RPC does not enable checkout or change
the hosted configuration.

In MetaMask, choose the network selector, **Add network**, then **Add a network
manually**. Enter the [official parameters](https://wiki.qday.info/guide/start/add-network):

| Field | Value |
|---|---|
| Network | QDay Aevum |
| Chain ID | 44005 |
| RPC | https://rpc-test.qday.info |
| Explorer | https://explorer-test.qday.info |
| Currency | tQDAY |

Use a dedicated externally owned test wallet; never paste a private key or seed
into the website, terminal arguments, repository or chat. Follow the organizer's
[Aevum setup](https://qday.io/builder-challenge): add chain 44005, then claim test
gas and tUSD8 through the linked [official faucet](https://faucet.qday.info).
If that web faucet rejects a new address for lacking Ethereum mainnet holdings,
the organizer FAQ documents an alternative: verified members of its linked
official Discord can use `/faucet` with their public address in `#faucet` once
for 1 tQDAY and 5 tUSD8. This operator used that route successfully. The FAQ says
mainnet holdings are unnecessary; do not purchase mainnet assets to work around
the discrepancy. The wiki's on-chain faucet requires initial gas and cannot
bootstrap an entirely empty wallet.
The organizer publishes tUSD8 at
`0x456569838f1d43009A91ebA4263147Afd7233483`, six decimals. A testnet balance is
not real revenue. Share only the public address and whether funding succeeded.

If the token is not visible in the extension, open the token section's menu,
choose **Manage tokens → Add custom token**, paste the published contract address,
then choose **Next → Import**. On mobile use the token section's **+** button and
**Custom token**. See [MetaMask's current token guide](https://support.metamask.com/manage-crypto/tokens/how-to-display-tokens-in-metamask).
Let the wallet retrieve its metadata;
the independently checked precision is six decimals. Keep the buyer wallet and
merchant recipient distinct: the invoice contract rejects self-payments. Copy the
buyer account's public `0x...` address using the wallet's account-copy button.
For a new operator, provide the public address and result of the faucet claim,
not a password or API key. Wallet connection/signing is not yet exposed
by the public application.

The new wallet-proof verifier does not support Anjoman-style smart wallets.
Its short-lived signature proves control for specified terms, not permission to
transfer funds. The actual wallet must separately show and approve exact token
allowance and payment transactions.

## Complete before public QDay activation

The [internal goods boundary](QDAY_GOODS_ORDERS.md) now implements atomic
cross-rail conversion, exact token consent, settlement/stock accounting and
manual fulfillment under local PostgreSQL tests. The protected HTTP/wallet
adapter is implemented locally but not hosted-migrated or enabled. It does not
settle the existing experimental invoice journals.

1. Supply authentic offerings and merchant-approved recipient/token terms;
   validate the existing protected routes with that actual configuration.
2. Review the token implementation and original router build; deploy only after
   an explicit deployment plan and authorization. Record the actual address and
   code hash; no address is currently fabricated or configured.
3. Provision reviewed PostgreSQL journal/proof grants, migration and legacy cutover;
   run an isolated hosted restore/restart drill without overwriting current data.
4. Validate the implemented wallet UI on the hosted candidate and complete
   operational reconciliation and reorg review/resolution.
   Keep uncertain outcomes retained; connectivity/observation probes never mean PAID.
5. Execute the authorized capped TestNet journey below and independently review
   its correlated evidence and negative cases before promoting activation.

## Genuine evidence checklist

- Record exact source SHA, environment, UTC time, sanitized command, network,
  token/router code identity and canonical platform invoice/quote relationship.
- Shopper signs a scoped wallet-control message and separately approves the
  exact test token allowance/payment. Record genuine transaction identifiers.
- Server independently checks canonical transaction/receipt/block, sender,
  recipient, token, atomic amount, invoice event/calldata and confirmation policy.
- Persist settlement and immutable evidence exactly once. Repeat/replay must not
  consume stock twice. Restart and reconcile; test interrupted responses and
  reorganization handling. Record failures as failures.
- Demonstrate an actual merchant outcome without claiming automatic shipment or
  services delivered. Publish only sanitized proof, never signatures/cookies/keys.

Fresh PayPal sandbox OAuth succeeded, and real Aevum RPC returned the expected
chain/token metadata. These are connectivity/metadata results only: no transfer,
capture, verified settlement or genuine paid sponsor workflow occurred.

## Reproduce read-only chain metadata

This bounded command performs no signing, approval, deployment or transfer:

```bash
PYTHON_DOTENV_DISABLED=1 python - <<'PYCODE'
import hashlib
from integrations.aevum.config import DEFAULT_RPC, TUSD8
from integrations.aevum.rpc import JsonRpc, require_aevum_chain
rpc = JsonRpc(DEFAULT_RPC, timeout=10)
print("chain:", require_aevum_chain(rpc))
block = rpc.call("eth_getBlockByNumber", ["latest", False])
code = rpc.call("eth_getCode", [TUSD8, block["number"]])
print("token runtime SHA256:", hashlib.sha256(bytes.fromhex(code[2:])).hexdigest())
print("decimals:", int(rpc.call("eth_call", [{"to": TUSD8, "data": "0x313ce567"}, block["number"]]), 16))
print("block still canonical:", rpc.call("eth_getBlockByNumber", [block["number"], False])["hash"] == block["hash"])
PYCODE
```

Retain the exact UTC time, revision and output. This demonstrates network/token
metadata only. Code hashes and zero standard proxy slots do not establish token
source safety or completed settlement. The explorer source page was inaccessible
through the web tool at this checkpoint; implementation review remains open.

## Owner operational review

`/owner/operations` and `/api/owner/operations` show approved/pending stores,
published offerings, payment-state counts, requires-review orders and expired
session/quota/unpaid-hold/unsent-order backlogs. Both require the verified
platform-owner role and return `Cache-Control: no-store`. Reports use SELECTs
only, contain aggregate counts and do not certify readiness or authorize payments.
Do not infer authentic inventory, provider settlement or active monitoring from
a count. Reloaded counts can differ as concurrent requests complete.

Existing internal commands require an explicitly selected `COMMERCE_DATABASE_URL`:

```bash
python scripts/platform_admin.py cleanup-expired
python scripts/platform_admin.py expire-inventory-holds
python scripts/platform_admin.py expire-prepared-orders
```

The latter two are bounded to 1,000 eligible records per run. Cleanup removes
expired session/quota records; inventory commands address unpaid holds/unsent
prepared orders only. None retries a payment. Never release uncertain payment
inventory by age or delete guest-cutover/financial history. Scheduling, alerts,
hosted restore, refunds/disputes/shipping, incident/privacy/support procedures and
historical credential-revocation confirmation still require completion.
