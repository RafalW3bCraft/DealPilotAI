# Verified limited staging candidate

- Application source: `45d30c79e3bc4d2f90369e726f77ae78396ad313`, hackathon-mania.
- Cloud Run: `dealpilotai-staging-00033-juc`, us-central1, 100% traffic;
  service/revision maximum 1 instance, concurrency 4, schema 9.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:4b3151dfd90f946e9e07f176ccf12a44c6c5c655870b60299d68476fd7ad9f16`.
- Domain: https://ifdeal.tech, valid HTTPS. Existing Firebase Hosting rewrite is
  unchanged and routes to the promoted Cloud Run service.
- Rollout: source-only image locally booted with disposable PostgreSQL, then
  candidate verified without traffic. Promoted and checked through the custom
  domain at 2026-11-27 18:51 UTC. Temporary review tag removed. Environment,
  secret references, service account and financial configuration are unchanged.
- Enabled: Firebase shopper/platform accounts, owner-approved merchant
  applications, community and private merchant support.
- Disabled: legacy merchant password login, new merchant checkout, tenant sandbox
  payments, affiliate fetching and unverified sponsor financial operations.
- QDay contract/planner/verifier are an inactive prototype. No public wallet UI,
  signed transaction, public contract deployment or settlement journal. The actual read-only RPC
  probe confirms metadata only; no funded transfer is claimed.
- Source 45d30c7 full local result: **1,168 passed / 5 skipped / 39 warnings**,
  216.09 seconds, Python 3.13.5, **87.01% line coverage**. Actual disposable
  PostgreSQL/Chromium; identity/finance doubled except named historical probes.
- Exact-source [CI46051802129](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46051802129)
  passed all four jobs: Python 3.14 core 1,164/9 skipped, 87.01% coverage; optional
  SDK 94; QDay/Reactive local EVMs, audits and secret scan.
- Original invoice protocol plus internal same-ID router reservation are present.
  The reservation is not activated publicly, records no signing/broadcast, and
  cannot journal settlement. No hosted schema change or actual payment occurred.
- Follow-up 41aee98 closes one test fixture connection and clarifies docs only;
  runtime/image unchanged. Its focused 32 tests pass; all four follow-up CI jobs passed. A final subprocess test adds explicit abrupt
  exit coverage: 33 reservation cases (independently 33) and 206 combined checks pass.
- Both clean optional Node locks are now included as unused test metadata in the
  image. Node tools are not installed or executed by the Python container.
- Scoped independent QDay and merchant/UI reviews completed; plan-state and CSV
  overflow findings repaired. Final 205 combined QDay checks pass independently; previous 9 UI checks pass.
  Project-wide type checks, branch coverage and global security certification
  are not claimed. Existing ResourceWarnings remain.
- Operator-led real hosted sign-in/read/owner/moderation/logout passed on compatible
  source 75b1eb7 / revision 00024. Account code/config are unchanged here. No fresh
  password sign-in repeated on 00033; anonymous cookie/CSRF/mobile checks pass.
- Backup 1795799821307 and migrations 003–009/verified-UID bootstrap previously
  succeeded. No authentic product data or destructive hosted fixture was inserted.
  Hosted restore drill remains pending.
- Legacy guest cutover closes 2026-11-28T17:29:59Z, unchanged. Preserve its journal.
- Account-compatible rollback: `dealpilotai-staging-00030-wix`, source bbc2d97,
  image `sha256:100336e03efbdda3558e8501c5939834dae53eeb9001f96328a9d67ec48a024b`.
  Preserve account/community records and guest ownership journal; do not use
  ancient signed-cookie profiles.


The catalog remains empty. Genuine merchant offerings, remaining sponsor/payment
code and evidence, refunds/disputes/shipping, hosted recovery and operations are
still gates. No production or hackathon submission readiness is claimed.

[Checkpoint evidence](evidence/qday_dispatch_2026-11-27.json) ·
[Account activation history](HOSTED_ACCOUNTS_2026-11-27.md) ·
[Protocol and activation gates](QDAY_INVOICE_PROTOCOL.md).
