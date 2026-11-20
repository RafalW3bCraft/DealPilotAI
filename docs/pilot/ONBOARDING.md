# Invited pilot onboarding — not yet enabled

The current identity and catalog APIs are an isolated foundation. Full tenant-scoped
quotes, orders, payments, background events and reconciliation must pass cross-tenant
and migration tests before inviting merchants to a checkout pilot.

After that gate: provision an owner through `scripts/provision_merchant.py` with a
password entered interactively. Deliver invitations manually through an approved
channel; the application does not send mail. Accept the single-use invitation,
log in for the selected organization, fetch a fresh CSRF token, and verify the role.
Import a small owned catalog through `/api/merchant/catalog/import`; export it back
and compare prices, currencies, versions and stock. Existing product imports preserve
stock; use the audited stock-adjustment endpoint for changes.

Test a viewer's denied edit, another organization's denied access and a revoked
session. Run only labeled sandbox scenarios. Demonstrate last-unit contention,
rejection, pending/review recovery and verified payment receipts. Confirm a named
merchant contact for stock disputes and payment reconciliation.

Do not collect live customer data, promise production availability, create public
signup, enable subscription billing or process live funds at this stage.
