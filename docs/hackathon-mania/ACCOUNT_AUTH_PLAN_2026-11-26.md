# Account implementation — current checkpoint

This is the current account plan. Earlier notes are preserved in
[account history](../archive/2026-11-27/ACCOUNT_AUTH_HISTORY.md).

## Implemented locally

- Firebase verified-email registration, recovery and server-session adapter.
- One opaque `__session` browser cookie; encrypted database payloads; fixed
  one-hour expiry; rotation of session ID and CSRF at login; database revocation
  on local logout; safe rejection of expired and stale requests.
- Explicit guest-order read grants preserve the original buyer and payment
  state. PostgreSQL claim insertion now uses RETURNING instead of rowcount.
- Shared database request quotas for account exchanges, platform writes, AI and
  support reads. Quotas count requests, not money, and are not an AI dollar cap.
- Firebase-backed merchant membership, owner-reviewed merchant applications,
  pending drafts, approved publication, suspension, and an audit trail.
- Internal verified-UID platform-owner bootstrap and explicit legacy membership
  linking. No account is linked by email comparison.
- Additive checked migrations and a read-only managed-schema startup gate.
- CSP, CSRF, secure cookies, escaped discussion content, and cross-tenant tests.

## Activation requirements

All account switches remain false by default. A hosted profile requires
`ENABLE_SHOPPER_ACCOUNTS=true`, `ENABLE_PLATFORM=true`,
`ENABLE_PUBLIC_ACCOUNTS=true`, `PLATFORM_SCHEMA_MANAGED=true`, PostgreSQL,
HTTPS configuration, a real configured AI provider and the expected Firebase
public configuration. Legacy merchant password login must be disabled.

Apply the migration command and verify the target database before activation.
Public activation also requires a real user-led Firebase verification/recovery/
login test on the new shared-session flow, service-account permissions, an
independent security review, privacy/support operations, and a checked deployment
candidate. Local SDK doubles and a configuration flag do not pass these gates.
The existing deployed storefront does not yet enable these account features.

Local logout revokes the application session on this browser; global Firebase
session revocation and device management are separate future operations.

See [platform guide](../PLATFORM_GUIDE.md) and
[platform checkpoint](PLATFORM_COMPLETION.md) for actual commands and limits.
