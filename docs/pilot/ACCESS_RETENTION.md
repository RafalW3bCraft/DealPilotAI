# Bounded access-record maintenance

The internal `cleanup-expired` command previews one batch by default. It removes
only old expired browser sessions and quota windows when `--apply` is explicit.
It has no public route, scheduler, provider call, catalog or payment authority.
This does not complete the hosted monitoring, restore or privacy acceptance gates.

Use the correct reviewed checkout and an explicitly exported
`COMMERCE_DATABASE_URL`; the command never loads `.env` or chooses a default DB.
The platform migration checksums and required table names are verified inside
the same transaction as cleanup, after timeout configuration. No schema is
created. This checks the existing platform gate, not every possible schema drift.

```sh
python scripts/platform_admin.py cleanup-expired --batch-size 500
python scripts/platform_admin.py cleanup-expired --batch-size 500 --apply
```

The first command is read-only. Review its counts and selected environment before
running the second. At most500 rows **per table** are inspected/deleted by default;
`--batch-size` permits1–1000. A fixed cutoff is the operator clock minus3600
seconds; `--grace-seconds` permits3600–604800. Counts are the selected batch, not
the entire backlog. More work may remain even if a batch deletes fewer rows,
because PostgreSQL skips records locked by another transaction. Schedule a new
bounded run later instead of looping or immediately retrying a failed batch.

The JSON report includes cutoff, grace, limit, mode, per-table counts and an
audit ID for applied work. No cookie, encrypted payload, quota hash, user data
or database URL is emitted. Applied counts and an aggregate audit event commit
atomically. A failed audit or preflight rolls back both deletions. The service
actor `internal-maintenance` identifies this operation; it does not impersonate
a Firebase user or prove that a website owner logged in.

PostgreSQL workers partition eligible rows using row locks/`SKIP LOCKED` and
retain paired composite quota keys. Each SQL statement has a3s timeout and lock
waits a1s timeout, including preflight and audit. The CLI sets a5s database
connection timeout. SQLite writes use `BEGIN IMMEDIATE` and a1s busy timeout.
These limits are not a total process deadline or a guarantee about OS/DNS/event
loop behavior. Use an external job timeout and failure alerts when scheduling.
The internal library accepts a caller-owned engine; that caller controls pool
checkout and connection settings. The production CLI always requires managed
schema verification. Standalone test engines may explicitly omit that gate.

Active/recently expired sessions and unexpired quota windows remain. Expired
tokens are already rejected by the normal session loader; cleanup does not
extend or refresh them. Guest cutover journals, identity links, merchant roles,
orders, inventory claims, receipts, sponsor history and existing audit rows are
never deleted. **This is not inventory expiration or payment reconciliation.**
Unknown/ambiguous financial outcomes continue to retain stock and evidence.

## Operating prerequisites

Before hosted scheduling, review a backup/restore rehearsal, retention policy,
clock synchronization, job identity and database grants. The maintenance role
needs table/schema visibility, SELECT on migration checksums and both access
tables, DELETE only on `browser_sessions`/`request_windows`, and INSERT on
`platform_audit_events`. It needs no financial-table write privilege, DDL, role
administration or Firebase key. Do not repurpose the broad migration credential.
No role/grant or hosted batch was created/run by this checkpoint.

Start with a dry run and compare the owner dashboard's backlog counts. Keep
aggregate job results, exit status, duration and audit correlation. Alert on
failure, increasing backlog or repeated zero progress. On contention investigate
long transactions before another run. On a partial/unknown client outcome, inspect
the retained audit rather than assuming a deletion committed. Physical deletion
cannot be undone without a reviewed isolated restore; never rewind financial
history to restore access-cache rows. Disable the job to roll back scheduling.

## Verification

```sh
PYTHON_DOTENV_DISABLED=1 python -m pytest -q \
  tests/commerce/test_access_cleanup.py \
  tests/integration/test_access_cleanup_postgres.py \
  tests/security/test_access_cleanup_cli.py
```

PostgreSQL tests require `TEST_POSTGRES_URL` naming the disposable
`dealpilot_test` database; generated private schemas only.26 focused checks
cover default dry run, paired keys, batch/grace validation, parallel workers,
locked rows/checksums/audit, rollback, generic CLI failures and preservation of
financial/guest history. Independent26 plus contention probes passed. Tests
use synthetic records and do not establish a hosted operational run.
