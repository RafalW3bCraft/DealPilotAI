# When an operation needs review

## Stock mismatch
Stop new promises for the disputed item. Compare actual controlled stock with
active reservations and audited movements. Use the authorized stock-adjustment
workflow with a reason; do not overwrite inventory through CSV or startup fixtures.

## Unknown payment outcome
Keep the hold/order in its review state. Preserve the original request and
idempotency reference. Reconcile through the provider's authoritative record;
never issue a new charge just because a browser timed out. A spreadsheet entry
or browser-provided transaction hash is not settlement evidence.

## Duplicate request or replay
Reuse the existing request record where its identity and contents match. Escalate
conflicting references; do not create another fulfillment or debit to resolve it.

## Delivery dispute
Record the buyer's concern and the actual delivery reference. Keep payment,
fulfillment and dispute states separate. Do not claim an automatic refund or
shipment. Follow the provider-specific reviewed procedure with authorized staff.

## Account or data concern
Restrict the affected access and contact the named operator. Do not ask for a
buyer's password, verification link or wallet secret. Preserve only necessary,
redacted evidence for the approved support and incident process.
