# Before publishing

- [ ] Merchant application is approved; the editor belongs to that organization.
- [ ] Every SKU is unique; existing records use their current optimistic version.
- [ ] Titles, scope, images/links and rights notes are accurate and reviewed.
- [ ] Prices/currency are merchant-approved; no AI-generated settlement rate is used.
- [ ] Physical stock is real and accounts for current reservations.
- [ ] Services describe the actual work and confirmed manual delivery arrangements.
- [ ] CSV preview passes for all rows; errors are fixed before committing any row.
- [ ] No spreadsheet formula cells or customer/credential data were imported.
- [ ] The public store shows the intended reviewed items and hides drafts.
- [ ] A support contact and cancellation/refund procedure have been agreed.

Publishing an offering does not enable a payment rail. Settlement, buyer consent,
recipient, idempotency and recovery must pass that rail's separate acceptance.
