# DealPilotAI — invoice payments on Aevum

**Submission draft, not ready to submit.** Track: Invoice Payments.

DealPilotAI is a governed merchant commerce application. This event-period
work adds invoice-specific token-payment commitments and independent server
observations, keeping catalog prices and financial authority outside the model.
The pre-existing Flask application, identity and catalog are disclosed dependencies.

Use the [recording and evidence walkthrough](DEMO_SCRIPT.md) after activation
gates pass. It is a plan for a genuine run, not a completed demonstration.

The new protocol is implemented and tested on a local EVM. It has **not** been
deployed to Aevum, connected to a public wallet workflow or used for a genuine
tUSD8 payment. The live staging site is not a working QDay payment demonstration.

The internal PostgreSQL goods adapter now supports atomic PayPal/QDay quote
exclusion, separately approved integer token terms, session-bound wallet proof,
durable buyer consent, receipt/stock settlement and manual fulfillment permissions.
Independent review ran **47 local signature/PostgreSQL/restore tests plus 5
adversarial probes**, with synthetic RPC only. [Implementation and activation
limits](../../QDAY_GOODS_ORDERS.md). A genuine read-only balance check confirmed
the operator's buyer wallet has **1 tQDAY and 5 tUSD8**; this is not a purchase.
[Funding evidence](../../evidence/qday_wallet_funding_2026-11-28.json).

The optional protected browser workflow is implemented in source **efdc841**:
canonical held quote → readable wallet-control proof → exact persisted consent →
separate unsigned allowance/payment prompts → independent server reconciliation →
scoped manual fulfillment. **175 tests pass in the optional exact-source CI job**, with real
PostgreSQL/signatures/TLS Chromium and synthetic identity/wallet/RPC data.
The final MVCC repair additionally passed 66 affected local tests and independent
race probes. [Code CI](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46130534505).
Unsupported merchant terms are rejected before signing. This is not a genuine
wallet purchase or hosted activation. See [wallet guide](../../QDAY_WALLET_CHECKOUT.md).

## Source and reproduction

- Contract: [QDayInvoicePayments.sol](../../../../integrations/aevum/contracts/QDayInvoicePayments.sol).
- Durable internal reservation: [router_dispatch.py](../../../../integrations/aevum/router_dispatch.py),
  tested locally with same-ID concurrency/restart guards; no broadcast/settlement.
- Wallet plan and verifier: [invoice_protocol.py](../../../../integrations/aevum/invoice_protocol.py).
- Internal goods financial boundary: [qday_orders.py](../../../../commerce/qday_orders.py).
- Exact architecture, safeguards, local setup, dependency notices and remaining
  activation gates: [protocol guide](../../QDAY_INVOICE_PROTOCOL.md).
- Python adversarial tests: [protocol cases](../../../../tests/commerce/test_aevum_invoice_protocol.py).
- Compiler/local-chain/cross-language checks: [contract checks](../../../../tests/commerce/qday_contracts.cjs).

## Required before a judge can reproduce the qualifying flow

- [ ] Registration and all participant eligibility requirements confirmed.
- [ ] Review and approved deployment on Aevum Testnet; authentic address and runtime.
- [ ] Persisted actor-bound invoice, atomic dispatch and shared replay protection.
- [ ] Buyer-owned wallet review, exact approval and actual payment workflow.
- [ ] Real tUSD8 receipt/event/block evidence matched to the invoice exactly once.
- [ ] Pending/failure/retry/restart and merchant receipt workflows verified.
- [ ] Working interface or packaged application, genuine demo and security notes.
- [ ] Public source/new-work disclosure and completed submission form.
- [ ] Representative available for the organizer's December 15 live demo if selected.

Official [requirements and UTC deadline](https://qday.io/builder-challenge):
December 11, 2026 at 08:00 UTC. The organizer requires core work during its build
window; adding a token to an existing product alone does not qualify. This draft
does not establish participant eligibility, final qualification or a submitted entry.
