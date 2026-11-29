# Architecture

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Existing Flask application
    participant L as Durable experiment ledger
    participant F as Official Flagsmith SDK and instance
    B->>A: Recommendation + CSRF + optional budget
    A->>F: Evaluate pseudonymous identity
    F-->>A: Enrolled experiment and assigned variant
    A->>L: Persist assignment and opaque render token
    A-->>B: Catalog-grounded cards and presentation metadata
    B->>A: Render acknowledgment + CSRF
    A->>L: Atomic exposure claim
    A->>F: Native SDK exposure event
    B->>A: SKU/quantity quote request + CSRF
    A->>A: Persist authoritative quote
    A->>L: Atomic conversion claim
    A->>F: Native SDK cart_quote_created
```

Prices, inventory, authority and payment state remain in existing commerce
services. The experiment does not authorize purchases. Local SQLite is separate
from hosted merchant storage; actual PostgreSQL tests exercise migration and race
constraints. Flagsmith's built-in PostgreSQL warehouse is a real evaluation sink.
