# Implemented capabilities and activation work

Scope: Invoice Payments packaging, local verification and reusable media.
No chain writes, token spending, hosted changes or checkout activation.

| Capability | Source | Verification boundary |
|---|---|---|
| Quote/stock hold | `commerce/tenant_reservations.py` | Local database and concurrency |
| Quote/session wallet proof | `commerce/quote_wallet_proofs.py`, `integrations/aevum/wallet_proofs.py` | Local signatures; synthetic identities |
| Consent and order | `commerce/qday_orders.py` | Disposable PostgreSQL authorization/atomicity |
| Invoice router | `integrations/aevum/contracts/QDayInvoicePayments.sol` | Pinned compile/local EVM; not deployed |
| Unsigned deployment | `scripts/plan_qday_deploy.cjs`, `integrations/aevum/deployment_plan.py` | Local gas estimate, not current network fee guarantee |
| Receipt validation | `integrations/aevum/invoice_protocol.py` | Adversarial synthetic RPC |
| Durable replay/dispatch | `integrations/aevum/journal.py`, `router_dispatch.py` | Local restart/concurrency |
| Wallet UI and inspection | `web/qday_checkout.py`, `static/js/qday_checkout.js` | Local HTTPS/Chromium; synthetic wallet/RPC |

## Packaging plan

1. Preserve current work; check actual source, official rules and evidence.
2. Refine architecture, judge narrative, disclosure and evidence classification.
3. Capture labeled local-test visuals and prepare2–4 minute narration.
4. Generate audio through the requested ElevenLabs plugin if its tools are exposed;
   otherwise retain the exact script and explicit generation blocker.
5. Run compilation, lint, dependency consistency, focused protocol/security/
   PostgreSQL/browser checks, secret scan and diff/package review; record results.
6. Hand off deployment, verification, activation and publication/upload gates.

## Sample terms

Faux Desk Plant /`DP-PLANT-008`, Cedar Lane Desk Co. (TESTNET DEMO MERCHANT);
USD 9.99sample display price, separately agreed1 tUSD8=1,000,000 atomic.
Addresses are in [offering terms](OFFERING_TERMS.md). The 100 units in the JSON
fixture are simulated catalog stock, not verified physical goods. No public
listing or physical delivery promise is created by this package.

## In progress

Reviewed Aevum deployment/runtime evidence; actual tenant/product/version mapping
and merchant policy; candidate migrations/roles/restore; activation approval;
genuine allowance/payment/settlement/restart proof. Final video/public links and
submission follow these gates. [Checklist](SUBMISSION_CHECKLIST.md).
