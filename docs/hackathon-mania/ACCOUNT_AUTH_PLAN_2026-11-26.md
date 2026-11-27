# Account implementation and remaining acceptance

Limited staging accounts are now enabled at https://ifdeal.tech/shopper/account.
Managed schema 003–009 and exact verified-UID owner bootstrap succeeded. Shopper and
merchant principals share the opaque PostgreSQL-backed `__session` flow; legacy
merchant password login and new financial operations remain disabled.

## Verified

- Real local and hosted operator-led Firebase/server sign-in and authenticated read.
- Hosted owner/moderation access, session restoration and logout corroborated by
  managed request logs on 75b1eb7/00024. Final cb58080 changes only public redirects;
  anonymous session continuity across that rollout passed.
- Scoped independent source/security review, database and browser contracts.
- Hosted real Firebase SDK loading, Secure/HttpOnly/SameSite cookie forwarding,
  CSRF rejection, invalid-token denial, anonymous session revocation and private
  route denial. These anonymous probes do not impersonate a user.
- All-payment-switches-off browsing and CSRF remain available. Stable public
  navigation, setup/privacy guidance and owner-reviewed store applications exist.

## Remaining

1. Hosted operator sign-in/owner/logout acceptance is closed for 75b1eb7/00024.
   Real password sign-in was not repeated on cb58080/00027; no authentication code
   changed. Retest the appropriate candidate when authentication changes.
2. Publish authentic goods/services through an approved store; select a primary
   storefront if needed. Do not substitute affiliate referrals for owned stock.
3. Complete monitored cleanup, hosted restore/recovery and privacy/abuse operations
   before a merchant pilot. Global device revocation and account deletion are
   future operations, not claimed features.
4. Keep recipient, payment settlement, refunds/disputes and live-money approval
   under their separate financial gates.

Configuration defaults remain disabled. Hosted staging uses explicit public,
shopper and platform flags, managed PostgreSQL schema, HTTPS, a real provider and
correct Firebase web config. See [activation record](HOSTED_ACCOUNTS_2026-11-27.md)
for exact source/revision/evidence and rollback restrictions. Never drop the guest
consumption journal or restore legacy signed-cookie authority after cutover.

[Pre-activation diagnostic history](../archive/2026-11-27/ACCOUNT_AUTH_PRE_ACTIVATION.md)
is preserved; its disabled-route and failed-local-login observations are superseded
where explicitly resolved above.
