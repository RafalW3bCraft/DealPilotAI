# Architecture and production boundary

## Mission and current system

Help shoppers find relevant merchant products while keeping product facts, cart arithmetic, ownership and payment authorization under deterministic server control. The platform includes Firebase-backed identities, approved merchant organizations, a database catalog shared by the storefront and AI, manual service requests, community and private support. Deployed source and enabled features are a separate release observation; consult the current [release ledger](hackathon-mania/RELEASE_CANDIDATE.md) rather than treating a historical image as the current checkout. See [platform operation](PLATFORM_GUIDE.md) for activation and verification.

## Private account assistance

The protected platform registers `web/order_assistance.py` after the catalog,
orders, services and support dependencies. It resolves the verified shopper actor
server-side and delegates to `commerce/order_assistance.py`. The module projects
only buyer-owned, rail-specific records and reuses existing locked cancellation
and durable support methods. Merchant or platform roles do not make another
shopper's order their purchase.

The `/assistant` page and commerce help icon use these deterministic tools.
Explicitly confirmed return/refund requests create merchant correspondence;
they cannot execute refunds, authorize transfers or change payment/fulfillment.
Stored status is distinct from fresh provider reconciliation. QDay views separate
catalog reference prices from exact atomic invoice units and chain metadata.
Shopping recommendations continue through the existing real-provider AI boundary;
private order records are not included in its prompts.

No new schema, worker, payment activation or implicit role grant is introduced.
CSRF, current verified identity, shared quotas and no-store responses are reused.
Browser state stays in memory; deadline/abort/lifecycle guards prevent stale
responses from reappearing after navigation. See [usage and API](SMART_ASSISTANCE.md).

## Optional Reactive history in the main application

`create_app` can explicitly register the existing private PriceGuard workspace.
`ENABLE_REACTIVE_WORKSPACE` defaults to false. Enabling it requires managed
platform accounts and a separately configured `REACTIVE_HISTORY_DATABASE_URL`.
The history connection authenticates directly as a restricted PostgreSQL LOGIN;
its explicit host, actual server, database and schema must match the platform
directory. The merchant web role keeps its own connection and permissions.

Startup verifies the existing014/016/017 schema and role restrictions without
applying migrations or issuing grants. Failure prevents route registration.
The workspace reuses verified server sessions and current merchant membership;
responses are private, bounded and no-store. Only read routes are installed.
Navigation and the integration page reflect installed routes, not a request's
claimed availability. Nothing starts the foreground model worker or wallet UI.

The separate loopback evaluation launcher retains its explicit registration and
sample restrictions; it disables ambient main-app activation settings. Neither
profile makes a genuine on-chain execution claim from configuration alone.
[Operator and activation guide](hackathon-mania/REACTIVE_LOCAL_OPERATOR.md).

## Core commerce flow

```mermaid
flowchart LR
  Buyer[Browser / buyer session] --> Web[Flask routes + CSRF]
  Web --> AI[AIShoppingService]
  AI --> Provider[Featherless or OpenAI]
  AI --> Catalog[Merchant catalog facts]
  Web --> Cart[CartService / Decimal quotes]
  Cart --> DB[(Durable commerce storage)]
  Web --> Checkout[CheckoutService]
  Checkout --> DB
  Checkout --> PayPal[PayPal Orders v2 sandbox]
  PayPal --> Approval[Human buyer approval]
  PayPal --> Hooks[Signature verification + durable event inbox]
  Hooks --> Retry[Local retry worker]
  Retry --> Checkout
  Merchant[Authenticated merchant] --> Web
  Telegram[Optional Telegram pipeline] --> Amazon[Amazon affiliate referral]
```

## Ownership and boundaries

`ai` owns provider selection, typed output, catalog grounding, relevant fallback and read-only tools. The model proposes SKU ranking and quantities; unrestricted model commercial prose is not displayed. `commerce` owns immutable quote snapshots, pricing policy, checkout state and persistence. `paypal_checkout` owns sandbox-only OAuth and Orders HTTP transport. `web` owns sessions, CSRF, authorization, request validation and view models. The legacy scheduler/pipeline owns optional affiliate discovery; both its execution entrypoints and the scraper enforce configuration flags.

The platform profile reads approved, published tenant catalog rows directly. Owner changes become visible without a restart and runtime seeding is skipped. Stable public offering IDs derive from organization ownership and SKU. The JSON catalog remains a legacy/offline fixture source. Commerce records never use the legacy in-memory deals backend. PostgreSQL uses its native UUID type; SQLite retains string quote IDs.

Browser authentication uses an opaque `__session` token; only its digest is stored
as the lookup key, and its server-side JSON payload is encrypted. Verified Firebase
credentials stay inside that encrypted payload. Role checks derive from server
membership tables. Login rotates the cookie and CSRF token; revocation prevents
inflight requests from resurrecting old sessions. Database quotas are shared
across workers. Account activation remains off on the deployed service.

Community threads and replies are scoped by board, use plain-text rendering,
and require verified-account ownership for writes. Merchant support conversations
are scoped to one shopper and one merchant organization. Reporting shares only
the selected message with the platform owner. Neither community content nor
support messages are supplied to privileged AI/payment tools.

## Financial consistency

One stable request ID identifies each quote/buyer checkout. One persisted capture request ID identifies capture retries. Ownership is checked before replay. A compare-and-set claim prevents simultaneous capture callers. Verified capture persistence, paid attempt state and paid quote state commit in one database transaction. PostgreSQL row locking and SQLite immediate transactions serialize finalization. Terminal order conflicts retain verified financial evidence and an audit alert without inventing a paid receipt.

PayPal is authoritative for remote approval and capture. Ambiguous network outcomes remain reviewable. Creation recovery accepts an original order ID only after authoritative order identity, custom attempt ID, quote reference, amount and currency match. Verified webhooks enter a durable inbox, are claimed atomically, and can recover stale processing claims. External callbacks are configuration-derived.

## Production requirements

This repository does not yet pass production merchant gates. Identity, merchant catalog, versioned migrations, shared sessions/quotas and unpaid stock holds are implemented behind activation controls. Before real commerce, verify their hosted operation with authentic merchant data and reviewed access; bind quotes to payment recipients/orders; consume stock only after verified settlement; retain inventory for ambiguous payment outcomes; exercise hosted backups/restore and monitored workers; and complete fulfillment, refunds, disputes, tax/accounting and an approved live-payment operating process.

Keep the existing service boundaries. Add those capabilities behind them rather than migrating the frontend framework or merging affiliate referrals into merchant checkout. Production readiness requires separate evidence for these gates; a successful sandbox capture is insufficient.

## HTTP interfaces

Checkout start accepts an owned quote ID and returns status, attempt_id, approve_url when available, and an owner-authorized order_url. Paid replay returns HTTP 200; failed/canceled/review outcomes return HTTP 409; HTTP 202 is reserved for unresolved active processing. Merchant recovery accepts paypal_order_id under merchant authentication and CSRF protection.

| Method | Route |
|---|---|
| GET | `/` |
| GET | `/deals` |
| GET | `/users` |
| GET | `/api/stats` |
| GET | `/api/deals` |
| GET | `/api/users` |
| GET | `/api/config` |
| GET | `/api/ready` |
| GET | `/api/health` |
| GET | `/shop` |
| GET | `/api/catalog` |
| GET | `/api/csrf` |
| POST | `/api/ai/recommend` |
| POST | `/cart/quote` |
| GET | `/cart` |
| POST | `/checkout/start` |
| GET | `/checkout` |
| GET | `/paypal/return` |
| GET | `/paypal/cancel` |
| GET | `/orders/<attempt_id>` |
| GET | `/orders/<attempt_id>/status.json` |
| POST | `/merchant/orders/<int:attempt_id>/recover` |
| GET, POST | `/merchant/login` |
| POST | `/merchant/logout` |
| GET | `/merchant` |
| POST | `/webhooks/paypal` |

## Tenant physical quotes and unpaid stock holds

`commerce/tenant_reservations.py` owns a separate immutable merchant/buyer quote
snapshot and inventory-hold ledger. These use 32-character UUID identifiers on
both SQLite and PostgreSQL and never write legacy PayPal paid states. Public
HTTP handlers obtain the actor from the verified server session, validate exact
request fields and require separate consent before holding units.

Physical on-hand stock stays in `tenant_products`. Availability is on-hand
minus active, unexpired holds; services retain their accepting-orders semantics.
Hold insertion and manual stock adjustment lock the same tenant product on
PostgreSQL; SQLite uses immediate write transactions. Composite foreign keys and
a partial unique index bind quote, buyer, organization and SKU, and prevent
stacked active buyer holds. Expiry and cancellation release only unpaid holds
without consuming physical stock. Migration 008 adds tables and indexes.

The platform serves quote review and hold/release pages under `/reservations`.
It does not implement a paid order, merchant payment recipient, capture/stock
consumption, refund or fulfillment. Those operations require a separate reviewed
authority/settlement state machine; uncertain payments cannot use unpaid expiry.
Public platform activation remains gated. See PLATFORM_GUIDE.md for exact flows.

## Tenant goods order lifecycle

`TenantReservations` owns immutable merchant/buyer quotes and unpaid expiring
stock holds. `TenantOrders` transfers an approved hold to an independent order
reservation under the shared product lock. Unsent PREPARED orders retain the
original quote deadline. CREATE_PENDING, AWAITING_APPROVAL, CAPTURE_PENDING and
REQUIRES_REVIEW retain inventory independently of that deadline. No model can
select a payee, override price, claim settlement or authorize a purchase.

The server-injected PayPal sandbox gateway binds one explicitly configured
merchant organization/recipient. Browser requests require verified buyer identity,
CSRF and literal consent. A verified matching provider GET final capture permits
one transactional stock decrement and sale audit. Manual fulfillment is separate
and role/version controlled. Unique provider order/capture IDs prevent proof reuse.
No live-money, refund, dispute or post-dispatch negative-outcome release adapter
is enabled. [Recovery rules](PAYMENT_RECONCILIATION.md) apply before activation.
