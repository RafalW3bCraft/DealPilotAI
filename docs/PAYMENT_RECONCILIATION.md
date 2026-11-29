# Tenant sandbox payment recovery

This describes the implemented `commerce/tenant_orders.py` workflow in source
`5347144`. Public accounts and tenant payments remain disabled. It does not
establish genuine PayPal capture, webhook delivery or production readiness.

| Local state | Meaning | Permitted recovery |
|---|---|---|
| PREPARED | Buyer transferred an approved hold to an unsent order | Buyer may cancel; original quote deadline still releases stock |
| CREATE_PENDING | Create authority persisted before the provider request | Retain stock; never send an unbound replacement payment |
| AWAITING_APPROVAL | Provider order and trusted sandbox approval link persisted | Buyer approves at PayPal, then explicitly requests capture; read-only refresh preserves this state |
| CAPTURE_PENDING | Buyer capture authority persisted before provider mutation | Retain stock; use authenticated provider GET reconciliation |
| REQUIRES_REVIEW | Remote outcome or evidence is ambiguous/invalid | Retain stock; reconcile the stored provider reference, never trust a browser assertion |
| PAID | Exact matching completed provider capture independently verified | Stock consumed once; manual fulfillment remains separate |
| CANCELED | Unsent prepared order canceled/expired | No provider mutation occurred through this workflow |
| EXPIRED, displayed | Prepared order passed its immutable deadline | Stock is already available; bounded cleanup persists cancellation |

## Operator procedure

1. Open the order as its shopper or an authorized member of that merchant
   organization. Platform ownership alone does not grant order visibility.
2. Inspect payment state, provider order ID and capture ID in `/goods-orders`.
   Treat missing IDs or inconsistent evidence as unresolved.
3. Use **Reconcile payment status** when a provider order reference exists.
   This performs a provider GET; it never starts a capture or resends a payment.
4. Only one purchase unit, exact stored recipient/reference/custom/invoice IDs,
   exact currency/amount and one final COMPLETED capture can settle. Stock,
   capture uniqueness, sale audit and PAID transition commit together.
5. If the create response was lost before storing a provider ID, preserve the
   order and its request ID for provider/operator investigation. The current
   code has no automatic unknown-create recovery or replacement dispatch.
6. Do not edit the database to release an unknown payment. Post-dispatch negative
   outcome release, refunds and disputes still require implementation and
   genuine provider verification. A timeout is not proof that no payment exists.

Prepared-order cleanup is explicit and bounded to 1000 records:

```bash
# COMMERCE_DATABASE_URL must already select the intended database privately.
python scripts/platform_admin.py expire-prepared-orders
```

Read-time stock calculations already exclude expired unsent orders. This command
cannot expire CREATE_PENDING/CAPTURE_PENDING/REQUIRES_REVIEW payments.

Manual fulfillment follows UNFULFILLED → PROCESSING → READY → DELIVERED, then
buyer-confirmed COMPLETED. Each action requires the current version and audit
note. Record only work actually performed; these states are not shipping-carrier
proof, payment evidence or permission to reveal customer information.

## Rollback restriction

The recorded older revision is safe only while account/tenant-payment activation
is off and no new tenant payment orders have been created. After activation,
rollback images must understand retained tenant orders. An older hold-only image
would not subtract pending orders from availability. Never remove financial
records or downgrade schema to make rollback appear successful.

Actual scopes, the separate independent review, PostgreSQL races and local
dump/restore/new-process evidence are in
[the checkpoint](hackathon-mania/TENANT_ORDERS_2026-11-27.md). No hosted restore or
real provider settlement is claimed by those doubled tests.
