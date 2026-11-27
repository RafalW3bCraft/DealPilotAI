# Verified staging candidate — accounts and payments gated

- Application source: `d6e5c80c10870a1b21171e111692d7fa5253bfa9`; branch `hackathon-mania`.
- Cloud Run revision: `dealpilotai-staging-00016-zew`, us-central1, 100% traffic.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:15c356e7f1e29e34a5a0b00828433e44d9a0cb05963cf8d5ede44d6789588d09`.
- URL: https://ifdeal.tech ; Hosting version `ad2a47f09080f8f1`.
- Full suite: 913 passed, 5 skipped, 26 warnings; 86.55% line coverage.
- New inventory module: 91.95% line coverage; 29 focused checks pass.
- Python 3.13.5; exact candidate Python 3.14 remote CI remains unverified.
- Compile, Ruff, pip check and core dependency audit pass. No dependencies changed.
- Allowlisted source build, no environment files; canonical registry digest pulled
  and image ID/source label matched the locally verified container.
- No-traffic review: pages/health/catalog 200, payment readiness 503, users 403,
  account/community/messenger/reservation routes 404, catalog empty, AI 409 with
  guidance and no provider call; CSRF remains stable.
- Post-promotion ordinary mobile browser: root/shop 200, popup guidance, no page
  errors or overflow, clear unpublished-catalog state and honest staging label.
- One service/revision instance maximum; no hard dollar cap implied.
- Public accounts/platform remain off. No hosted platform migration 003–008,
  owner grant, authentic catalog publication or live payment was executed.
- Rollback while accounts remain off: `dealpilotai-staging-00014-toz`, image
  `sha256:b7916d76372a9e2d35e788559c55c98b1ba4b8976a02b0226f1a4d24a92e560a`.

The new quote/hold workflow is always UNPAID and never authorizes payment or
fulfillment. Before money movement, implement merchant recipient/order/payment
binding, stock consumption, uncertain-outcome reconciliation and supported
operational procedures. Never expire uncertain paid attempts with this unpaid
hold policy. Independent security review, real shared-session sign-in, hosted
recovery, historical credential rotation and sponsor/submission evidence remain.

After guest cutover, do not roll back to signed-cookie authentication or remove
its one-time-consumption journal. Reassess a compatible account-aware rollback.
See `evidence/tenant_inventory_2026-11-27.json` for actual test and deployment scopes.
