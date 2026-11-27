# Verified staging candidate — accounts and payments gated

- Application source: `5347144f6df40848e4ecb39e8fe91709c29634fb`, `hackathon-mania`.
- Cloud Run: `dealpilotai-staging-00018-xel`, us-central1, 100% traffic.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:8b92b76e481e2bbafd92663dcdb753dd6aa3c5099c97a677c02cd5bf41635f5b`.
- Domain: https://ifdeal.tech ; Hosting version `c0a6629e0b5ddb2f`.
- Full local candidate suite: 972 passed, 5 skipped, 28 warnings, 182.57 seconds, 86.70% line coverage.
- Local Python 3.13.5; exact-source Python 3.14 CI passed: 970 passed / 7 skipped;
  separate optional SDK job 73 passed. [Run 45996700235](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/45996700235).
- Compile, Ruff, pipcheck, unchanged pinned-lock audit and available-history secret scan pass.
- New order module 88.57% line coverage; holds 92.06%; header module 100%. Branch coverage not run.
- Explicit allowlisted committed source build includes migration 009 and no .env;
  canonical remote digest was pulled and matched to the tested local image/source label.
- Candidate then ordinary-domain HTTPS/mobile checks passed. API/error/account 404
  responses are no-store; baseline headers present. No mobile overflow/page errors.
  Popup guidance 409, catalog `[]`, health 200, readiness 503. Real accounts remain disabled.
- Source and ingress independently reviewed; repaired findings and review limits
  recorded in TENANT_ORDERS_2026-11-27.md and evidence/tenant_orders_2026-11-27.json.
- Local schema 9 backup/restore/new-process reconciliation passed with synthetic data
  and a provider double. Eight pre-existing local test products retained stock/version.
- One service/revision instance maximum, not a dollar spending cap.
- No hosted platform migration003–009, owner grant, merchant data publication,
  buyer approval/capture, sponsor settlement or public account enablement occurred.
- `ENABLE_MERCHANT_CHECKOUT=true` remains, but online legacy checkout fails closed;
  the separate tenant sandbox-payment flag defaults false.
- Old session-check/review URLs were removed; old revisions preserved.
- Rollback while accounts remain off: `dealpilotai-staging-00016-zew`, source `d6e5c80`,
  image `sha256:15c356e7f1e29e34a5a0b00828433e44d9a0cb05963cf8d5ede44d6789588d09`.

Tenant orders expire only before dispatch. Unknown payments retain inventory.
Real merchant/provider/session evidence, refunds/disputes, negative-outcome
release, hosted recovery/operations, historical credential revocation and each
sponsor's actual requirements remain open. The failed real SDK response remains
failed evidence. No production or hackathon submission readiness is claimed.

After account activation/cutover, reassess an account-compatible rollback; never
remove the guest-consumption journal or return to signed-cookie authorization.
After tenant payment activation, a hold-only rollback image is also unsafe for
availability: it ignores retained orders. See [recovery](../PAYMENT_RECONCILIATION.md).
