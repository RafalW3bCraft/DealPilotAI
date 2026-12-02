# DealPilot Tools — three concrete offering drafts

## Capability

Three usable digital kits have been created from original Markdown and CSV
materials in this directory. This is a proposed store, not an approved merchant
or published inventory. The files exist; demand, prices, delivery capacity and
customer outcomes have not been established.

| Offering / SKU | Proposed USD price | Actual deliverable |
|---|---:|---|
| Purchase Comparison Workbook /DP-KIT-COMPARE-001 |5.00| Buying brief, comparison CSV, editable rubric and manual guide |
| Merchant Catalog Starter Kit /DP-KIT-CATALOG-001 |9.00| Blank catalog-import CSV, product worksheet and publishing checklist |
| Merchant Operations Checklist Kit /DP-KIT-OPS-001 |15.00| Stock/fulfillment worksheets, service checklist and exception runbook |

[Ready ZIP bundles](bundles/) · [Import CSV](catalog-drafts.csv) ·
[Schema-shaped drafts](catalog-drafts.json) · [Hashes and open decisions](PROPOSAL.json) · [Validation results](VALIDATION.json).
Every bundle includes the project's MIT notice. Materials are also available in
this public repository; do not advertise exclusive content. A proposed commercial
sale covers the packaged copy and any separately agreed manual delivery.

## Constraints

These are manual digital-delivery services in the current catalog schema, not
physical goods. Each draft has active=false, accepting_orders=false, stock=0 and
version 1. No inventory is invented, no store/account is impersonated and no live
catalog or payment flag is changed. The SKU prefixes do not grant tenant ownership.

The current QDay integration supports physical goods only. These service drafts
**do not unblock QDay settlement** and must not be relabeled physical to bypass it.
Service requests currently remain UNPAID. Supporting paid digital/service delivery
requires an explicit reviewed financial extension; these files do not implement it.
No tUSD8 amount, conversion or merchant recipient has been invented.

## Implementation contract

After business review, an authenticated merchant can use the existing workspace
CSV preview/import to create these inactive drafts under its own organization.
Check all three SKUs are new; respect version conflicts instead of overwriting
existing listings. The merchant and platform owner retain the normal approval and
publishing workflow. Do not flip publication/availability flags in a seed script.

Scope is exactly the files in each bundle. No AI subscriptions, API credits,
automatic calculations, hosting, done-for-you product research, automatic downloads,
shipping, payment processing or managed business service is included. Manual
capacity/date/channel must be confirmed before accepting a buyer's request.

## Non-goals

No physical stock, scraped affiliate goods, fabricated reviews, revenue, transaction
hashes or customers. No automatic delivery, fulfillment assertion or financial state
transition. These worksheets supplement the authoritative application records.

## Open questions

Confirm store name/merchant organization, which offerings/prices to accept, delivery
channel/date/capacity and support/customer terms. The proposed DealPilot Tools name
has not been registered or approved. A real merchant recipient and exact approved
token terms remain separate requirements for any future suitable payment workflow.

## Handoff

Artifacts are built and ready for review. Validate the draft CSV through
commerce.published_catalog.parse_catalog_csv and the product schema before importing.
Then follow [merchant onboarding](../ONBOARDING.md). Publishing requires merchant
signoff; generated product ideas alone cannot certify rights, stock or settlement.

## Operator-selected delivery defaults

The operator delegated the remaining choices. The application now provides a
**DealPilot Tools** library at `/tools` with free, immediate ZIP downloads and the
MIT license. No account, checkout, paid entitlement or delivery-time promise is
needed for this public-resource lane. Each response verifies the fixed reviewed
archive hash and fails unavailable if the asset is missing or changed.

The USD5/9/15 commercial manual-service drafts remain separate, inactive proposals.
They do not grant exclusive access to these public materials or create physical
stock. No merchant was automatically applied/approved or assigned another user's
identity. Support feedback can use the existing community; no staffed response SLA
is claimed. Hosted availability is recorded in the current release evidence, not
inferred from the existence of these files.

Live verified30 November: https://ifdeal.tech/tools, source4d943dc/revision00044-ber.
[Release and exact limitations](../../hackathon-mania/HOSTED_RELEASE_2026-11-30.md).
Commercial drafts remain inactive and separate from the free library.

## Website and web-app source draft — 2 December 2026

[Editable original source](kits/website-webapp-starter/README.md),
[actual ZIP](bundles/dealpilot-website-webapp-source.zip),
[private-workspace CSV import](website-webapp-draft.csv) and
[validation/provenance](WEBSITE_WEBAPP_SOURCE_VALIDATION.json) are prepared.
This is a real static landing page plus local brief builder, with the project MIT
notice. The catalog entry is an unpublished, non-orderable zero-stock service;
USD9 is only a proposed evaluation value. No hosting, custom development,
exclusive rights, production certification or delivery/support promise is included.
No hosted catalog/account write is claimed. Use the
[interactive merchant and wallet runbook](../../hackathon-mania/REACTIVE_INTERACTIVE_RUNBOOK_2026-12-02.md).
