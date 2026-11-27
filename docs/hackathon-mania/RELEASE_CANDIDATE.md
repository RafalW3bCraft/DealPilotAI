# Verified staging candidate — accounts and payments gated

- Application source: `85fa789a6d79d09bd7b9f2fe4c9c8db92f34841c`, `hackathon-mania`.
- Cloud Run: `dealpilotai-staging-00021-lir`, us-central1, 100% traffic.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:7da513ef622acad4296a313d5ce4f984a38effc426779244e27c3d196c85004a`.
- Domain: https://ifdeal.tech ; Hosting version `fbdeea0ac0047e0a`.
- Full local candidate suite: 1,019 passed, 5 skipped, 36 warnings, 198.53 seconds, 86.68% line coverage.
- Local Python 3.13.5; exact-source Python 3.14 CI passed: 1,017 passed / 7 skipped;
  separate optional SDK job 73 passed. [Run 46000463857](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46000463857).
- Compile, Ruff, pipcheck, unchanged pinned-lock audit and available-history secret scan pass.
- New order module 88.57% line coverage; holds 92.06%; header module 100%. Branch coverage not run.
- Explicit allowlisted committed source build includes migrations 009/010 and no .env;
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
- New account/affiliate focused independent review: 50 passed, repaired findings rechecked;
  hosted password sign-in and Amazon catalog evidence remain absent. A subsequent
  real local session passed, recorded separately in account_local_session_2026-11-27.json. See evidence/account_affiliate_2026-11-27.json.
- `/offers` is read-only and truthful while disabled; no hosted worker/affiliate migration/API request ran.
- Old session-check/review URLs were removed; old revisions preserved.
- Rollback while accounts remain off: `dealpilotai-staging-00018-xel`, source `5347144`,
  image `sha256:8b92b76e481e2bbafd92663dcdb753dd6aa3c5099c97a677c02cd5bf41635f5b`.

Tenant orders expire only before dispatch. Unknown payments retain inventory.
Real merchant/provider/session evidence, refunds/disputes, negative-outcome
release, hosted recovery/operations, historical credential revocation and each
sponsor's actual requirements remain open. The failed real SDK response remains
failed evidence. No production or hackathon submission readiness is claimed.

After account activation/cutover, reassess an account-compatible rollback; never
remove the guest-consumption journal or return to signed-cookie authorization.
After tenant payment activation, a hold-only rollback image is also unsafe for
availability: it ignores retained orders. See [recovery](../PAYMENT_RECONCILIATION.md).

Newer optional runtime source87dddde has two real sample-model passes, fresh
installation and a full1,040-pass local suite (see TEST_EVIDENCE.md). It has not
replaced the deployed image above or activated any hosted financial/account gate.
