# Architecture and authority

```mermaid
flowchart LR
  W[Explicit foreground worker] --> D[Bounded discovery and durable correlation]
  D --> V
  F[PostgreSQL worker fence and retained grant] --> W
  O[Origin event] --> R[Lasna reactive contract]
  R --> C[Destination callback]
  O --> V[Read-only receipt correlation]
  R --> V
  C --> V
  V --> A[Current merchant permission and inference grant]
  A --> J[Atomic PostgreSQL claim and quota]
  J --> M[Grounded model and authoritative catalog]
  M --> H[Retained recommendation or unavailable/review]
  H --> P[Private verified-session workspace]
```

An event price is an unverified signal. The merchant owns price, stock and SKU
authority; the model proposes advice only. No arrow dispatches a payment,
changes inventory or grants fulfillment. Duplicate or interrupted dispatch never
automatically reinvokes the model. RPC, reviewed immutable deployments, trusted
actor/grant construction and a single retained database remain trust boundaries.

The separate loopback sample profile uses its own PostgreSQL database and labels
all sample offerings as not for sale. A private SQLite wallet journal records
reviewed unsigned intents, nonces and uncertain browser sends; it is not the
application settlement ledger. Its privileged preflight/receipt methods are never
HTTP endpoints. Hosted commerce and public payment controls are unchanged.
