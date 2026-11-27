# Verified staging candidate — accounts and payments gated

- Application source: `509719abcd8018354e209d988747796fceeecf24`; branch `hackathon-mania`.
- Cloud Run: `dealpilotai-staging-00014-toz`, us-central1, 100% traffic.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:b7916d76372a9e2d35e788559c55c98b1ba4b8976a02b0226f1a4d24a92e560a`.
- Hosting version: `ad2a47f09080f8f1`; URL: https://ifdeal.tech .
- Local full suite: 889 passed, 5 skipped, 25 warnings; 86.36% coverage.
- Python 3.13.5; exact candidate Python 3.14 CI pending.
- Additional OpenMinion 0.1.22 local-provider contract run: 62 passed. Optional
  SDK CI job added in the documentation/CI follow-up; not run on GitHub.
- Compilation, Ruff, pip check and core/optional pip-audit pass. No configured
  typecheck or full-history secret scan was executed.
- Source-only build, no environment files. Remote registry-pulled image config
  ID and source label match the locally verified container.
- No-traffic review: root/shop/health/catalog 200, payment readiness 503,
  users 403; account/community/messenger 404; empty catalog; AI 409; stable CSRF.
- Ordinary custom-domain mobile Chromium: root/shop 200, useful popup guidance,
  no page errors or horizontal overflow. HTTPS verifies normally.
- Public accounts, sponsor spending and live payments remain gated. Guest
  cutover defaults off. Managed platform migrations 003–007 are not applied on
  staging; SQLite/PostgreSQL upgrade, replay and rollback checks pass locally.
- Service and revision instance maxima: one. No hard dollar cap is implied.
- Rollback while accounts remain disabled: `dealpilotai-staging-00011-zum`, image
  `sha256:0ee811e4cc6aaefda4dc43408214487b9eb0a147b981c7d19c36a552059d4ceb`.
  Once guest cutover/accounts activate, do not roll back to signed-cookie auth
  or remove the consumed-ownership journal. Reassess a compatible rollback first.

A successful automated Cloud SQL backup completed at 04:30 UTC today. This is
not a hosted restore drill or point-in-time recovery configuration. No hosted
platform migration, owner provisioning or inventory correction occurred here.

The first upload attempt used a local Podman manifest digest absent from Artifact
Registry. It failed without changing serving traffic. Resolve the uploaded tag
through Artifact Registry and verify the returned digest before deployment; a
local `RepoDigests` value is not sufficient. The corrected digest was checked
before no-traffic review and promotion.

Independent security review, real Firebase user session exchange, managed
account rollout, authentic catalog, tenant payment/inventory lifecycle,
operational recovery, historical credential revocation and sponsor/submission
evidence remain open. See `evidence/account_security_2026-11-27.json`.
