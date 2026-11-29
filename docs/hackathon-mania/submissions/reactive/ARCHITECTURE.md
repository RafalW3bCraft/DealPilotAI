# Architecture and authority

```mermaid
flowchart LR
  O[Origin event] --> R[Lasna reactive contract]
  R --> C[Destination callback]
  O --> V[Read-only receipt correlation]
  R --> V
  C --> V
  V --> A[Current merchant permission and inference grant]
  A --> J[Atomic PostgreSQL claim and quota]
  J --> M[Grounded model and authoritative catalog]
  M --> H[Retained recommendation or unavailable/review]
```

An event price is an unverified signal. The merchant owns price, stock and SKU
authority; the model proposes advice only. No arrow dispatches a payment,
changes inventory or grants fulfillment. Duplicate or interrupted dispatch never
automatically reinvokes the model. RPC, reviewed immutable deployments, trusted
actor/grant construction and a single retained database remain trust boundaries.
