# Verified limited staging candidate

- Application source: `bbc2d97ba415056cdedcaa87888a996fc183e641`, hackathon-mania.
- Cloud Run: `dealpilotai-staging-00030-wix`, us-central1, 100% traffic;
  service/revision maximum 1 instance, concurrency 4, schema 9.
- Image: `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:100336e03efbdda3558e8501c5939834dae53eeb9001f96328a9d67ec48a024b`.
- Domain: https://ifdeal.tech, valid HTTPS. Existing Firebase Hosting rewrite is
  unchanged and routes to the promoted Cloud Run service.
- Rollout: source-only image locally booted with disposable PostgreSQL, then
  candidate verified without traffic. Promoted and checked through the custom
  domain at 2026-11-27 18:36 UTC. Temporary review tag removed. Environment,
  secret references, service account and financial configuration are unchanged.
- Enabled: Firebase shopper/platform accounts, owner-approved merchant
  applications, community and private merchant support.
- Disabled: legacy merchant password login, new merchant checkout, tenant sandbox
  payments, affiliate fetching and unverified sponsor financial operations.
- QDay contract/planner/verifier are an inactive prototype. No public wallet UI,
  signed transaction, deployment or settlement journal. The actual read-only RPC
  probe confirms metadata only; no funded transfer is claimed.
- Source a446bbb full local result: **1,136 passed / 5 skipped / 38 warnings**,
  333.78 seconds, Python 3.13.5, **86.86% line coverage**. Actual disposable
  PostgreSQL and Chromium; providers/finance doubled except named genuine probes.
  bbc2d97 changes only a local EVM test clock; application code is identical.
- Exact deployed-source [CI46049627079](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46049627079)
  passed: Python 3.14 core 1,132 passed / 9 skipped, 86.91% line coverage;
  optional SDK 94 passed; QDay local EVM, dependency audits and secret scan passed.
- Later fe39fed changes optional Reactive test dependencies, shared local EVM
  helper, CI and test documentation only. Both local EVM suites pass and both npm
  audits report zero known vulnerabilities. Its CI is recorded in TEST_EVIDENCE.
  This delta has no application runtime change and is not a new deployed image;
  the current image retains unused older Reactive test-lock metadata, never
  installed or executed by the Python image.
- Scoped independent QDay and merchant/UI reviews completed; plan-state and CSV
  overflow findings repaired. Final 58 protocol checks and 9 browser checks pass.
  Project-wide type checks, branch coverage and global security certification
  are not claimed. Existing ResourceWarnings remain.
- Operator-led real hosted sign-in/read/owner/moderation/logout passed on compatible
  source 75b1eb7 / revision 00024. Account code/config are unchanged here. No fresh
  password sign-in repeated on 00030; anonymous cookie/CSRF/mobile checks pass.
- Backup 1795799821307 and migrations 003–009/verified-UID bootstrap previously
  succeeded. No authentic product data or destructive hosted fixture was inserted.
  Hosted restore drill remains pending.
- Legacy guest cutover closes 2026-11-28T17:29:59Z, unchanged. Preserve its journal.
- Account-compatible rollback: `dealpilotai-staging-00027-zuq`, source cb58080,
  image `sha256:d93346a076d06b0a9ae1e17e1c02b19ca578d2f2b8e91a2a5cec43375857c305`.
  Preserve new account/community records; do not use ancient signed-cookie profiles.

The catalog remains empty. Genuine merchant offerings, remaining sponsor/payment
code and evidence, refunds/disputes/shipping, hosted recovery and operations are
still gates. No production or hackathon submission readiness is claimed.

[Checkpoint evidence](evidence/qday_protocol_2026-11-27.json) ·
[Account activation history](HOSTED_ACCOUNTS_2026-11-27.md) ·
[Protocol and activation gates](QDAY_INVOICE_PROTOCOL.md).
