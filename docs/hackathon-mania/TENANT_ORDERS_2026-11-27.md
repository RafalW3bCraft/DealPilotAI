# Tenant sandbox orders and manual fulfillment

Source: `aea7e7dec693f710be674071cbd7ebec171e7542`, branch `hackathon-mania`.
This is implemented local engineering, not genuine PayPal capture evidence or
public payment activation. Final source `5347144` includes this checkpoint and subsequent header/SDK fixes;
it is deployed as revision `dealpilotai-staging-00018-xel` with the public gates off.

## Working behavior

An authenticated buyer reviews a server-priced merchant quote, explicitly holds
goods, then separately prepares an order. Preparation transfers that unpaid
hold atomically to a tenant-bound order reservation. Its original quote deadline
remains authoritative until dispatch. Unsent abandoned orders expire; dispatched
or ambiguous outcomes retain inventory without relying on that deadline.

Only the buyer can dispatch or capture, with explicit CSRF-protected consent.
The server injects the sandbox gateway and the single approved organization's
merchant ID; the browser cannot select a recipient, amount, currency or payer
identity. Persistent order-based create/capture request IDs and state claims
prevent concurrent dispatch. A lost create response requires manual review;
there is no automatic replacement request after the provider idempotency window.

Before marking PAID, an authenticated provider GET must identify the exact order,
one purchase unit, merchant ID, reference/custom/invoice IDs, exact Decimal amount
and currency, and one final COMPLETED capture. A capture POST or browser token
alone cannot settle the order. The stock decrement, unique capture reference,
sale event and order transition commit together. Unknown outcomes retain stock;
read-only reconciliation can recover a completed capture without sending another.

Manual fulfillment is independent: UNFULFILLED → PROCESSING → READY → DELIVERED
by organization owner/operator, then COMPLETED by the buyer. Each transition
requires the current version and an audit note. These are human assertions of
work actually performed, not carrier tracking or automatic shipping evidence.
Viewers may inspect their organization's orders but cannot transact or fulfill.

## Configuration and routes

Defaults remain disabled. Explicit activation requires all account/managed
schema/HTTPS gates plus `ENABLE_TENANT_PAYPAL_SANDBOX=true`, the existing sandbox
client credentials, `TENANT_PAYPAL_ORGANIZATION_ID`, and
`TENANT_PAYPAL_MERCHANT_ID`. The intended sandbox app/merchant binding must be
checked by the operator before activation. Legacy checkout's disable switch is
also respected. No live-money endpoint is supported by this adapter.

Migration `009_tenant_goods_orders.sql` is additive and preserves migration008
and existing quotes/holds. Use the existing explicit migration command against
the intended database. This checkpoint did not migrate the hosted database.

Pages: `/goods-orders` and `/goods-orders/<id>`. Protected JSON mutations:

- `/api/goods/quotes/<id>/order`: literal `consent: true` only.
- `/api/goods/orders/<id>/dispatch` and `/capture`: literal consent only.
- `/api/goods/orders/<id>/reconcile` and `/cancel`: empty object only.
- `/api/goods/orders/<id>/fulfillment`: state, version and non-sensitive reason.

`python scripts/platform_admin.py expire-prepared-orders` cleans at most 1000
expired unsent orders in the explicitly selected database. Read-time stock
availability already excludes them. It never expires dispatched payments.
There is no hosted scheduling configured yet.

## Final verification

At `5347144`:972 passed, 5 skipped, 28 warnings;86.70% overall line coverage,88.57%
for the new order service. Fresh local image and no-traffic/promoted domain
checks pass. A local schema 9 PostgreSQL dump/restore recovered an ambiguous order
in a new process, one sale event/decrement and zero provider mutations. This is
not a hosted restore or real provider settlement. See
[evidence](evidence/tenant_orders_2026-11-27.json).

The initial order code commit `f1586f7` did not stage its new SQL file; follow-up
`aea7e7d` included it before any image build/deployment. The final archive verifies
migration 009 is present. No incomplete intermediate image was deployed.

## Executed verification and independent review

- First acceptance run failed because the new service did not exist.
- 47 focused checks passed with real disposable PostgreSQL and mobile Chromium,
  using synthetic catalog data and identity/payment doubles.
- A complete run before the final configuration/view refinements passed
  947 tests, skipped five opt-in provider probes, with 26 warnings in 180.54s.
- Final source's additional/focused service, route and configuration run:
  39 passed. Compilation, dependency consistency, full Ruff and diff checks pass;
  core pinned dependency audit reports no known vulnerabilities.
- The separately executed independent review found no confirmed material defect
  in the previous account/hold scope (69 focused checks). It found and verified
  repairs for pre-dispatch retention, ordinary reconciliation disabling capture,
  and the initially missing browser preparation control in this new slice.
  Reviewer reran 29 focused service/route checks; parent executed PostgreSQL and
  browser cases. This is a scoped code review, not a production certification.
- PostgreSQL races cover single dispatch, capture versus reconciliation with one
  decrement/sale event, cancellation versus dispatch, and expiry versus dispatch.
  Negative checks cover spoofed fields, wrong recipient/amount/currency/order,
  reused capture IDs, extra captures/units, wrong approval URLs and tenant roles.

## Remaining release gates

Authentic merchant catalog/rights/prices, real shared-session sign-in, operator
recipient verification, hosted migrations, genuine buyer-approved sandbox capture
and signed webhook/restart evidence remain missing. No new provider call was
made for these tests. Refund/dispute workflows, shipping-address operations,
post-dispatch safe negative-outcome release, retention/privacy policies and
operational reconciliation remain engineering work. Do not enable public payments
merely because this local suite passes. Sponsor settlement evidence is unchanged.

The implementation uses existing `PayPalClient` Orders v2 methods verified against
the [official Orders API](https://developer.paypal.com/api/orders/v2), including
its [published schema](https://developer.paypal.com/api/orders/v2/schema.json).
