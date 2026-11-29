# Firebase staging and hosted releases

## Current staging — c9117cc / 00040-geq

https://ifdeal.tech serves **dealpilotai-staging-00040-geq** at 100% traffic,
verified 29 November 2026. Firebase Hosting version **1e94dd490f52dbbf** succeeded.
All 7 exact-source CI jobs pass; no-traffic review, public desktop/mobile and actual
guest-session/CSRF continuity checks pass. Old **00038-kow** remains the rollback.
Managed schema 9, existing secret refs/service identity, concurrency 4 and max 1 are
preserved. No optional financial migration, payment flag or wallet was activated.
[Release details and limitations](HOSTED_RELEASE_2026-11-29.md) ·
[sanitized evidence](evidence/staging_release_2026-11-29.json).
Older 00038/local-only snapshots below are historical where they differ.

## Historical release —7878875 /00038-kow

https://ifdeal.tech serves revision `dealpilotai-staging-00038-kow` at 100%, verified
2026-11-28 06:33 UTC. Source-only 224-file image/local startup/no-traffic probes and
all five exact-source CI jobs passed. Owner operational views are added; wallet
proofs remain internal and inactive. Financial/affiliate flags, secrets references,
managed schema 9, service identity/resources, concurrency 4 and max 1 are unchanged.
No journal/proof migration or optional wallet SDK installation. Rollback 00036-pob;
review tag removed. No new paid database/service was created; existing authorized staging usage applies. No wallet/payment action occurred.

[Release candidate](RELEASE_CANDIDATE.md) · [evidence](evidence/qday_wallet_proofs_2026-11-28.json).
Real password/owner checks from the earlier account activation are historical;
this rollout tested anonymous session continuity and protected denial only.

## Previous staging checkpoints — historical

# Current limited staging — 2026-11-28

Source **39cb235**, revision **00036-pob**, runs at https://ifdeal.tech with
valid HTTPS and 100% traffic. Maximum 1 instance, concurrency 4 and platform
schema 9 are unchanged. Account/community/support routes remain enabled;
payments and affiliate fetching remain off. The new internal PostgreSQL QDay
journal is not migrated or activated. Rollback: **00033-juc**.

Local/full/independent review, exact-source CI, no-traffic preflight and promoted
browser/session/CSRF checks passed. Catalog data, genuine sponsor evidence and
production operations remain gates. See the [current release record](RELEASE_CANDIDATE.md)
and [evidence](evidence/qday_postgres_journal_2026-11-28.json).

The following checkpoints retain historical setup and deployment diagnostics;
older claims of disabled accounts or earlier live revisions are superseded.

# Firebase staging preparation — 2026-11-26

Firebase project `dealpilotai-hackathon-261126` was created at the user's request.
At the initial preparation check, billing was disabled and no hosting release,
Cloud Run service, external database, or public application URL had been deployed.
The later deployment checkpoint below supersedes that historical observation.

`firebase.json` prepares a Hosting rewrite to Cloud Run service
`dealpilotai-staging` in `us-central1`. The public directory contains only a 404
page, not the application or local files. See the official [Hosting and Cloud Run
instructions](https://firebase.google.com/docs/hosting/cloud-run). Cloud Run
requires a linked billing account even when consumption is within its free quota.
Cloud Run, image storage/builds and persistent databases can incur charges.

The existing `deployment/Dockerfile` starts `deployment.staging_wsgi:app` on
container port 5000. Any future Cloud Run deployment must set its container port
to 5000. The staging entrypoint requires PostgreSQL, rejects demo mode and
requires sandbox PayPal; it disallows the CMC and Telegraph feature flags. It is
not an independently verified end-to-end hackathon deployment, production payment
system, or merchant-ready environment. A durable dedicated staging PostgreSQL
database, secured application and dashboard secrets, external service settings,
and a public-origin configuration are prerequisites. No local `.env` or
production database may be uploaded to a build or attached to staging.

Before deployment:

1. Obtain explicit approval to link billing and to create any paid database.
2. Select an isolated staging database and verify backup, access control, and
   pricing. Do not use production data. Configure credentials through the cloud
   secret manager, not source files or command output.
3. Build from an audited Git-tracked snapshot after reviewing it for secrets;
   do not upload the whole working directory or local ignored files.
4. Configure strong private secrets, `DEMO_MODE=false`, sandbox-only PayPal,
   disabled unverified sponsor/payment functions, port 5000, and a bounded
   maximum instance count. Review all public routes and startup checks.
5. Deploy the backend and validate its health and security. Only then deploy the
   Firebase Hosting rewrite, inspect the actual returned URL, and perform a
   safe browser smoke test. Record the exact revision and evidence.

Do not represent an undeployed rewrite or mock response as a working sponsor
integration. Do not deploy live payment operations without separate approval.

## Deployment attempt — 2026-11-26

The operator authorized a small billed Cloud Run staging deployment (maximum one
instance), with database options and cost checked before creating a database.
The Firebase CLI is authenticated as the project owner, but the Google Cloud CLI
was authenticated as a different account and its attempt to inspect project
billing returned a permission error. No billing link, database, Cloud Run service,
or Hosting release was created in this attempt. An owner-account Cloud CLI login
and database-specific approval are pending.

One option is a single-zone Cloud SQL Enterprise PostgreSQL `db-f1-micro` in
`us-central1` with 10 GiB HDD. Google lists $0.0105/hour for the instance and
$0.000123288/GiB-hour for HDD storage: at 730 hours, approximately $8.57/month
for those two components. Backups, network, Cloud Run, image/build and other
usage are additional; actual pricing and free credits may differ. Shared-core
instances have no Cloud SQL SLA. Source: [Cloud SQL pricing](https://cloud.google.com/sql/pricing).

## Provisioning checkpoint

The operator approved billed staging and the described database. Billing was
linked using a temporary `roles/billing.projectManager` grant to the billing
administrator; that grant was removed immediately afterward. The isolated
Cloud SQL `dealpilot-staging-pg` was requested in `us-central1` as PostgreSQL 17,
Enterprise `db-f1-micro`, 10 GiB HDD, zonal, with daily backups and auto-increase
disabled. Artifact Registry repository `dealpilot-staging-images` and a dedicated
Cloud Run service account were created. These resources can incur charges. This
checkpoint does not establish a working app or a completed deployment.

A disposable local database exposed a missing `libpq` runtime dependency in the
container, which was added to the Dockerfile. The initial smoke test also used an
incorrect health path (`/health` rather than `/api/health`); a corrected test
must pass before deployment. Do not treat this pre-fix attempt as a successful
integration test.

The allowlisted application image from commit `4bd4496` was built, exercised
against disposable local PostgreSQL, and uploaded to private Artifact Registry.
The shop and health endpoint returned 200, protected users returned 403, and
PostgreSQL schema creation was verified. Readiness returned 503 without PayPal
credentials. Cloud SQL was still provisioning when recorded; no Hosting release
or public URL had been verified at this checkpoint.

## Deployed staging — 2026-11-26

Firebase Hosting: https://dealpilotai-hackathon-261126.web.app/ . Cloud Run
revision `dealpilotai-staging-00001-kbv`, region `us-central1`, maximum instance
count 1, serves image digest
`sha256:5faac2c764df4c2e54a8d3e98f6d7f97dcd2c0bbb7d7d7ea645befa5e714fc1e`
built from tracked application source at commit `4bd4496`. Firebase Hosting
version `7501b57b1e283662` directs traffic to the service. PostgreSQL instance
`dealpilot-staging-pg` is RUNNABLE with automatic backups. The SQL user has
schema create access but no CREATEDB, CREATEROLE, or cloudsqlsuperuser
membership. Cloud SQL Data API was disabled after administrative setup.
Application credentials are stored in Secret Manager; no local `.env` or
production database was deployed.

Public requests to `/`, `/shop`, and `/api/health` returned 200; `/api/users`
returned 403. `/api/ready` returned 503 with `commerce_storage=true` and
`paypal_credentials_present=false`. This is a sandbox-only staging environment: no
PayPal credentials or live payments are enabled, and CMC/Telegraph integrations
are disabled. A public storefront does not establish hackathon readiness or
production readiness. Desktop and mobile viewport browser loads of `/shop`
returned 200.

Billing is linked and the database incurs charges while running, with additional
storage, backup, and other usage charges possible. The one-instance limit is
not a hard spending cap. See [Cloud SQL pricing](https://cloud.google.com/sql/pricing)
and [Cloud Run pricing](https://cloud.google.com/run/pricing).

## Assistant update

Application revision `dealpilotai-staging-00002-86n` serves commit `bf34860`.
An authorized Featherless key is bound from Secret Manager; the verified model
is `Qwen/Qwen3-8B`, with zero automatic retries, output capped at 768 tokens,
and a per-process aggregate rate limit. These are not a durable spending cap.
A real request through the public popup returned a grounded model result. No
PayPal credentials or live payments were enabled. `ifdeal.tech` ownership is
active in Firebase but the certificate was still validating, so its HTTPS URL
was not verified as working. Billing remains active.

## 2026-11-26 custom-domain update

`https://ifdeal.tech` serves Cloud Run revision `dealpilotai-staging-00003-jvz`
(app commit `fc13fb6`); HTTPS certificate validation and a live mobile
Featherless assistant request succeeded. Merchant accounts remain disabled
pending ingress and tenant integration gates. CMC, Telegraph and live payments
remain disabled. Readiness returns 503 while payment prerequisites are absent.

## 2026-11-26 assistant-selection update

Revision `dealpilotai-staging-00004-699` serves app commit `5af4f56`; a
mobile live assistant request returned a Featherless catalog result with no
fallback. Checkout, individual merchant accounts, CMC and Telegraph remain
disabled; this does not establish payment or production readiness.

## 2026-11-27 shopper groundwork deployment

App commit `1675a46` is deployed as revision `dealpilotai-staging-00005-gg9`.
The assistant was verified with a real Featherless response. The shopper account
blueprint remains unregistered, and merchant accounts and sponsor-payment
features remain disabled pending the gates in the account plan.

## 2026-11-27 session correction

Revision `dealpilotai-staging-00006-tej` serves source commit `4eb0ccf`.
Flask's staging session cookie is now named `__session`, the cookie forwarded
by Firebase Hosting; old guest sessions are not carried over. After deployment,
the public domain retained the CSRF session across requests. A mobile popup
request reached Featherless and returned no catalog matches for its test query.
This is a staging deployment; the separate shopper session and merchant account
features remain disabled, and the existing release gates still apply.

## Corrected platform-source staging — 2026-11-27

Application `9f30473` is deployed as `dealpilotai-staging-00011-zum` with
100% traffic, pinned image digest
`sha256:0ee811e4cc6aaefda4dc43408214487b9eb0a147b981c7d19c36a552059d4ceb`.
Service and revision maxima are one. The existing owner-account deployment
authorization was used; no new database or live payment mode was enabled.

The no-traffic `00008-jeq` predecessor was rejected for fixture catalog exposure
and its tag removed. Its potential legacy inventory upsert needs audit; previous
staging values were not captured and records have not been deleted. The corrected
non-demo runtime neither loads fixtures nor seeds stock.

The custom-domain browser initially received a cached Firebase 404 while a
fresh-query control returned the app. Hosting was republished with:

```bash
firebase deploy --only hosting --project dealpilotai-hackathon-261126 --config deployment/firebase/firebase.json --non-interactive
```

Hosting version `ad2a47f09080f8f1`, release `1795766901865000`, now serves the
ordinary `https://ifdeal.tech` URL in mobile Chromium without cache-busting.
Root/shop and health return 200, session CSRF persists, catalog is empty and
the popup displays the expected 409 guidance. Payment readiness remains 503.
Account/community/messenger routes remain disabled (404). Five live sponsor
opt-in tests were not executed; none is described as settled or submitted.

The backend's minimal Firebase session IAM role is defined alongside the Hosting
configuration. Its two permissions are createSession and users.get; real browser
authentication is still an activation gate. Rollback target `00006-tej` remains
available; preserve database records when changing application traffic.

## Account safety source deployed — 2026-11-27 09:24 UTC

Application `509719a` now serves as `dealpilotai-staging-00014-toz`, 100% traffic,
image `us-central1-docker.pkg.dev/dealpilotai-hackathon-261126/dealpilot-staging-images/dealpilotai@sha256:b7916d76372a9e2d35e788559c55c98b1ba4b8976a02b0226f1a4d24a92e560a`. Public account/platform and payment gates remain off. Hosted
platform migration 007 was not applied and guest cutover is disabled.

A local Podman manifest digest was rejected as absent. Always resolve the pushed
tag with `gcloud artifacts docker images describe IMAGE:TAG --format=json` and
use `image_summary.fully_qualified_digest`; pull it and compare the verified
source label/config image ID before no-traffic deployment. A local RepoDigests
entry can differ from the registry's stored manifest. Do not repeat the failed
digest. A separate service description verifies traffic after promotion.

The Firebase plugin environment now points at `deployment/firebase` and this
existing project; no duplicate root firebase.json was created. Backup
`1795748400000` completed successfully at 04:30 UTC; PITR is off and a hosted
restore drill remains pending. See account_security_2026-11-27.json evidence.


## Current limited staging — 2026-11-27 18:36 UTC

Application bbc2d97 is promoted as dealpilotai-staging-00030-wix, 100% traffic,
through https://ifdeal.tech. Source-only image, no-traffic candidate and public
HTTPS/mobile/anonymous security checks pass. Configuration, schema 9 and service/
revision max 1 remain unchanged; no new payment controls. fe39fed is a later
local-test/CI-only update, not a new image. See [release](RELEASE_CANDIDATE.md) and
[sanitized evidence](evidence/qday_protocol_2026-11-27.json). Earlier deployment
and disabled-account notes above are historical observations, superseded by the
current release record; no production or hackathon readiness claim follows.


## Reservation checkpoint — 2026-11-27 18:51 UTC

Application 45d30c7 is promoted as dealpilotai-staging-00033-juc, 100% traffic,
through ifdeal.tech. Source-only build, isolated PostgreSQL boot, no-traffic and
promoted-domain/mobile/anonymous security checks pass. Runtime configuration,
secrets, schema 9 and service/revision max 1 unchanged. Internal QDay reservation
is not activated; no hosted migration or payment. Rollback 00030-wix; exact image,
CI and limits in [release](RELEASE_CANDIDATE.md) and
[evidence](evidence/qday_dispatch_2026-11-27.json). Follow-up 41aee98 is test/docs only.
