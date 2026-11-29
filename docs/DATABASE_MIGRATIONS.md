# Database migrations and recovery boundaries

Core commerce initializes migrations 001/002. Platform activation requires the
additive migrations 003–009 and their recorded SHA-256 checksums. Migration 009
adds tenant goods orders; it does not change the original unpaid-hold constraint.
No fictional merchant catalog is inserted by the platform runner.

Select the intended private database explicitly, then run:

```bash
python scripts/platform_admin.py migrate
```

`COMMERCE_DATABASE_URL` is required; this command does not load an arbitrary
workspace `.env`. PostgreSQL upgrades use an advisory transaction lock; SQLite
uses an immediate transaction. Applied checksum drift aborts the transaction.
The hosted managed profile calls `verify_platform_schema` read-only and fails
startup when required tables/checksums are missing. Checksums do not replace a
database privilege review or detect every possible manual schema alteration.

Before a hosted upgrade, capture and verify a backup and identify a compatible
rollback image. Hosted migrations 003–009 were applied during the reviewed
[account activation](hackathon-mania/HOSTED_ACCOUNTS_2026-11-27.md), after backup.
Hosted restore remains unverified. Local test-database upgrades are not hosted
migration evidence.

The independent `011_aevum_journal.sql` is journal version 1, outside that
platform registry. It has only been applied to isolated disposable PostgreSQL
schemas; application startup and the platform command do not run it. See the
[journal's explicit migration and activation boundaries](hackathon-mania/QDAY_POSTGRES_JOURNAL.md).

The optional `012_aevum_wallet_proofs.sql` is likewise independent wallet-proof
schema version 1, not platform migration 12. Only an explicitly selected PostgreSQL
engine may be migrated; the hosted schema remains unchanged. See
[wallet-proof installation and boundaries](hackathon-mania/QDAY_WALLET_PROOFS.md).

The actual migration, repeated/concurrent upgrade, foreign-key and retained-stock
tests are reproducible with the pinned development environment:

```bash
# TEST_POSTGRES_URL must select an expendable database named dealpilot_test.
python -m pytest tests/integration/test_platform_migrations.py \
  tests/integration/test_tenant_reservations_postgres.py \
  tests/integration/test_tenant_orders_postgres.py -q
```

The tenant race tests create and drop only their own generated schemas. Other
test fixtures can clear disposable data: never point these environment variables
at production. Keep credentials out of commands copied into public evidence.

A separate local schema 9 PostgreSQL dump/restore and new-process recovery drill
recovered REQUIRES_REVIEW, reconciled a completed provider double and recorded one
sale/decrement without provider mutations. Its scope/hash is in
[the evidence](hackathon-mania/evidence/tenant_orders_2026-11-27.json).
The one-off local driver was `/tmp/dealpilot-order-restore-check.py`; it is a
verification artifact, not a supported production restore tool. Hosted restoration,
retention, monitoring and an operational recovery drill remain release gates.

There is no automatic destructive downgrade. Preserve previous tables, session
cutover consumption records and financial history. After tenant payment activation,
an older hold-only image is not a compatible availability calculator; see
[payment recovery](PAYMENT_RECONCILIATION.md).
# Optional QDay goods migration13 — not automatic platform schema13

`migrations/013_qday_goods_orders.sql` is independent schema v1, applied only by
`commerce.qday_orders.migrate_qday_orders(engine)` after platform schema9,
wallet proofs and policy registry exist. It widens recipient/provider constraints
and adds immutable terms/receipt/review metadata; no hosted application occurred.
Tests preserve existing PayPal orders and demonstrate local PostgreSQL dump/restore
without a second stock debit. Hosted restore/grants and old-worker/legacy cutover
are still gates. An old PayPal-only binary must not run after QDay rows exist.
See [exact procedure and limits](hackathon-mania/QDAY_GOODS_ORDERS.md).
