# Migration and recovery procedures

Use PostgreSQL for a future pilot. SQLite remains supported for local development;
Telegraph's grant ledger currently requires SQLite and blocks pilot acceptance.
Migration 002 adds inventory tables and fulfillment state without rewriting PayPal
captures, quote snapshots or provider events. Identity/catalog/evidence schemas are
additive. Legacy commerce remains one merchant domain pending the tenant migration.

Before migration: stop writers and retries; record the current commit, DB version,
row counts and counts/sums of verified PayPal captures. Use `pg_dump --format=custom`
to a private encrypted backup destination. For SQLite use Python's SQLite backup API
with the app stopped; do not copy an active DB without its WAL. Back up the identity,
Telegraph, Aevum and commerce databases together and retain the matching commit.

Restore to an isolated database first with `pg_restore --no-owner --dbname=...`.
Point a clean checkout at that database, initialize storage, run migration and verify
capture identifiers, currencies, totals, quote snapshots and event state are unchanged.
Exercise restart recovery and reservation counts before accepting any traffic.

Rollback: stop writers; keep the migrated database and immutable evidence. For this
additive migration prefer running the previous application against a verified copy.
Never drop financial/evidence tables to roll back. If a snapshot restore is necessary,
reconcile all provider activity since the snapshot before reopening; a DB restore
cannot undo a remote payment. Unknown outcomes retain reservations and spend holds.

The existing `scripts/retry_paypal_webhooks.py` is bounded; operate it with the
original provider event identity. Never run a blind payment retry. No deploy, remote
backup or restore against user payment data has been performed in this session.

## Local staging preparation

`deployment/compose.yaml` prepares PostgreSQL and a non-root Gunicorn application,
listening only on localhost. Supply an ignored `.env.staging` with a strong Flask
secret, the `postgresql://dealpilot:...@database:5432/dealpilot_staging` commerce URL,
explicit demo/sandbox settings, and the staging database password through the local
shell environment. It is not a public pilot deployment. Do not reuse production
secrets or restore customer data into it. Validate with `docker compose -f
deployment/compose.yaml config --quiet` before building. Container health checks
prove process liveness; `/ready` remains the application dependency gate. Structured
request logs emit generated correlation IDs, route patterns, status and duration;
request bodies, secrets and query strings are omitted.
