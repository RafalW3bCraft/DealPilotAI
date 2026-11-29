# Platform operation and verification

The platform profile adds approved merchant stores, database catalog management,
manual service requests, community discussions and private merchant support.
It is enabled for limited staging at https://ifdeal.tech. No real products are
automatically seeded, and its multi-merchant checkout is disabled until payment
and inventory records are fully bound to a merchant.

## Environment and schema

Use the pinned requirements from README. Keep secrets in the selected private
environment or Secret Manager. Do not copy credentials into this guide.

Set `COMMERCE_DATABASE_URL` explicitly to the intended database before running:

```bash
python scripts/platform_admin.py migrate
```

This initializes existing core commerce migrations and applies platform
migrations 003–009. The platform runner serializes upgrades and verifies SHA-256
checksums. It adds tables without seeding a catalog. Never change an applied
migration; add a new version. Hosted startup with `PLATFORM_SCHEMA_MANAGED=true`
checks the migration records and expected tables without creating them.

Before an existing database upgrade, take and verify a backup. Recovery uses a
known compatible image and the intact prior tables; do not drop new tables to
simulate rollback while account or support data exists. A disposable PostgreSQL dump/restore and process restart were checked locally;
a hosted recovery drill remains pending.

## Owner bootstrap and migration of existing merchants

In Firebase Console → Authentication → Users, select the intended owner and copy
its public UID. Confirm that the user is enabled and its email is verified.
Authenticate the internal administrator through Google Application Default
Credentials and select `FIREBASE_PROJECT_ID` explicitly. Then run:

```bash
python scripts/platform_admin.py bootstrap-owner --firebase-uid VERIFIED_UID
```

The command obtains the user through Firebase Admin and creates the single
platform-owner assignment. It accepts no password and has no HTTP equivalent.
Do not substitute an email address for the UID.

For an explicitly reviewed existing merchant, identify the exact stored user
and organization IDs. This preserves the old account and copies its selected
stored role; it does not approve the storefront:

```bash
python scripts/platform_admin.py link-legacy-member \
  --firebase-uid VERIFIED_UID --legacy-user-id STORED_USER_ID \
  --organization-id STORED_ORGANIZATION_ID --store-slug selected-store
```

## Merchant and shopper flows

1. Register at `/shopper/account`, verify the email, then sign in. The server
   session check must succeed before the page reports success.
2. Apply at `/workspace` with a store name and URL slug. The platform owner
   reviews it at `/owner`; an applicant cannot approve itself.
3. Open `/workspace/ORGANIZATION_ID` to create or edit offerings. Pending stores
   can save private drafts. Only approved stores can publish. Suspension removes
   the storefront from public catalog reads.
4. For physical goods, supply authentic stock and audit each adjustment. For a
   service, supply scope and delivery terms, and select whether requests are
   accepted. No physical inventory is inferred for a service.
5. CSV imports require the displayed headers. Preview validates every row;
   confirming import uses the same merchant authorization and optimistic versions
   as edits. An existing item's stock is preserved; change stock through the
   dedicated adjustment operation.
6. `/stores` lists approved stores. Each store has its own catalog and AI endpoint.
   `PRIMARY_STORE_SLUG` selects the database catalog used by the existing `/shop`
   and `/api/catalog`. Leaving it blank displays no primary-store products.
7. Service requests are tracked at `/service-requests`. The merchant accepts,
   starts and delivers work; the shopper confirms completion. These operations
   never mark a payment paid.
8. `/community` is publicly readable. Verified accounts can post, reply, delete
   their own text and report content. The owner can hide or restore reported
   posts at `/owner/moderation`.
9. Contact a merchant from its store or offering page. `/messenger` shows only
   conversations belonging to the shopper or that merchant's authorized staff.
   The page polls while visible and backs off on errors. Message keys prevent
   duplicate sends. Reporting shares the selected message with the owner for
   review, not the rest of the conversation.

## Verification

```bash
python -m pytest -q tests/security/test_server_sessions.py \
  tests/security/test_shared_request_limits.py tests/commerce/test_platform_routes.py \
  tests/commerce/test_community_routes.py tests/e2e/test_platform_journeys.py
```

Provide `TEST_POSTGRES_URL` only for an isolated database named `dealpilot_test`
before running integration tests. Existing payment fixtures truncate that test
database. Never use the hosted database as a test fixture.

For one operator-authorized real model request using an isolated synthetic
catalog, with zero automatic retries and bounded output:

```bash
python scripts/platform_ai_smoke.py --live --env-file .env
```

The result must say `verified: true` and `fallback: false`. This checks a real
model against local test data; it does not create merchant inventory, demonstrate
customer adoption, verify a sponsor payment, or establish a production release.

The deployed candidate has passed scoped independent review and anonymous ingress tests.
Operator-led hosted sign-in/logout and owner access passed on 75b1eb7; the latest
public-entry redirect update preserves the same account implementation/configuration. Consent, retention,
abuse response, cleanup scheduling, backup restore and account recovery operations
remain operational gates. Live payment execution is not enabled by this guide.

The internal cleanup command removes only expired browser sessions and request
quota windows. Schedule it in an approved private operations environment after
selecting the intended database; no scheduler has been provisioned:

```bash
python scripts/platform_admin.py cleanup-expired
```

## Legacy guest-cookie cutover

Leave `LEGACY_GUEST_CUTOVER_UNTIL=0` unless coordinating an existing hosted
`__session` signed-cookie migration. After taking a backup and applying migration
007, choose an absolute Unix-seconds deadline at most seven days ahead. The
original signing key must still validate old cookies. This is not account linking.

On a GET during the window, a valid, unexpired Flask cookie may carry forward
only its server-issued 32-character guest actor ID. Old authentication, merchant
roles and CSRF values are discarded. Writes need a fresh CSRF token. A new
opaque database session and hashed actor consumption record commit together;
only one concurrent conversion succeeds. Session admission limits still apply.
A replay returns 409 and clears the old cookie; reload starts a fresh guest.

The consumption journal survives logout and expiry. Do not delete it during the
cutover or rollback to signed-cookie authentication: either can restore revoked
guest access. Close the window with zero after migration. A missing, expired or
invalid old cookie does not prove ownership; never claim orders using email
matching. Operators must separately resolve lost-cookie cases with a reviewed
ownership process. Signing in after conversion still requires explicit order
claim consent and does not change payment state.

Verified platform accounts also share a 30-write/minute budget across their
browser sessions. This supplements session admission, CSRF, session write and
per-feature limits; it is not a financial spending cap.

## Physical quotes and unpaid inventory holds

On an approved store's physical offering, choose quantity and select **Review
merchant quote**. The server binds the merchant, shopper, product version,
currency and prices. Reviewing the quote does not reserve stock. Only the quoted
shopper may press **Approve inventory hold** on the quote page. The hold expires
at the original quote deadline (ten minutes); retries do not extend it.

`/reservations` shows only that shopper's quotes and the quotes belonging to an
authorized merchant's organization. Authorized merchant staff may inspect them;
only the shopper or owner/operator staff may cancel. Platform administration
alone does not grant access to private merchant/customer quotes.

On-hand stock remains unchanged. Public storefront/AI availability subtracts
active holds. Catalog edits preserve on-hand stock, and adjustments cannot
reduce it below reserved units. Only one active hold per shopper and merchant
SKU is allowed. Expired/canceled holds cannot be reopened with the same quote.
Expiry is effective at read time; the internal command audits and materializes
up to 1000 expired hold states per invocation:

```bash
python scripts/platform_admin.py expire-inventory-holds
```

Use an explicitly selected database and migration 008. Repeat batches if
necessary; no hosted scheduler is installed. This command does not touch
physical on-hand stock, payments or fulfillment. All states remain **UNPAID**.
Payment and recipient binding are not implemented for this flow. Never attach
an external payment attempt to this unpaid-only expiry policy: an ambiguous
provider result needs a separate reconciliation state that retains inventory.

## Tenant sandbox orders and manual goods fulfillment

[The reviewed order workflow](hackathon-mania/TENANT_ORDERS_2026-11-27.md) adds
separate buyer consent for preparing, dispatching and capturing a sandbox order.
Configure the explicit organization/merchant binding and sandbox credentials only
after operator verification. `ENABLE_TENANT_PAYPAL_SANDBOX` defaults false and
never follows automatically from accounts or provider keys. The existing checkout
disable switch also applies. No live-money payment endpoint is supported.

Unsent PREPARED orders share the original quote deadline; dispatched/ambiguous
payments retain stock for reconciliation. Only authoritative matching provider
GET evidence permits PAID and one stock decrement. Manual fulfillment is a separate
role/version/audit-controlled state; recording DELIVERED is a human assertion, not
a carrier event. Refund/dispute/shipping and safe negative-outcome recovery remain
release work. Do not switch on financial features based only on doubled tests.

For scheduled bounded maintenance in the explicitly selected database:

```bash
python scripts/platform_admin.py expire-prepared-orders
```

This never releases dispatched/ambiguous orders. Hosted scheduling remains unset.
