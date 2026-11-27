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

## Latest verification and backend permission setup

2026-11-27: the existing account was confirmed enabled/email-verified through
a real read-only Admin SDK lookup. Real browser session exchange remains
unverified; account metadata is not proof of a signed-in browser. Public account
routes are still disabled in revision `dealpilotai-staging-00016-zew`.

The dedicated staging service account now has custom role
`projects/dealpilotai-hackathon-261126/roles/dealpilotSessionVerifier`, defined
in `deployment/firebase/shopper-session-role.json`, granting only:

- `firebaseauth.users.createSession`
- `firebaseauth.users.get`

The role grants no user creation, mutation, deletion or password-hash permission.
Its binding was confirmed; authenticated runtime behavior still needs a real
user's token/session exchange. See the official
[Firebase permissions](https://firebase.google.com/docs/projects/iam/permissions/)
and [session flow](https://firebase.google.com/docs/auth/admin/manage-cookies).

Verified-principal write quotas and an explicit one-time legacy guest cutover
are implemented, tested and deployed behind disabled public flags. Before
activation, complete independent review and actual user/provider sign-in
and configure a coordinated cutover after migration 007. Cutover defaults off;
only valid guest actor ownership survives, never roles or old authentication. Keep role and data migration review separate
from signup. Never grant merchant/owner status by email comparison.
