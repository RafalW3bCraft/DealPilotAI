> Historical snapshot before the 2026-11-27 QDay protocol rollout.
> Superseded by the current docs/hackathon-mania release and status files.

# Verified limited staging candidate

- Application source: `cb58080d913793cc8b720b4328a2ff0b9f059704`, hackathon-mania.
- Cloud Run: `dealpilotai-staging-00027-zuq`, us-central1, 100% traffic, service and
  revision maximum 1 instance, concurrency 4.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:d93346a076d06b0a9ae1e17e1c02b19ca578d2f2b8e91a2a5cec43375857c305`.
- Domain: https://ifdeal.tech, valid HTTPS. Existing Hosting version `fbdeea0ac0047e0a`
  remains unchanged; the rewrite uses the promoted Cloud Run service.
- Enabled: Firebase shopper/platform accounts, owner-approved merchant applications,
  managed schema 9, community/private merchant support routes.
- Disabled: legacy merchant password login, new merchant checkout, tenant sandbox
  payments, affiliate fetching and unverified sponsor payment operations.
- Local: 1,075 passed/5 skipped/38 warnings, 294.34 seconds, Python 3.13.5, 86.81% line coverage.
  Real disposable PostgreSQL/Chromium; providers/finance doubled except named live
  probes. Branch coverage and project-wide type check not claimed.
- Exact-source [CI 46042987218](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46042987218):
  Python 3.14 core 1,071 passed/9 skipped; optional SDK 94 passed. Dependency audits,
  compilation, Ruff, pipcheck and available-history secret scan passed.
- Reviewed tracked-source image built and locally booted against a disposable DB,
  then checked without traffic before promotion. Temporary review tag removed.
- Operator-led real sign-in/read/owner/moderation/logout passed on compatible
  source 75b1eb7/revision 00024. No password was entered by the agent. Current 00027
  changes only public legacy redirects; anonymous session continuity across the
  image rollout passed. Password login was not repeated on 00027.
- Actual Firebase SDK loads through hosted CSP. Anonymous cookie/CSRF/revocation,
  invalid-token denial and protected-route redirection passed through ifdeal.tech.
- Firebase email/password and ifdeal.tech authorization verified. Provider minimum
  password length 12 / ENFORCE applied, preserving existing sign-ins; improved email
  privacy remains enabled. No Firebase user was created by the agent.
- Backup 1795799821307 and migration 003–009/verified-UID bootstrap jobs succeeded.
  No catalog data seeded or destructive hosted fixture executed. Hosted restore
  drill still pending; local recovery tests remain distinct.
- Legacy guest cutover closes 2026-11-28T17:29:59Z, unchanged by the final image update.
  Preserve its consumption journal after expiry.
- Account-compatible rollback: `dealpilotai-staging-00024-xow`, source 75b1eb7,
  image `sha256:56af5a8ef42c6b24898821e5f6577e8b5102b75285eff5bbae4c2b97a837699a`.
  Do not use older signed-cookie or hold-only profiles after account/payment cutover.

The catalog remains empty. Genuine merchant data, supported sponsor/payment
workflows and evidence, refunds/disputes/shipping, hosted recovery and operations
remain gates. No production or hackathon submission readiness is claimed.

[Sanitized evidence](evidence/hosted_accounts_2026-11-27.json) ·
[Activation detail](HOSTED_ACCOUNTS_2026-11-27.md) ·
[Previous release history](../archive/2026-11-27/RELEASE_CANDIDATE_BEFORE_ACCOUNTS.md).
