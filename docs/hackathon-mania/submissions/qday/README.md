# DealPilotAI — invoice payments on Aevum

**Submission draft, not ready to submit.** Track: Invoice Payments.

DealPilotAI is a governed merchant commerce application. This event-period
work adds invoice-specific token-payment commitments and independent server
observations, keeping catalog prices and financial authority outside the model.
The pre-existing Flask application, identity and catalog are disclosed dependencies.

The new protocol is implemented and tested on a local EVM. It has **not** been
deployed to Aevum, connected to a public wallet workflow or used for a genuine
tUSD8 payment. The live staging site is not a working QDay payment demonstration.

## Source and reproduction

- Contract: [QDayInvoicePayments.sol](../../../../integrations/aevum/contracts/QDayInvoicePayments.sol).
- Durable internal reservation: [router_dispatch.py](../../../../integrations/aevum/router_dispatch.py),
  tested locally with same-ID concurrency/restart guards; no broadcast/settlement.
- Wallet plan and verifier: [invoice_protocol.py](../../../../integrations/aevum/invoice_protocol.py).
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
