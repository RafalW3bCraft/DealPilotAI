# Restricted operator guide

## Isolated browser review

Use the [fixture-based test](TEST_REPORT.md) first. A manually configured internal review requires a managed PostgreSQL platform, verified buyer accounts and a trusted test agent DID. A sample Reactive profile is refused. Apply `commerce.terminal3_consent.migrate_consents(engine)` after the platform migrations using an approved migration account. The web process checks migration 018's checksum and table at startup. It cannot apply the migration.

For this isolated configuration set `ENABLE_T3_QUOTE_REVIEW=true` and `T3_REVIEW_AGENT_DID` to the previously verified agent DID. Sign in as the buyer, hold stock on the merchant's fixed quote, then visit `/reservations`. [Inspect and withdraw consent](JUDGE_GUIDE.md). This setting cannot turn on login to Terminal 3, private execution or payment. Keep it off in hosted profiles until reviewed.

## Credit journal

Keep hosted dispatch off. Back up and test recovery before any approved upgrade. Stop workers and apply `commerce.terminal3_dispatch.migrate_dispatch(engine)` after migration 018. It checks or applies 019, 020 and [021](../../../../migrations/021_terminal3_presend.sql) in order. The final migration needs an exclusive table lock and sets a five-second lock timeout. Inspect any lock failure, checksum mismatch or unexpected constraint before resuming.

| State | Operator action |
|---|---|
| Pending, no attempt | Only the original claimant can advance to attempted. After expiry, reconciliation can atomically fence a delayed claimant and release the unsent hold. No provider lookup is needed. |
| `unsubmitted` | The original worker lost authority before sending, or the unsent claim expired. Expect zero cost, no receipt and no decision. Start again with a fresh quote. |
| `uncertain` after attempt or legacy unknown | Keep the maximum reserved. Block new calls under this agent. Use authenticated read-only lookup by original request ID. Never resend based on age or a timeout. |
| `withheld` | No disclosure. Check withdrawal, quote changes and expiry. A verified charge can exist without a visible result. |
| `completed` | Recheck authorization before displaying a decision. A positive check cannot authorize an order or payment. |

Monitor the age of unresolved jobs per agent and compare the ledger with authenticated provider evidence. A crash after committing `attempted` does not prove delivery. Legacy rows with a null phase keep their original uncertainty. Never expose private policy data, credentials or session identifiers in a support request. Roll back by stopping callers, disabling the site flag and retaining all journals and audit events. Do not restore an older sender against the upgraded journal.

## Recovery drill

In a disposable PostgreSQL cluster, create one legacy unresolved history and one completed history with controlled receipts, then quiesce writes. Export the isolated schema with `pg_dump -Fc -n <test_schema> dealpilot_test`. Restore into a **new empty disposable database** with `pg_restore --exit-on-error --no-owner` and the destination database specified explicitly. Set its search path to the restored schema, rerun migrate_dispatch(engine) and compare all dispatch, consent, checksum and audit records. Stop on any discrepancy. Use the [actual drill results](TEST_REPORT.md) as a reference. Hosted backups and restore permissions require separate verification.
