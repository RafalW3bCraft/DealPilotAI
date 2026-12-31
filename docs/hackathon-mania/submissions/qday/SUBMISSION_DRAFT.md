# DoraHacks copy — current-candidate draft

Complete [release gates](SUBMISSION_CHECKLIST.md) before submission. This copy
describes current local execution truthfully; prepared text is not eligibility
or genuine TestNet settlement. Replace pending fields only with verified facts.

## Title

DealPilotAI — Verified Merchant Invoices

## Track

Invoice Payments

## Tagline

Buyer-approved stablecoin invoices binding merchant quotes to exact payment
terms, independent verification and separate fulfillment.

## Description

DealPilotAI turns a merchant quote into an auditable tUSD8 invoice on an
Aevum-oriented commerce architecture. Catalog prices and stock remain server-owned.
The buyer proves wallet control, reviews immutable terms and explicitly consents
before receiving unsigned wallet instructions.

QDayInvoicePayments binds invoice nonce, buyer, merchant, token, amount, deadline,
network and router into one commitment. The buyer separately approves exact
allowance and payment. Independent verification checks transaction, receipt,
events, runtime pins, canonical block and confirmations before atomically recording
settlement and one stock debit. A browser-submitted hash alone never means paid.

Merchant processing, readiness, delivery and buyer completion are separate from
payment. Uncertain outcomes retain stock for reconciliation. Tenant authorization,
CSRF, durable evidence and replay controls support the workflow.

The sample uses Cedar Lane Desk Co. (TESTNET DEMO MERCHANT), Faux Desk Plant
SKU DP-PLANT-008 and separately specified1 tUSD8terms. Sample stock is simulated;
test tokens are not revenue. Existing Flask/identity/catalog functionality is
disclosed; QDay-specific additions are identified in NEW_WORK.md.

## Verified execution scope

Local protocol/contract, PostgreSQL, signatures and browser controls are exercised
with synthetic wallet/RPC/identity boundaries. Read-only Aevum/token observations
and an unsigned deployment plan are recorded. Genuine Aevum router deployment
and invoice settlement are pending and are not claimed here.

## Differentiation and stack

Invoice-specific commitments and deterministic commerce accounting replace blind
trust in arbitrary transfers or submitted hashes. USD catalog prices and agreed
test-token terms remain separate. Python/Flask/Jinja, PostgreSQL/SQLAlchemy,
Firebase-backed identity, Solidity 0.8.39, pinned OpenZeppelin and EIP-1193 wallets.
AI assistance is catalog-bound and has no payment authority. Offline ranking
footage is deterministic, not evidence of live inference.

## Final fields requiring actual artifacts

- Exact public candidate/commit: pending publication approval.
- Working demo/runnable package: pending candidate acceptance.
- Video URL: pending final recording/upload.
- Router/deployment transaction: pending approved deployment and verification.
- Invoice payment transaction/receipt: pending genuine TestNet execution.
- Team eligibility/registration/finalist attendance: operator confirmation.

Canonical repository:<https://github.com/RafalW3bCraft/DealPilotAI>. Its existing
remote does not include every current local change. No final demo/video/BUIDL
URL or submitted-entry confirmation is invented.
