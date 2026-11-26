# Firebase staging preparation — 2026-11-26

Firebase project `dealpilotai-hackathon-261126` was created at the user's request.
The project is on a plan without billing as of this check. No hosting release,
Cloud Run service, external database, or public application URL has been deployed.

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
