# Application API reference

This index describes the current local source. Route installation depends on the
configured platform/payment profile; it is not a claim that the hosted revision
exposes every endpoint. [Deployment acceptance](hackathon-mania/RELEASE_CANDIDATE.md)
is tracked separately.

## Account and order help

The maintained schemas, ownership rules and usage examples are in
[Smart account assistance](SMART_ASSISTANCE.md#api-and-boundaries). These routes
require the existing verified server session and JSON CSRF protection:

| Method / path | Purpose |
|---|---|
| `GET /assistant` | Private account tools page; anonymous visitors go to sign-in |
| `POST /api/assistant/help` | Bounded own-record overview or stored status and guidance |
| `POST /api/assistant/orders/<kind>/<id>/cancel` | Explicit eligible cancellation using current state/version |
| `POST /api/assistant/orders/<kind>/<id>/support` | Retry-safe merchant review request for a return/refund |

Use `GET /api/csrf` in the same browser session, then the `X-CSRF-Token` header
for writes. Never send a password, Firebase credential, wallet secret or someone
else's cookie to these APIs. The server derives the principal; an `actor` field,
merchant role or known order ID cannot grant buyer access.

Responses distinguish invalid/currently unavailable actions (400), missing
authentication (401), denied ownership/CSRF (403), payment review (409), shared
request limits (429) and unavailable merchant support (503). Do not automatically
retry a cancellation after an uncertain response: fetch current status first.
Retry merchant correspondence with the same key and unchanged content. Neither
success response means that a refund, transfer, shipment or fresh chain check ran.

## Public resources and existing workflows

`GET /tools` lists five original free resources in the local candidate.
`GET /tools/<slug>/download` selects a fixed allowlist entry, verifies its bounded
ZIP content against a pinned SHA-256 and returns an attachment. Unknown slugs
return404; missing/corrupted resources return503. There is no purchase promise.

Existing domains remain documented in [Platform guide](PLATFORM_GUIDE.md),
[Payment reconciliation](PAYMENT_RECONCILIATION.md),
[QDay wallet checkout](hackathon-mania/QDAY_WALLET_CHECKOUT.md) and
[Reactive workflow](hackathon-mania/REACTIVE_WORKFLOW.md). Their configuration,
authorization and external-evidence gates still apply. This page is an index,
not a new API version or an exhaustive route-discovery certificate.
