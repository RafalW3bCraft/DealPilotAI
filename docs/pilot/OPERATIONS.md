# Migration and recovery procedures

The hosted platform uses PostgreSQL with managed platform migrations 003–009.
SQLite is a local-development option, not shared Cloud Run payment storage.
The tenant catalog, accounts and support records are separate from the disabled
legacy single-merchant PayPal checkout. Startup must not seed stock or migrate
optional sponsor ledgers.

Telegraph now has a tested PostgreSQL grant ledger; its hosted canonical-store
cutover is **not activated**. Follow the [cutover and recovery contract](../hackathon-mania/TELEGRAPH_POSTGRES_STORE.md)
before replacing a file-backed ledger. Preserve every unresolved hold/job; separate
stores do not share one spending ceiling. QDay and other optional migrations also
require their own reviewed migration and restricted runtime grants. Shipping
application source does not activate those schemas or establish settlement.

Before migration: stop writers and retries; record the current commit, DB version,
row counts and counts/sums of verified PayPal captures. Use `pg_dump --format=custom`
to a private encrypted backup destination. For SQLite use Python's SQLite backup API
with the app stopped; do not copy an active DB without its WAL. Back up the identity,
Telegraph, Aevum and commerce databases together and retain the matching commit.

Restore to an isolated database first with `pg_restore --no-owner --dbname=...`.
Point a clean checkout at that isolated database, apply the explicitly selected
reviewed migrations, and verify
capture identifiers, currencies, totals, quote snapshots and event state are unchanged.
Exercise restart recovery and reservation counts before accepting any traffic.

Rollback: stop writers; keep the migrated database and immutable evidence. For this
additive migration prefer running the previous application against a verified copy.
Never drop financial/evidence tables to roll back. If a snapshot restore is necessary,
reconcile all provider activity since the snapshot before reopening; a DB restore
cannot undo a remote payment. Unknown outcomes retain reservations and spend holds.

The existing `scripts/retry_paypal_webhooks.py` is bounded; operate it with the
original provider event identity. Never run a blind payment retry. A successful
Cloud SQL backup record does not establish successful restore or reconciliation.
The [current release record](../hackathon-mania/RELEASE_CANDIDATE.md) distinguishes
actual isolated restore tests from hosted operating acceptance.

## Hosted database controls

On 29 November 2026, read-only metadata confirmed the existing staging PostgreSQL 17
instance has automatic backups enabled, seven retained backups, and recent
successful automated backups. Deletion protection was enabled and subsequently
read back as true. Point-in-time recovery remains disabled. No database, paid
restore instance, payment record, runtime grant or backup schedule was created or
changed by that protection update. Hosted restore, restricted-role, monitoring,
incident response and historical credential-revocation acceptance remain open.

## Local staging preparation

`deployment/compose.yaml` prepares PostgreSQL and a non-root Gunicorn application,
listening only on localhost. Supply an ignored `.env.staging` with a strong Flask
secret, the `postgresql://dealpilot:...@database:5432/dealpilot_staging` commerce URL,
explicit demo/sandbox settings, and the staging database password through the local
shell environment. It is not a public pilot deployment. Do not reuse production
secrets or restore customer data into it. Validate with `docker compose -f
deployment/compose.yaml config --quiet` before building. Container health checks
prove process liveness; `/api/ready` is the application dependency gate. It checks
the existing commerce storage whenever accounts, platform or checkout are enabled.
Each enabled platform payment rail must be installed; QDay-only does not require
PayPal credentials. This is connectivity/configuration readiness, not a provider
health, schema-integrity or settlement certificate. Structured
request logs emit generated correlation IDs, route patterns, status and duration;
request bodies, secrets and query strings are omitted.
