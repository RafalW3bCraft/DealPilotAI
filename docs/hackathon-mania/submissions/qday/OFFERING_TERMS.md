# QDay Invoice Payments — operator-selected sample terms

**Status:** reviewable sandbox terms for Aevum Testnet only.
**Not** a real-money seller, registered company claim, or public checkout activation.
**Not** a deploy or payment authorization.

Recorded: 10 December 2026 UTC · Branch `hackathon-mania`

## 1. Chosen physical SKU

| Field | Value |
|---|---|
| SKU | `DP-PLANT-008` |
| Title | Faux Desk Plant |
| Catalog source | `config/merchant_catalog.json` |
| Catalog USD price | `9.99` USD (catalog display only; **not** the tUSD8 settlement amount) |
| Currency | USD |
| Sample catalog stock | `100` simulated fixture units; not verified physical inventory |
| Version | `1` |
| Source | `MERCHANT` |
| Active | `true` |
| Offering type | physical (schema default; not a service/digital kit) |
| Listing provenance | In-repository sample text; this does not establish ownership or availability of physical plants |

**Why this sample:** It exercises the existing physical-goods schema without
misclassifying a digital kit. The in-repository record is an active `MERCHANT`
fixture in category `decor`, with USD9.99 and100simulated units. These stored
values do not establish real stock, merchant ownership or a published tenant
listing. The generated organization UUID must be mapped to an actual approved
isolated candidate organization before activation. This package publishes no
commercial offering and promises no physical plant delivery.

## 2. Demo merchant organization (test/sandbox only)

| Field | Value |
|---|---|
| Display name | **Cedar Lane Desk Co. (TESTNET DEMO MERCHANT)** |
| Purpose | Sandbox/demo merchant for QDay Invoice Payments submission testing |
| Demo organization UUID | `940d95b3-8234-4d68-a907-5eafb5148975` |
| Claim | **None.** This is a generated demo label, not a real registered company or real-money seller. |

## 3. Exact tUSD8 test price (test tokens only)

Settlement uses separately approved integer token units. The USD catalog price is
**not** converted at a market rate.

| Field | Value |
|---|---|
| Human amount | **1 tUSD8** |
| Atomic `unit_amount` | **1000000** (`1 × 10^6`, six decimals) |
| Asset | `0x456569838f1d43009A91ebA4263147Afd7233483` |
| Buyer balance context | Observed **5 tUSD8**; 1 tUSD8 leaves headroom for a failed/retry attempt |
| Revenue claim | None — test tokens only |

## 4. Delivery / test fulfillment terms

Aligned with existing QDay manual fulfillment controls
(`commerce/qday_orders.py` / tenant fulfillment states):

1. A verified router payment may settle the invoice to **PAID** and debit stock
   exactly once after independent reconciliation.
2. Fulfillment remains a **separate** merchant-controlled lifecycle:
   `UNFULFILLED` → `PROCESSING` → `READY` → `DELIVERED` → buyer `COMPLETED`.
3. **Test delivery** means: after PAID + successful verification, an authorized
   merchant operator manually marks fulfillment states in `/qday/orders`. No
   automatic shipment, courier, or postal claim is implied by payment alone.
4. A test-state `DELIVERED` entry is still simulated fulfillment, not evidence
   of real-world shipping. Never use a manual state change as proof of delivery.
5. Returns / refunds: **N/A** for this Aevum testnet demo invoice.
6. A `review_required` flag blocks fulfillment until authorized resolution.

## 5. Merchant recipient public address

| Field | Value |
|---|---|
| Buyer (NOT recipient) | `0x8C885F09623149d94771F79a9bc3E316a8b5889C` |
| Merchant recipient | **`0xacA92E438df0B2401fF60dA7E4337B687a2435DA`** |
| Status | Operator-supplied 10 December 2026; format OK; distinct from buyer; must not equal the future router. Read-only Aevum check: 0 tQDAY / 0 tUSD8 (receiving does not require prefunding). |

Do **not** use the buyer address or the router contract address as recipient.

## 6. Reviewable draft artifacts

- Human terms: this file
- Machine draft: [checkout_manifest.draft.json](checkout_manifest.draft.json)
- Wallet deploy steps: [METAMASK_DEPLOY.md](METAMASK_DEPLOY.md)
- Checklist: [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md)

The draft is **not** a loadable activation manifest: `router` remains
`ROUTER_CONTRACT_ADDRESS_AFTER_DEPLOY`. Public `ENABLE_QDAY_TESTNET_CHECKOUT`
stays false until a separate activation approval after deploy verification.
