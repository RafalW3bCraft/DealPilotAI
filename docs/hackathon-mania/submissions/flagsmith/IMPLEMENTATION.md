# Implementation

The existing Flask/Jinja storefront, grounded catalog recommender and immutable
quote service are reused. `web/experimentation.py` adds optional presentation
metadata and informational Decimal totals, always reloading catalog prices.
`web/commerce_routes.py` attaches recommendations, validates CSRF on the render
acknowledgment, and calls conversion only after quote persistence succeeds.

`integrations/flagsmith/experiment.py` uses pinned official SDK 6.3.0, real identity
flags, native event serialization and native transport. Version-pinned processor
hooks disable automatic failed-batch replay/logging, bound pending completion and
harden redirects/proxies/netrc; actual local HTTP wire tests cover them. These
private hooks require review before upgrading the SDK.

`integrations/flagsmith/workflow.py` and optional migration 010 hold durable atomic
claims before dispatch, validate schema constraints, bind actor+environment+flag+
experiment, reject replay, and retain uncertain/crash outcomes. No automatic retry
or invented delivery. HTTP submission is not warehouse attribution.

The feature defaults off. Missing SDK/config/schema retains control and quote
behavior. `scripts/run_flagsmith_evaluation.py` alone creates the explicit local
synthetic profile with persistent private secrets and no external paid provider,
merchant account, wallet or PayPal client. Hosted feature flags are unchanged.
