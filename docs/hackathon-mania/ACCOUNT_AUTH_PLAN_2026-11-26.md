# Shopper and merchant account work — 2026-11-26

## Current implementation

Merchant accounts use email and password, explicit organization selection,
hashed passwords and expiring, revocable database sessions. An owner can issue
an invitation to the same email domain. An invited person can accept a one-use
code and then sign in; the application does not send invitations by email and
possession of an invitation is not independent proof of email ownership. An
existing account must supply its existing password when accepting an invitation.
The public staging account feature remains disabled. Its in-process request
limiter is not a distributed ingress control and does not justify enabling it.

Shopper sessions currently use a browser-scoped actor ID, and orders compare
that actor ID with the stored buyer ID. There is no shopper email registration,
verified email delivery, password recovery or durable account-to-order mapping.
Merchant accounts and shoppers must not share roles or implicitly acquire one
another's orders.

## Next implementation steps

1. Select and configure a supported email identity provider and verify email
   ownership, recovery, rate limiting, session revocation and logout. For the
   existing Firebase project, consult [Firebase Authentication](https://firebase.google.com/docs/auth/web/password-auth)
   and [server session cookies](https://firebase.google.com/docs/auth/admin/manage-cookies).
2. Define an immutable shopper identity mapping and explicit, atomic guest-order
   claiming rules. Verify that session rotation does not transfer another buyer's
   orders, and preserve prior order records. Never authorize by email string alone.
3. Implement shopper registration, sign-in, sign-out, recovery and error states;
   use short-lived sessions, CSRF protection and server-side identity checks.
4. Test cross-account order isolation, unverified emails, replay, session expiry,
   token revocation, rate limits, guest checkout, restart and mobile browsers.
5. Establish shared trusted-ingress rate limits, email delivery configuration,
   operational support, privacy notices and independent security review before
   enabling either account flow publicly.

No shopper identity provider or public self-service registration is enabled by
this checkpoint. Payment authority remains separate from identity.
