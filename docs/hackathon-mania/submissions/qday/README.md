# DealPilotAI — Verified Merchant Invoices

**Track: Invoice Payments · Local package prepared; actual Aevum execution pending.**

DealPilotAI connects a merchant quote to an exact tUSD8 invoice while preserving
buyer approval and server-owned commercial facts. The invoice commitment and
independent verification boundary distinguish an order payment from an arbitrary
token transfer. Merchant fulfillment stays separate from settlement.

## Implemented product capabilities

- Immutable merchant quotes and expiring stock holds.
- Quote/session-bound wallet ownership proof, separate explicit buyer consent,
  and exact unsigned allowance/payment instructions.
- Original `QDayInvoicePayments` router with invoice-specific commitments,
  expiry, replay protection and exact token debit/credit checks.
- Independent transaction/receipt/log/runtime/block verification and durable,
  atomic receipt/payment/stock handling; uncertain outcomes retain their claims.
- Account/tenant-scoped order inspection and manual fulfillment controls.
- Protocol, local contract, PostgreSQL, signature and browser regression coverage.

The pre-existing Flask, identity, AI/catalog and commerce foundation is disclosed
in [NEW_WORK.md](NEW_WORK.md). AI assistance has no price or payment authority.

## Prepared TestNet scenario

| Field | Sample terms |
|---|---|
| Merchant | Cedar Lane Desk Co. (TESTNET DEMO MERCHANT) |
| Offering | Faux Desk Plant / `DP-PLANT-008` |
| Catalog display | USD 9.99; 100 **simulated** fixture units |
| Agreed test invoice | 1 tUSD8 = 1,000,000 atomic units; not a USD conversion |
| Merchant recipient | `0xacA92E438df0B2401fF60dA7E4337B687a2435DA` |
| Buyer used in preparation | `0x8C885F09623149d94771F79a9bc3E316a8b5889C` |
| Network/asset | Aevum 44005; official six-decimal tUSD8 |

[Offering terms](OFFERING_TERMS.md) and [draft manifest](checkout_manifest.draft.json)
are reviewable preparation. Stored sample stock and a generated organization UUID
are not evidence of actual physical goods or an approved tenant deployment.
No commercial listing or physical delivery is promised by this package.

## Demo-tested locally

Fresh Python 3.14.9: **463 passed, zero failed/skipped**, including **21 browser
cases**; real disposable PostgreSQL and cryptographic signatures, with synthetic
identity/wallet/RPC boundaries. Local EDR contract/ABI/replay checks, unsigned
planner, compilation, configured Ruff and dependency consistency pass.
Read-only observations confirm chain 44005, official token code and six decimals.
These are not a genuine deployed router or paid invoice.

Five labeled local app captures and three editorial card/diagram PNGs are provided,
plus the SVG, self-contained slide deck, exact 385-word narration and estimated
subtitles. Invoice captures use the existing SKU-1 / 2 tUSD8 regression fixture,
not an executed plant invoice. See [test report](TEST_REPORT.md) and
[asset captions/provenance](assets/README.md).

**ElevenLabs audio is not generated:** the connected plugin's permissions are
confirmed, but this session exposes no generation tools. The operator requested
plugin-only generation; no API fallback or imitation audio was used.

## Judge and submission material

- [Official rules/eligibility](RULES.md)
- [Architecture](ARCHITECTURE.md) · [implementation](IMPLEMENTATION.md)
- [New-work disclosure](NEW_WORK.md) · [scoped security review](SECURITY_NOTES.md)
- [Exact local results](TEST_REPORT.md) · [judge reproduction](JUDGE_GUIDE.md)
- [2–4 minute recording script](DEMO_SCRIPT.md) · [narration/visual assets](assets/README.md)
- [Paste-ready current-candidate form text](SUBMISSION_DRAFT.md)
- [Final release checklist](SUBMISSION_CHECKLIST.md)

## Remaining activation and submission work

1. Operator-controlled router deployment and independent Aevum runtime verification.
2. Actual organization/catalog/version/policy mapping; accepted migrations, roles,
   restore/recovery and candidate configuration; separate activation approval.
3. Genuine buyer-approved allowance/payment, authoritative settlement, repeated
   reconciliation and restart evidence. No such transaction is claimed here.
4. ElevenLabs generation when tools are available; final evidence-matched recording,
   operator-approved public candidate/CI/media links and actual form submission.

Public checkout remains disabled by the existing activation policy; this pass
changes no runtime flags. The hosted site is not a verified QDay demonstration.
Source remains local, with inherited uncommitted preparation. Existing remote CI
and public source are not exact-candidate acceptance for these changes.

Official [deadline and requirements](https://qday.io/builder-challenge):
**11 December 2026 at 08:00 UTC**, checked 10 December. The operator reports form
access; participant eligibility and a submitted-entry receipt remain unverified.
If selected, a member must attend the 15 December 06:00 UTC live Demo Day.

## Canonical source and operational references

- [Router source](../../../../integrations/aevum/contracts/QDayInvoicePayments.sol)
- [Unsigned planning and receipt verification](../../../../integrations/aevum/invoice_protocol.py)
- [Durable dispatch](../../../../integrations/aevum/router_dispatch.py)
- [Commerce settlement boundary](../../../../commerce/qday_orders.py)
- [Wallet workflow](../../QDAY_WALLET_CHECKOUT.md) · [protocol guide](../../QDAY_INVOICE_PROTOCOL.md)
- [Unsigned deploy plan](../../QDAY_AEVUM_DEPLOYMENT_PLAN.md) · [operator deployment review](METAMASK_DEPLOY.md)
- [Historical browser/CI checkpoint](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46130534505)
- [Current packaging evidence](../../evidence/qday_submission_packaging_2026-12-10.json)
