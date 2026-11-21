# Delivery checkpoint — 2026-11-20

## Verdict

Production: **blocked**. Merchant pilot: **blocked**. No sponsor submission is represented as ready. A completion percentage would imply verified acceptance criteria that do not yet exist for every program; use the explicit gates below instead. Earlier release reports are historical and must not be treated as checks of this revision.

## Source-grounded findings

| Capability | Classification | Evidence and open gate |
|---|---|---|
| Merchant account and tenant catalog | Partially implemented | `commerce/merchant_accounts.py`, `commerce/merchant_catalog.py`, `web/merchant_identity.py`. Legacy orders, payments and inventory are not fully tenant-scoped; accounts do not authorize a multi-merchant pilot. |
| Catalog, quotes, checkout | Partially implemented | `commerce/catalog.py`, `commerce/cart_service.py`, `commerce/checkout_service.py`. `web/commerce_routes.py` denies `/checkout/start` outside demo because inventory authority is not tenant-safe. |
| PayPal | Implemented but externally unverified on this revision | Checkout code models retries, ambiguous outcomes and reconciliation; buyer-approved capture and a genuine signed webhook are unresolved in `docs/release/RELEASE_GATE_MATRIX.md`. No live-money readiness claim. |
| AI recommendations | Partially implemented | `ai/` and `/api/ai/recommend`; catalog and deterministic quote controls exist. A current genuine model-backed end-to-end purchase was not verified. |
| CMC market reference | Verified read-only API access | `integrations/coinmarketcap/market.py`, `web/market_references.py`; server-side stable IDs and fresh exact prices are references, not checkout rates. A BTC call succeeded at 2026-11-20 17:42:10 UTC against baseline `76c0b1d`; ID 1, source timestamp 17:41:02 UTC. Key and price not recorded. No merchant adoption or contest eligibility established. |
| Telegraph | Partially implemented / external gate | `integrations/telegraph/`; real settled intelligence purchase, independent provider-consumption verification and durable delivery recovery remain missing. Spending remains fail-closed. |
| Aevum | Partially implemented | `integrations/aevum/`; network transfer verification is not invoice-specific wallet authorization or a demonstrated genuine testnet checkout. |
| Reactive | Partially implemented | `integrations/reactive/`; local contract tests do not prove a live source event, reactive execution and destination callback. |
| Cortensor | Partially implemented | `integrations/cortensor/`; echo diagnostics do not establish a genuine model-backed OpenMinion run. |
| Operations and security | Partially implemented | `.github/workflows/ci.yml` covers the branch, but remote CI for this candidate, hosted deployment, historical credential revocation and live recovery remain unverified. |

The historical database credential must be confirmed revoked by its owner; do not print or attempt to use it. The previous CMC key exposure requires provider-side rotation confirmation.

## Current increment

CMC's 1008 minute limit now waits at least 60 seconds; daily/monthly allowance exhaustion (1009/1010) blocks new requests in the current service instance until an operator verifies the plan reset and restarts the process. Unknown or non-JSON HTTP 429 responses receive bounded backoff. Existing fresh cached references remain available until their original expiry. This control is **in-memory per process**, not shared across workers or durable across restarts; configure upstream distributed rate limiting before a pilot. A restart clears the hold and must not be used to bypass an exhausted quota. The UI currently uses a generic rate-limit message; it does not distinguish an exhausted allowance from a transient limit.

The [CMC error guide](https://coinmarketcap.com/api/resources/how-to-handle-coinmarketcap-api-errors-and-rate-limit--responses/) distinguishes minute, daily, monthly and IP limits. Unit tests use synthetic responses, not intentionally exhausted live credits. The focused CMC tests passed; see [test evidence](TEST_EVIDENCE.md).

## Next gates

1. Verify BCH registration and controlling participation rules before starting its integration; organizer schedule says the build ends November 22, 14:00 UTC.
2. Complete merchant inventory and payment isolation before enabling pilot checkout. Obtain owner confirmation for credential revocation.
3. For Telegraph, obtain approved test funding/access and implement authenticated consumption and settlement verification before claiming a purchase.
4. For CMC, confirm campaign key status and new-integration eligibility; prepare a reproducible browser demo and evidence. Publication, social posting and final submission require the relevant authorization.
