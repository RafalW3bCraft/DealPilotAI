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

## Latest activation checkpoint — 2026-11-27

Source `5347144` is deployed with account/platform gates off. Scoped independent
source/ingress review is completed; baseline headers and no-store disabled404s
are verified through Hosting.972 local tests passed with identity/payment doubles,
real disposable PostgreSQL and Chromium. Real password-based sign-in remains
unverified; it is the final identity check requested by the user. The isolated
page on port 5057 is available and a fresh anonymous request correctly returns 401/false.
Do not confuse that anonymous check with failed or successful user sign-in.

Hosted migrations 003–009, verified owner, authentic data and provider operations
remain necessary before public activation. Retest actual Firebase rotation,
revocation/logout, Hosting cookie forwarding and authenticated cache/CSP when
enabled. Never share a password, verification link or session cookie.

## Account feedback repair — 2026-11-27

The user reports no verification email and an unauthenticated session. Read-only
Admin lookup confirms the previously requested account is already verified and
enabled; it needs password sign-in, not repeated registration/verification.
No private password was entered or reset by the agent. The local cached-template
and new-script mismatch was reproduced and repaired by restarting the isolated
helper. Chromium now loads the actual Firebase SDK with no page errors.

The account page now separates SDK loading, unverified email, password recovery,
identity exchange, cookie confirmation and unknown server status. Reload confirms
an existing server session without requiring the browser SDK; logout revokes it.
Independent review repaired unknown-status feedback and loading accessibility;
20 scoped checks passed, then 50 combined account/affiliate checks passed.
Provider doubles in those tests do not establish actual email delivery or the
operator's password/session flow. Public activation remains gated. See
[account recovery guide](../ACCOUNT_ACCESS.md).


Current application source 85fa789 is deployed as 00021-lir with public gates still
off. Exact-source CI passed; all 20 scoped account checks and 50 combined browser/
affiliate review checks pass with doubles. Real user login remains unverified;
read-only account lookup and public anonymous checks do not close that gate.
See STATUS.md and evidence/account_affiliate_2026-11-27.json for current state.

## Real local session checkpoint — 2026-11-27 15:07 UTC

Following operator-led password recovery, the real Firebase ID-token exchange
and authenticated local server-session read returned 200. No password, recovery
link or browser cookie was accessed by the agent. This supersedes the earlier
local sign-in blocker, but does not enable hosted accounts or verify their
forwarding/logout/revocation gates. See evidence/account_local_session_2026-11-27.json.
