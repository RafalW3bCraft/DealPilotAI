# Telegraph PostgreSQL spending ledger

This is local engineering, **not an activated payment rail**. Public payments
remain disabled. The backend makes no HTTP calls, imports no SQLite records and
does not migrate or grant authority at application startup.

## Implementation boundary

`integrations/telegraph/postgres_escrow.py` subclasses the existing reviewed
`EscrowLedger`. The same grant, credential, intent, exact payload, idempotency,
revocation, expiry, cancellation and aggregate 50,000-atomic-USDC policy runs
through a closed SQL statement adapter. Unreviewed statements and mutations in a
read context are rejected before driver execution. Read transactions are also
database-enforced read-only.

All policy writes take fixed advisory transaction lock `709035470120260015` in
one separate statement before policy reads. Each transaction explicitly uses
READ COMMITTED: the losing writer sees the winner's commit after waiting. Grants
and unresolved holds from every actor/account/intent share the same cap inside
the canonical configured store. This does not coordinate another database,
another independently populated schema or legacy SQLite writers.

Dispatch commits before provider I/O. A timeout, lost commit acknowledgement or
conflicting job ID never causes an automatic resend or releases a possibly
chargeable hold. The only release is cancellation before dispatch. There is no
paid/settled state and no receipt-verification shortcut.

Limits: connection5s, pool wait5s with two connections/no overflow, lock5s,
statement10s and idle transaction10s. Failures produce generic errors without
connection strings/parameters. The backend has no retries or alternative store.

## Explicit migration and runtime roles

`migrations/015_telegraph_escrow.sql` is additive and runs atomically only through
`migrate_escrow`. Missing/partial/unmanaged objects fail closed. Repeating a valid
migration verifies it without resetting data. Runtime construction never migrates.
Both migration and policy writes share the same lock.

The migration stores a trusted-owner structural fingerprint: columns/types,
defaults/collations, constraints, index validity, trigger states/functions and
RLS configuration. Runtime recomputes it and compares the reviewed migration's
source checksum. This detects drift under a trusted migration owner; it cannot
prove correctness against a hostile database administrator who replaces both
schema and baseline. Owners/ACLs are excluded for restoration and checked
separately through runtime-role acceptance.

Default runtime construction requires a direct restricted login. It rejects
privileged session role-switching, dangerous role flags, reachable privileged or
predefined memberships, schema CREATE/ownership, history deletion/truncation,
marker mutations and updates to immutable columns. The literal boolean option
`allow_privileged_role=True` is exclusively for isolated migration inspection;
no route or application configuration exposes it. Do not use it for dispatch.

After an approved migration, the migration administrator can grant the dedicated
runtime role only the following rights, substituting the actual reviewed role
and schema. Create/login/secret provisioning requires the environment's operator;
the example creates no user and is not run automatically.

```sql
GRANT USAGE ON SCHEMA public TO dealpilot_telegraph_runtime;
GRANT SELECT, INSERT ON public.telegraph_escrow_grants,
    public.telegraph_escrow_attempts, public.telegraph_escrow_cancellations
    TO dealpilot_telegraph_runtime;
GRANT SELECT ON public.telegraph_escrow_migration TO dealpilot_telegraph_runtime;
GRANT UPDATE (held, revoked) ON public.telegraph_escrow_grants
    TO dealpilot_telegraph_runtime;
GRANT UPDATE (state, updated_at, job_id) ON public.telegraph_escrow_attempts
    TO dealpilot_telegraph_runtime;
```

Trusted internal Python interfaces, using environment-owned secret configuration:

```python
from integrations.telegraph.postgres_escrow import migrate_escrow, PostgresEscrowLedger

# Migration owner, explicit approved maintenance action; never at web startup.
# migrate_escrow(migration_database_url)

# Dedicated runtime login; neither this nor a balance authorizes a purchase.
# ledger = PostgresEscrowLedger(runtime_database_url)
# ... trusted server-only grant/dispatch policy; no arbitrary browser identities ...
# ledger.close()
```

## Cutover, backup, restore and recovery

1. Keep dispatch disabled. Inventory every legacy ledger and outstanding hold.
2. Freeze all legacy writers and retain immutable backups. An empty PostgreSQL
   store must never silently erase prior spending or uncertain attempts.
3. Reconcile/export legacy records with an independently reviewed import plan.
   No automatic import is implemented by this additive schema migration.
4. Approve migration, dedicated runtime credentials and one canonical database/
   schema. Verify schema, restricted login, network binding and authorization.
5. Test backup/restore, restart, idempotency and unknown-outcome recovery on the
   exact candidate before requesting a specific bounded external execution.

The actual isolated test dumps and restores only its randomly generated schema,
then verifies that review/job/payload/held records survive and cannot be replayed
or canceled. This proves snapshot preservation locally, not hosted recovery or
exactly-once provider billing. A stale snapshot can omit later dispatches: freeze
dispatch and reconcile all activity after its timestamp before any restored
system resumes. Never release unknown holds or blindly restore/retry a job.

Migration rollback after records exist is deliberately irreversible: retain the
tables, disable dispatch and use a reviewed forward repair. Rolling back code
must not route spending to a fresh/empty SQLite ledger. No DROP/down migration,
hosted DDL, database-role creation or hosted backup restoration is authorized by
this document.

## Acceptance and remaining work

RED checkpoint `dbc6759` ran46 failing tests against actual isolated PostgreSQL
because the backend was absent. Expanded tests cover concurrent caps/idempotency,
cancel/dispatch races, expiry after a confirmed lock wait, schema drift, immutable
history, restricted roles and escalation, lost commit acknowledgement, migration
rollback and snapshot restoration. Provider/account/catalog/authorization values
are synthetic. Final commands/counts/review are in the linked checkpoint evidence
and central test ledger. Source54e06f8 full regression passes1,913/5 opt-in
provider skips/38warnings,88.74% overall lines; independent10 actual DB cases and
17 adapter cases pass. [Exact checkpoint evidence](evidence/telegraph_postgres_2026-11-29.json).

Hosted cutover/role/recovery acceptance, trusted receipt and account-to-ledger
binding, actual supported result/accounting capture, authentic merchant terms
and a specifically approved paid request remain separate gates. This backend is
not wired into public routes and does not finish the Telegraph submission.
