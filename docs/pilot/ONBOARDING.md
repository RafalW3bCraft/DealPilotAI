# Approved merchant catalog onboarding

Verified against source `54e06f8`, 29 November2026. Accounts are enabled on the
previously approved staging deployment; the operator already confirmed real
sign-in, session `true`, owner access and logout/session `false`. This guide does
not require another password exchange. Checkout, sponsor payments and merchant
pilot acceptance remain separate, unpassed gates.

## Publish an authentic offering

1. Sign in at `/shopper/account` with your verified account. Keep account/session
   checks on the same HTTPS hostname; never send a password or session cookie.
2. Open `/workspace`. Submit the business/store name and unique lowercase URL
   slug. The resulting application is pending; it does not publish or enable payments.
3. A verified platform owner reviews it at `/owner` and records approval with a
   reason. Ownership comes from the explicit verified-UID bootstrap, never an email
   match. An owner can suspend an approved merchant if necessary.
4. Open the approved store's **Manage store** workspace. Add a real product or
   manually fulfilled service, with SKU, title, description, category, price,
   currency and evidence of your right to offer it. Physical goods require actual
   stock; services require scope, delivery terms and accepting-orders choice.
5. Save as a draft, review it, then publish only when the details and rights are
   accurate. The edit form retains record versioning. Use the separate stock
   adjustment with a reason; catalog edits/imports must not reset held stock.
6. Alternatively preview CSV before confirming import. Required headers are
   `sku,title,description,price,currency,stock,category,version,rights_evidence,active`.
   Use exact `true`/`false` publication flags, no duplicate SKU, at most500 rows
   and1MiB. Service fields follow the catalog schema. New physical stock is not a
   statement of availability unless the merchant actually controls those goods.
7. Check `/stores` → the store → its offering detail. Unapproved stores/drafts
   must remain absent. Published stock availability accounts for active holds.
   `/shop` additionally requires the reviewed `PRIMARY_STORE_SLUG` configuration;
   changing hosted configuration requires an approved rollout.
8. Use the store's AI assistant with a realistic query. It uses that merchant's
   published catalog; empty catalog or provider failure is an honest error, not
   an invented recommendation. AI cannot set catalog prices or approve payments.

The platform cannot invent authentic rights, stock or delivery commitments.
Amazon/other affiliate referrals belong in the separate referral workflow and
must not be imported as merchant-owned stock. No sample evaluation product is
published by the sponsor scripts.

## Acceptance before a merchant checkout pilot

Confirm viewer denied edits, cross-organization denied access, revoked sessions,
stale catalog versions, atomic CSV conflicts and last-unit contention. Inspect
`/owner/operations`, merchant orders/service requests and support/moderation
queues. Maintain named contacts for stock disputes, reconciliation and support.
A service's delivery state is not proof of payment or actual shipment.

Do not enable a payment rail until its authentic recipient/token/terms, buyer
consent, settlement, idempotency, unknown-outcome recovery, inventory and refund/
dispute requirements pass with operator approval. QDay funding alone is not a
successful invoice; a provider job ID is not an independently verified receipt.

Hosted restricted-role, backup/restore, monitoring/incident, retention/support and
historical-credential revocation gates remain. No live customer/pilot availability
or production settlement is certified by publishing an offering.

Source: `web/platform.py`, `templates/platform_workspace.html`,
`templates/platform_owner.html`, `commerce/published_catalog.py`,
`commerce/merchant_catalog.py`, `config.py`. The superseded invitation-only guide is
preserved in Git at54e06f8; it must not be used to infer that current public
account routes are disabled. [Current production gates](../hackathon-mania/PRODUCTION_GATES.md).
