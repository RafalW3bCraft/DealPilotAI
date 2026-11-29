# DealPilotAI business foundation

## Product and intended customer

Governed AI commerce for independent merchants and service providers: an
authoritative catalog, permissioned merchant operations, catalog-grounded advice
and private shopper support. This is the intended market, not validated demand.
An existing storefront plus manual customer support is the practical alternative
the product must improve upon.

## Implemented foundation

The local platform supports verified identity adapters, owner-approved merchant
applications, products/services, CSV preview/import, publication, stock
adjustments, manual service fulfillment, public discussions and private support.
AI can describe verified catalog items but cannot set prices or authorize payment.
The public staging application retains account/payment gates and has no authentic
merchant catalog. A real isolated model check is not merchant adoption.

## Initial pilot

Start with permissioned, owner-approved merchants supplying real offerings and
terms. Validate browsing, product/service questions, request acceptance/delivery,
support quality and recovery before enabling money movement. Obtain explicit
consent for any usage measurement. No customer count, revenue, transaction volume
or product-market validation is evidenced in this checkpoint.

## Commercial hypotheses

A per-merchant subscription with bounded inference usage is a pricing hypothesis.
No price or billing agreement is validated. Establish support workload, actual
model usage and hosting cost before selecting prices. Subscription charging is
not implemented or authorized by the staging deployment.

Current operating dependencies include Cloud Run, Cloud SQL, image/build storage,
Firebase Authentication and the selected AI provider. The resources are billed;
instance/request limits are not hard spending caps. Use actual monitored usage
for unit economics rather than invented margins.

## Pilot and production requirements

Finish real session/identity checks, reviewed account cutover and identity quotas,
tenant payment/inventory isolation, provider settlement, operational authentication,
backup recovery, support, privacy/retention and incident response. Define merchant
responsibility for product rights, service delivery, refunds and disputes.
Applicable regulatory/payment-provider requirements need appropriate operator
review before live money. No compliance certification is claimed.

Hackathon demos and sponsor requirements remain separate from commercial
readiness. See PRODUCTION_GATES.md, SUBMISSION_DASHBOARD.md and BLOCKERS.md.
