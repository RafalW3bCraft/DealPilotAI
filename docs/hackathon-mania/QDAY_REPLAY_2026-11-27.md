# QDay observation replay and history retention

Source `00dd90d`, branch `hackathon-mania`, 2026-11-27. This is local accounting
verification, not a completed Aevum invoice-payment integration.

The legacy and actor-bound invoice tables previously accepted the same transfer
independently, even in one database. Five new acceptance tests reproduced that
gap, concurrent duplicate claims, removable legacy bindings and historical
conflicts accepted at startup. Additive replay guards now coordinate these two
tables when both adapters use the **same authoritative SQLite file**.

Initialization takes a write transaction, checks retained claims, installs
case-normalized uniqueness and cross-table write guards, then commits atomically.
Conflicting historical claims block initialization for review; their rows and
verification evidence are preserved. Retained identity, merchant, amount, status
and transaction binding cannot be rewritten. Explicit primary-key, rowid and hash
collision guards also prevent SQLite `REPLACE` from deleting claims or evidence
through implicit deletes, even when an older connection disables recursive
triggers. Direct privileged schema destruction is outside this guarantee.

Independent review discovered the replacement/term/evidence gaps. Regression
tests initially failed, then passed after the repairs. The final focused suite
has **115 passed**, including 27 replacement/replay cases plus startup and
caller-transaction cases; the new replay helper has 100% Python line coverage.
This does not measure every SQL branch or prove financial safety. Five warnings
from existing SQLite test connections remain. Independent review ran 113 checks
and the two additional startup/transaction cases successfully.

```bash
python -m pytest tests/commerce/test_aevum.py tests/commerce/test_aevum_bound_invoices.py tests/commerce/test_aevum_shared_replay.py -q
```

These tests use synthetic receipts and disposable files. The startup event test
checks eventual detection of a concurrently committed conflict; it does not
deterministically observe precisely when SQLite attempts its lock.

## Upgrade and recovery limits

Before enabling a future workflow, inventory all existing invoice files, retain
backups/evidence and configure both adapters to one authoritative file. Constructor
initialization applies this additive local schema guard upgrade. It does not
perform a hosted migration or coordinate different files. A second independent
file, historical conflicting claims or an older unprotected deployment remains
a cutover blocker. Do not delete records, drop guards or create an empty ledger
to conceal a conflict. Resolve conflicts through an explicitly reviewed recovery
procedure that preserves history before resuming operations.

An exact ERC-20 transfer still lacks invoice-specific binding. Results remain
`requires_review`, not `paid`; there is no new signing, broadcasting or fulfillment
path. Complete the invoice-bound protocol, buyer wallet approval, authoritative
testnet verification and restart reconciliation before claiming this track works.

[Machine-readable results](evidence/qday_replay_2026-11-27.json),
[remaining gates](BLOCKERS.md), [acceptance registry](ACCEPTANCE_MATRIX.json).
