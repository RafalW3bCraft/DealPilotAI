# QDay PostgreSQL journal — internal, not activated

The journal in `integrations/aevum/journal.py` persists invoice terms, router
policies, reservations and verified receipt observations in PostgreSQL. It does
not authenticate users, sign, broadcast, mark invoices paid, consume inventory,
fulfill orders or expose a public wallet route. It is not a completed checkout.

## Authority and durability

A trusted server caller supplies the authenticated actor, immutable invoice and
canonical business reference. A browser must never choose those authoritative
values. A unique business reference prevents a second invoice for the same
reference **within one journal**; it does not establish platform order ownership
or prevent a caller assigning two references to the same order.

Each policy publication advances a database epoch using a compare-and-swap
against the caller's expected epoch. Every reservation locks the shared head;
stale workers fail even after restart. The confirmation floor cannot decrease.
Pause and resume are new epochs. An old reservation cannot silently switch to a
new router or policy, and a pause cannot recall calldata already returned.

The exact plan and policy epoch commit before calldata is returned. Identical
retries reuse the reservation. Different terms, actor, business reference or
policy fail closed. Expiry, policy changes and lost responses retain the original
reservation; they never automatically release a possibly signed payment attempt.

Receipt verification reads the original invoice/policy, performs the existing
strict router/RPC checks, then commits one immutable observation under the shared
head lock. A policy change during the network read retains the observation for
review. A unique `(chain_id, tx_hash)` prevents reuse by another journal invoice.
Repeated verification compares the canonical receipt, transaction and block with
the retained first observation; changed evidence cannot replace it.

`inspect` validates canonical retained plans and replays the stored receipt
through the verifier **without network calls**. It explicitly returns
`fresh_chain_check: false` and `settlement_journaled: false`. Its review flag is
historical/configuration metadata, not a current chain-finality assertion. A
subsequent failed network/reorganization check raises and retains the first
observation; it does not overwrite history or authorize fulfillment.

## Explicit migration

`migrations/011_aevum_journal.sql` is an independent journal **version 1**. It is
not platform migration 11: the hosted platform remains at schema 9. Neither app
startup nor construction of `AevumJournal` creates tables. Construction performs
read-only schema verification and rejects an unmigrated database.

Only an explicitly selected disposable or operator-approved PostgreSQL engine
may be passed to `migrate_journal(engine)`. Migration is transactional, serialized
by an advisory lock and repeatable. Partial, unknown or checksum-altered history
is rejected rather than repaired. No hosted journal migration has been run.

Database guards prohibit updates, deletes and truncation of historical rows.
The runtime checks required tables, migration checksum, key constraints, bound
trigger shape/state/schema, and checked-in trigger-function bodies. These checks
catch the tested drift cases; they are not protection against a malicious
PostgreSQL owner or superuser. Before activation, separate migration ownership
from the application role, restrict DDL/search-path authority and review grants.

Never drop or edit financial history to roll back an application. Disable callers
and retain the schema and all reservations/observations. Back up and test restore
before any hosted cutover. A legacy SQLite journal or another database/schema
remains a separate authority: inventory all historical claims and implement a
reviewed single-authority cutover before enabling a payment path.

## Reproduce the tests

Use the pinned Python development environment. `TEST_POSTGRES_URL` must select
an expendable PostgreSQL database named `dealpilot_test`; tests reject other
names and create/drop only their own generated schemas. Do not use production.

```bash
PYTHON_DOTENV_DISABLED=1 python -m pytest \
  tests/integration/test_aevum_journal_postgres.py \
  tests/commerce/test_aevum.py \
  tests/commerce/test_aevum_bound_invoices.py \
  tests/commerce/test_aevum_invoice_protocol.py \
  tests/commerce/test_aevum_shared_replay.py \
  tests/commerce/test_aevum_router_dispatch.py -q
```

The PostgreSQL transaction, concurrency and abrupt-worker-exit tests use a real
local database. All chain responses, wallets, offerings and invoices in these
tests are synthetic. They are not genuine Aevum settlement evidence. No private
key, funded wallet or public RPC is needed.

A supplementary local PostgreSQL 17.6 `pg_dump`/restore into a second disposable
container recovered the policy, reservation and first observation. Revalidation
passed and a new plan remained denied. The one-off driver was
`/tmp/dealpilot-journal-restore-check.py`; it is a verification artifact, not a
supported production recovery tool. Its dump hash/results are retained in
[checkpoint evidence](evidence/qday_postgres_journal_2026-11-28.json).
The first container attempt used an unavailable short image name; using the
existing fully qualified PostgreSQL image repaired the test environment.
No hosted restore or live financial recovery is claimed.

## Remaining implementation and activation gates

- Resolve actor, tenant, canonical order identity, quote and merchant recipient
  from authoritative platform records; coordinate inventory and all payment rails.
- Internal EOA proof and canonical held-quote preparation are now locally tested
  ([boundary](QDAY_WALLET_PROOFS.md)); bind them to the atomic financial order,
  verified session and payer before implementing buyer-visible consent/recovery.
- Complete an authoritative settlement/reconciliation workflow with durable
  review decisions and controlled reorganization handling. Observations are not paid.
- Reconcile legacy claims, provision reviewed grants and perform a hosted
  backup/restore/cutover and restart drill before activating this journal.
- Independently review the actual token/proxy implementation and router build;
  obtain explicit testnet deployment/payment approval and record real receipts.
- Finish the wallet UI, merchant receipts and judge reproduction workflow.

See [protocol](QDAY_INVOICE_PROTOCOL.md), [status](STATUS.md) and
[acceptance registry](ACCEPTANCE_MATRIX.json). SQLAlchemy transactions and
PostgreSQL row/advisory locks follow the versioned official documentation:
[SQLAlchemy 2.1](https://docs.sqlalchemy.org/en/21/core/connections.html),
[PostgreSQL 17 locks](https://www.postgresql.org/docs/17/explicit-locking.html).
