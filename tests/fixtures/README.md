# Synthetic pilot personas

`pilot-personas.json` defines four local test principals, not user accounts. The
actor labels are not Firebase UIDs, access tokens, credentials, real people or
usage evidence. No fixture is automatically imported by application startup.
The focused test constructs only a temporary local database and explicitly grants
the test roles. Its synthetic actors must never be used for hosted bootstrap or
legacy account linking.

The merchant persona has organization role `owner`, separate from the platform
owner principal. The platform owner has no merchant membership. The two shoppers
have neither merchant nor platform authority. Test identities represent authority
already verified by the test harness; a browser cannot assert these actor strings.

## Later real account setup by the operator

1. Each real shopper/merchant independently uses `/shopper/account` and the
   existing Firebase registration/sign-in UI on the intended configured origin.
   The person controls their own email verification and password. Do not copy
   fixture labels into Firebase or ask them to send credentials.
2. A verified merchant submits the real store name/slug at `/workspace`. This
   creates its own pending application and organization-owner membership. The
   actual platform owner reviews it at `/owner`; merchant self-approval remains
   prohibited. No sample store should be presented as a real business.
3. A platform owner is provisioned separately by the trusted operator using
   `scripts/platform_admin.py bootstrap-owner --firebase-uid <verified-real-uid>`
   with the intended database/project selected explicitly. The command verifies
   an enabled, email-verified Firebase user. Do not run it for a synthetic label,
   replace an existing owner, infer identity from email similarity, or treat a
   merchant organization `owner` role as platform authority.
4. Where the existing legacy merchant-account lane is configured, the current
   organization owner can explicitly issue a scoped invitation through
   `POST /api/merchant/invitations` with the intended real email and least required
   role (`viewer` or `operator`; `owner` only when deliberately needed). The
   owner uses their own authenticated session and CSRF protection. Tokens expire
   and can be revoked through `/api/merchant/invitations/revoke`; the application
   does not send invitations automatically. The operator handles any separately
   authorized delivery of the invitation privately. The invitee uses
   `/merchant/account/register` to accept it with their own password. Never store
   invitation tokens or passwords in this fixture or repository.
5. Legacy merchant identity and Firebase platform membership are distinct.
   If migration is needed, the trusted operator verifies the exact real UID,
   legacy user ID, organization ID and intended stored role, then uses the
   existing `link-legacy-member` admin command. The verified-identity platform
   has no public team-invitation shortcut. Do not claim that accepting a legacy
   invitation automatically grants access to `/workspace`.

Normal approval, rights, catalog version checks and publication review still
apply. Account registration, invitations, linking, hosted writes and publication
are future operator steps; none was performed to prepare these fixtures.
