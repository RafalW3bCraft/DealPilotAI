# Invoice commerce architecture

Implemented boundaries below are exercised locally; public Aevum activation is
pending. The [visual diagram](assets/architecture.svg) is explanatory artwork,
not a transaction record.

```mermaid
flowchart LR
  M[Merchant catalog] --> Q[Immutable quote and stock hold]
  Q --> I[Session-bound wallet proof and invoice]
  I --> C[Explicit buyer consent]
  C --> W[Unsigned allowance and payment instructions]
  W --> U[Buyer wallet]
  U -. activation pending .-> R[Aevum invoice router]
  R -. genuine evidence pending .-> V[Independent verifier]
  V --> P[Atomic receipt, payment and stock]
  P --> F[Separate manual fulfillment]
```

## Authority and data

- `web/qday_checkout.py` derives the actor from the verified server session;
  writes enforce CSRF, current tenant membership and shared quotas.
- Tenant catalog/reservations own prices, versions and holds. Legacy JSON is an
  isolated sample, not commercial inventory. USD totals never establish a token rate.
- `commerce/qday_orders.py` binds merchant organization, product version, integer
  tUSD8 amount, payer, recipient, policy epoch and expiry. Consent/pending state
  commits before calldata is released.
- `integrations/aevum/invoice_protocol.py` emits exact unsigned approval/payment
  instructions. Wallet control proof is separate from consent and wallet approval.
  The server does not collect keys or broadcast in this flow.
- `QDayInvoicePayments.sol` binds chain/router/token, nonce, payer, merchant,
  amount and deadline into a commitment. Duplicate commitments revert; exact
  token debit/credit are checked. No administrator, upgrade or withdrawal surface.
- Independent verification checks transaction, receipt, events, calldata, runtime
  pins, canonical block and confirmations. The public manifest requires at least 12.
  A submitted hash remains unverified until these checks pass.
- Receipt, PAID and one stock debit commit atomically. Retained evidence is
  distinguished from fresh chain observation. Contradictions require review.
- Uncertain authorized payments retain stock for reconciliation. Only unsent
  prepared orders may expire/cancel safely. Manual processing/delivery and buyer
  completion remain separate from payment; no automatic shipment or refund claim.

## Operations

Explicit schema/policy preparation, restricted roles, backups/restore and a
compatible recovery candidate are activation gates. An older PayPal-only binary
is not a safe rollback after QDay financial rows exist. Preserve history.

The draft manifest still has an undeployed router placeholder. Public checkout
stays off. Exact routes/recovery limits: [wallet guide](../../QDAY_WALLET_CHECKOUT.md)
and [goods boundary](../../QDAY_GOODS_ORDERS.md).
