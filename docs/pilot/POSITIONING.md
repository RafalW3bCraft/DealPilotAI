# Invited-pilot positioning hypotheses

No customers, validated demand or willingness to pay have been established.
The proposed niche is a merchant-controlled shopping assistant for small catalogs:
explainable catalog recommendations, bounded external intelligence spending and
reviewable payment evidence. This is a hypothesis to test with invited merchants.

## Competitive context (checked 2026-11-20)

| Alternative | Established capability | Implication for DealPilot |
|---|---|---|
| Shopify | Hosted storefront, product/inventory and order workflows; plans vary by scale and staff requirements. | A generic storefront is insufficient differentiation. Test whether evidence-linked recommendations save merchant time. |
| WooCommerce/WooPayments | Extensible commerce with payment management; WooPayments advertises no setup/monthly fee and transaction-based charges. | Do not promise lower total cost without measuring hosting, support, integration and processor costs. |

Sources: [Shopify plan guidance](https://help.shopify.com/en/manual/intro-to-shopify/pricing-plans/plans-features/choosing-a-plan),
[Shopify pricing/features](https://www.shopify.com/pricing),
[WooPayments](https://woocommerce.com/products/woopayments/).
Region-specific fees and plan prices must be checked for each pilot; none are assumed here.

## Discovery interview

1. Walk through the last product-comparison question that required staff time.
2. Where do authoritative price, availability and product rights currently live?
3. Which recommendation mistakes cause refunds or lost trust? What evidence helps?
4. Who can approve purchases, spend limits, inventory adjustments and reconciliation?
5. What happens today when payment status is unclear or stock changes mid-checkout?
6. Would a separate assistant fit the current workflow, or must it integrate into the existing store?
7. What measurable improvement would justify paying, and what budget owner approves it?

## Pricing experiments, not offers

Test a fixed monthly pilot fee against a base fee plus a capped usage allowance.
Discuss hypothetical $29/$79 monthly anchors only as research, not validated pricing.
External intelligence spending must have explicit merchant authorization and a hard
cap regardless of the commercial plan. Do not automatically pass through overruns.
Subscriptions and public signup remain out of scope for this release.

Monthly contribution = revenue − hosting/database/backups − model tokens − purchased
intelligence − payment fees borne by the product − support labor − refunds/incident cost.
Track actual token usage and paid receipt totals, not estimated API calls alone.
For example, 1,000 authorized intelligence purchases at the maximum $0.05 would cost
$50 before models, hosting or support; a $29 plan would not cover that allowance.
This is arithmetic on a proposed usage scenario, not observed customer economics.

## Pilot outcomes

Measure median and p95 time to a grounded comparison; fraction with valid tool/price
provenance; merchant correction rate; successful sandbox checkout rate; duplicate
payment count (target zero); last-unit oversell count (target zero); ambiguous-payment
recovery time; support minutes per organization; actual marginal cost per workflow;
and interviews indicating willingness to continue. Record denominators, date windows
and whether users were staff, invited testers or independent merchants.
