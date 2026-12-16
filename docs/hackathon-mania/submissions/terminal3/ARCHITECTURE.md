# One quote, one budget comparison

The shopping assistant can recommend a product, but cannot extract a buyer’s purchasing limit. The buyer chooses one fixed quote for comparison. An authorized agent would receive only the answer for that quote. It cannot place an order.

```mermaid
flowchart TD
    A[Buyer with verified site session] --> B[Held quote in merchant catalog]
    B --> C[Review price, agent and deadline]
    C --> D[(PostgreSQL site consent)]
    C --> E[Withdraw consent]
    E --> D
    D -. Requires verified owner session .-> F[Member and organization grants]
    F -. Requires verified access .-> G[Reserve bounded credits and recheck authority]
    G -. Attested provider adapter pending .-> H[Private WASI check]
    H -. Authenticated receipt required .-> I[Reconcile and recheck before showing answer]
```

**Solid paths** run in the local review configuration. **Dotted paths** require provider integration. The [compiled component test](../../../../tests/integration/test_terminal3_component_postgres.py) joins local Flask consent, PostgreSQL dispatch and the actual guest binary. It supplies synthetic host permissions and receipts. The SDK grant validator has separate controlled tests. The website never starts an invocation.

| Boundary | Invariant | Code |
|---|---|---|
| Website | A fresh verified login sees its own held quote. Review binds the merchant, item, price, quantity, agent, hold end and current browser session. | [Routes](../../../../web/terminal3_review.py) · [Quote](../../../../commerce/terminal3_procurement.py) |
| Consent | Changing the quote or agent invalidates permission. Withdrawal remains possible after expiry. | [Consent service](../../../../commerce/terminal3_consent.py) |
| Identity | Recheck the original subject, node session, nonce, website session and consent before reading a narrow owner grant. No browser-supplied DID can establish identity. | [Owner session](../../../../integrations/terminal3/owner_session.mjs) · [Grant review](../../../../integrations/terminal3/member_delegation.mjs) |
| Credit journal | A durable claim reserves a maximum. Revalidate before sending. An interrupted attempt requires authenticated read-only recovery. | [Dispatcher](../../../../commerce/terminal3_dispatch.py) |
| Private policy | Only the owner may store or forget a policy. Check uses a fixed commitment and authenticated host context. | [WASI source](../../../../integrations/terminal3/procurement-vault/src/lib.rs) |

The website stores neither the budget nor an agent credential in the consent record. A local consent, an SDK observation or a positive comparison cannot authorize checkout. See [the data map](PRIVATE_DATA_FLOW.md) and [the release decision](FINAL_RELEASE_GATE.md).
