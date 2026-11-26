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
