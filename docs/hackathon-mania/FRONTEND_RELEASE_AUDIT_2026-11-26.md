# Frontend and release audit — 2026-11-26

Scope: targeted source and browser review of the deployed storefront, assistant,
merchant workspace, platform overview, market panel, configuration and current
release records. This is not a line-by-line review of every repository file or an
independent penetration test. The repository has substantially more integration,
legacy and test code that still requires review.

## Shoppers

- `templates/shop.html`, `static/checkout/checkout.js`: inline and popup
  assistants use `/api/ai/recommend`. Live Featherless inference on the deployed
  domain was verified at the preceding checkpoint. Outputs are grounded in the
  server catalog; the AI has no payment authority. A browser regression exposed
  and now covers stale product-selection controls across the popup, inline view
  and catalog. Checkout remains unavailable in public staging.
- `templates/cart.html`, `templates/checkout.html`, `templates/order_status.html`:
  existing browser tests exercise local fake payment and recovery boundaries;
  they are not a genuine buyer-approved payment or signed webhook.
- `templates/platform.html`: the public overview names the unavailable owner and
  crypto features; it must be kept aligned with deployment flags.

## Owners and integrations

- `templates/merchant_workspace.html`, `web/merchant_identity.py`, and
  `commerce/merchant_catalog.py` implement local tenant-scoped catalog creation
  and stock adjustments. Public staging keeps accounts disabled because trusted
  ingress rate limiting and storefront/checkout tenant integration are missing.
  The workspace catalog does not drive public prices or inventory.
- `templates/market_references.html`, `web/market_references.py`: authenticated,
  read-only CMC references are implemented behind a disabled staging flag. They
  are neither a crypto checkout nor a settlement price. Other sponsor code and
  claim-level blockers are tracked in [BLOCKERS.md](BLOCKERS.md) and the
  [eligibility matrix](ELIGIBILITY_MATRIX.md).
- Legacy dashboard, affiliate and bot entrypoints have not received a complete
  function-level review in this checkpoint. See the prior release audit and
  remaining evidence in [PRODUCTION_AUDIT.md](PRODUCTION_AUDIT.md).

## Readiness decision

Public staging demo: available with known limits. Merchant pilot: blocked on
identity ingress controls, tenant-owned checkout/inventory, recovery and
operations. Live-money production: blocked on verified PayPal capture/webhooks,
reconciliation, credentials rotation confirmation, tenant isolation and release
security/operations evidence. No selected hackathon is marked submission-ready:
actual sponsor runtime/settlement and eligibility requirements remain open as
specified in the acceptance registry and eligibility matrix. A green test is not
settlement evidence.

## Documentation organization

The root hackathon changelog was moved into `docs/`; its internal link and the
root README reference were updated. Root `README.md` stays in place. Project-local
ECC skill files and the Reactive package README remain alongside their respective
software because tooling and package context depend on those locations. Historical
records have not been rewritten to claim current outcomes.

## Next audit slices

1. Trace tenant and inventory authority from merchant account to quote, capture,
   webhook and fulfillment; add negative cross-tenant and concurrent-order tests.
2. Verify distributed ingress abuse controls and owner onboarding before enabling
   accounts. No production credential or public ingress bypass should be used.
3. Trace all frontend navigation and errors on desktop/mobile, including legacy
   pages and accessibility; review remaining functions against their tests.
4. Verify sponsor protocol and genuine runtime evidence for each event before
   changing its readiness status; separately verify deadlines and eligibility.

## Official submission gates rechecked

- [Telegraph rules](https://hackathon.telegraphprotocol.com/rules): Apps &
  Agents must buy intelligence for a useful task; main deadline December 1,
  23:59 UTC. No paid purchase is verified here.
- [QDay challenge](https://qday.io/builder-challenge): a complete tUSD8
  payment flow on Aevum Testnet is required by December 11, 08:00 UTC. No
  verified qualifying payment is recorded.
- [Reactive announcement](https://blog.reactive.network/reactive-omni-buildathon-thirty-days-to-find-out-what-one-second-buys/):
  event ends December 5; the deployed event-to-callback loop remains unproven.
- [Cortensor #5](https://docs-v2.cortensor.network/ecosystem/hackathon-5/):
  meaningful OpenMinion runtime and model-backed execution remain unverified.
- [CMC round](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/):
  project-specific originality and other submission evidence remain unresolved.

The other events' eligibility and controlling cutoffs remain as recorded in the
eligibility matrix; no assumption of an open submission implies eligibility.
