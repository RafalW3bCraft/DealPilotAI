# Existing work and event-period additions

DealPilotAI predates the challenge. Flask storefront, identity, AI/catalog,
commerce primitives and PayPal are disclosed dependencies, not wholly new work.

QDay-specific work includes invoice commitments/router, exact tUSD8 plans and
receipt validation, durable Aevum policy/dispatch, quote-bound wallet proof,
goods-order settlement, protected wallet pages, scoped inspection/fulfillment,
and authorization/concurrency/recovery tests. December 10deployment-planner and
sample-term additions were uncommitted preparation at this packaging pass's start.

- Starting HEAD:`35b0d3f1d9e4a0aa603197a2d764458ecc10a412`, branch`hackathon-mania`.
- Historical runtime:`9fcea60b2e20ed987d5904f311609b4e194b047d`.
- Historical QDay browser/CI checkpoint:`efdc841`; earlier CI is not current-candidate CI.
- Preserve MIT project and pinned OpenZeppelin/library notices. Dependencies:
  `integrations/aevum/package.json`/lockfile and canonical`requirements.txt`.
- Authored diagram/cards/narration are presentation material, not execution evidence.

Review exact event-period changes before publication:

```bash
git log --format='%h %aI %s' --since=2026-11-16 --until=2026-12-12 -- \
  integrations/aevum commerce/qday_orders.py web/qday_checkout.py \
  static/js/qday_checkout.js tests/commerce tests/integration tests/e2e
git diff --stat
```

Git dates support disclosure; the organizer determines eligibility. Core qualifying
work must fall within16 November–11 December 2026. The final publicly accessible
candidate, participant eligibility and registration remain separate confirmations.
