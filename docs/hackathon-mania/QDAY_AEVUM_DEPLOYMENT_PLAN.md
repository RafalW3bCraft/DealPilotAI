# QDay Aevum router deployment plan — unsigned, reviewable

**Status:** preparation only. No broadcast, no hosted activation, no genuine
payment. Public `ENABLE_QDAY_TESTNET_CHECKOUT` remains off until separately
approved after authentic offering terms and post-deploy verification.

Official sources rechecked 10 December 2026 UTC:

- [Builder challenge](https://qday.io/builder-challenge) — submissions close
  **11 December 2026, 08:00 UTC** (still open at this checkpoint).
- [DoraHacks event](https://dorahacks.io/hackathon/qday/detail) — same cutoff;
  portal showed submission window open (“1 day left”).
- Track: **Invoice Payments**. Proposed title: **DealPilotAI — Verified Merchant Invoices**.

## Network pins (read-only verified)

| Field | Value |
|---|---|
| Chain | Aevum Testnet |
| Chain ID | `44005` / `0xabe5` |
| RPC | `https://rpc-test.qday.info` |
| Explorer | `https://explorer-test.qday.info` |
| tUSD8 | `0x456569838f1d43009A91ebA4263147Afd7233483` |
| Decimals | `6` |

Fresh bounded RPC at this checkpoint (buyer
`0x8C885F09623149d94771F79a9bc3E316a8b5889C`):

- `eth_chainId` → `0xabe5`
- block ≈ `5339950` (`0x517b2e`)
- native balance → **1 tQDAY**
- tUSD8 `balanceOf` → **5 tUSD8**
- token `decimals` → `6`, code present
- `eth_gasPrice` → **1 gwei** (`0x3b9aca00`)
- pending nonce → `0`

Buyer address is **not** the merchant recipient. Never request a private key.

Evidence file:
[qday_aevum_prep_2026-12-10.json](evidence/qday_aevum_prep_2026-12-10.json).

## Contract under review

- Source: `integrations/aevum/contracts/QDayInvoicePayments.sol`
- No admin, upgrade, custody or withdrawal surface
- Constructor requires chain `44005` and nonzero code at published tUSD8
- Buyer separately approves exact allowance, then calls `pay(...)`

## Reproduce the unsigned plan (local only)

Requires Node 22 and the pinned `integrations/aevum` dependencies. This command
compiles, estimates create gas on a disposable local EDR chain, writes ignored
artifacts, and prints JSON. It **refuses** `--broadcast` / `--deploy` / `--send`.

```bash
npm --prefix integrations/aevum ci --ignore-scripts
node scripts/plan_qday_deploy.cjs > /tmp/qday-unsigned-deploy-plan.json
PYTHON_DOTENV_DISABLED=1 python -c \
  'from integrations.aevum.deployment_plan import load_unsigned_plan; print(load_unsigned_plan("/tmp/qday-unsigned-deploy-plan.json")["gas"])'
```

Bounded test-gas review ceiling encoded in validation: recommended create cost
must stay ≤ **0.05 tQDAY** at the assumed gas price (1 gwei unless a fresh
read-only observation changes it). Typical local estimate is far below that.

## Operator wallet deployment steps (explicit approval required later)

Do **not** execute until Art approves spend/sign for this exact plan:

1. Confirm offering path (physical owned item **or** reviewed digital extension),
   merchant organization UUID, integer tUSD8 `unit_amount`, delivery/test terms,
   and a **distinct** merchant recipient public address.
2. Use a deployer EOA you control. Prefer separating deployer, buyer and
   merchant recipient unless you deliberately reuse roles.
3. MetaMask (or equivalent): network Aevum Testnet `44005`, official RPC.
4. Deploy creation bytecode from
   `integrations/aevum/artifacts/QDayInvoicePayments.json` with the plan’s
   recommended gas limit. Constructor takes **no** arguments.
5. Record create tx hash, block, contract address. Independently
   `eth_getCode` and recompute `runtime_sha256`.
6. Independently hash published tUSD8 runtime at receipt block and latest.
7. Build a server-only checkout manifest only after those pins and merchant
   terms exist. Schema is in [QDAY_WALLET_CHECKOUT.md](QDAY_WALLET_CHECKOUT.md).
8. Prepare migrations `011`–`013`, restricted DB roles and restore drill. Do not
   flip public checkout flags without a separate activation approval.

## Offering gate (manual)

Current QDay commerce path requires **physical** `offering_type` with active
stock. Existing website-source and digital-kit drafts are **services** with
`stock=0` and must not be relabeled. Choosing the website kit means implementing
and reviewing digital-offering payment support first.

## What this plan is not

- Not a deployed router address
- Not settlement or fulfillment authority
- Not permission to enable public QDay checkout
- Not a DoraHacks submission
