# QDay goods order boundary — optional, not hosted

`commerce/qday_orders.py` implements an optional PostgreSQL-only goods rail.
An opt-in protected Flask/browser adapter is now implemented in source
384d688; see [wallet workflow](QDAY_WALLET_CHECKOUT.md). It is not installed in
the hosted database or enabled for public payments. No operator wallet signature, deployment or payment has
been executed. Local settlement evidence uses synthetic RPC responses.

## Implemented authority and accounting

- Explicit `MerchantTokenTerms`: integer tUSD8 units, recipient and current
  catalog version. This is trusted server configuration awaiting a real merchant
  approval workflow; a USD catalog quote does not establish a token conversion.
- A fresh session-bound EOA proof is checked under the canonical quote/product
  transaction. Shared `tenant_goods_orders.quote_id` uniqueness excludes a
  second QDay or PayPal order. The held quantity transfers atomically without
  changing physical stock; rollback preserves the original unpaid hold.
- Prepared display terms identify token/decimals, network, payer, recipient,
  router, shared policy epoch, amount and expiry. No calldata is exposed here.
- Explicit buyer consent must echo the displayed digest with the same trusted
  session. The final timestamp is checked after proof verification. The pending
  payment state and consent commit **before** exact approval/payment calldata
  can escape. Wallet approval remains separate for each transaction.
- Shared journal policy epochs fence paused/stale workers before and after RPC.
  This adapter reuses the policy registry only. Its own immutable terms and
  receipt ledger commit with the financial order/stock; it does not pretend that
  separately committed experimental journal methods are one transaction.
- Fresh router verification checks immutable invoice identity, parties, asset,
  integer amount, chain, calldata, canonical block, logs, runtime pins and
  confirmations. One transaction records receipt plus PAID and one stock debit.
  The first transaction/evidence cannot be replaced; retries debit nothing.
- Historical reads replay retained evidence offline, checking its digest and
  invoice/commitment/capture bindings. They return `fresh_chain_check: false`.
- A fresh, otherwise valid canonical contradiction records a monotonic review
  flag while preserving the first receipt and already-consumed stock. It blocks
  subsequent manual fulfillment, including a concurrent stale eligibility read.
- Buyer/staff manual fulfillment follows paid → processing → ready → delivered
  → buyer-completed permissions with optimistic versions and an audit note.
  It does not assert automatic shipment or a refund.
- All PayPal entrypoints, listings, mutation guards and cleanup exclude QDay.
  Only unsent PREPARED orders expire/cancel; an uncertain payment retains stock
  after quote/proof expiry, service restart or a lost response.

## Optional migration and recovery

`migrations/013_qday_goods_orders.sql` is independent schema v1, **not** automatic
platform migration 13. Base managed platform schema remains 9. Existing core
migration checksums and PayPal data are preserved. Only an explicit call to
`migrate_qday_orders(engine)` may widen recipients/rails and create the terms
ledger, after platform, wallet-proof and policy schemas exist.

The migration is transactional, advisory-locked and repeatable. Construction
verifies checksum, required nonnullable fields, keys, local/validated foreign
keys, exact rail CHECKs and immutable guard body/type/conditions. Equivalent
literal array casts after PostgreSQL dump/restore are normalized narrowly;
CHECK(TRUE), unvalidated constraints and altered guards remain rejected.

Before hosted migration: take an approved backup, prove restore, exclude all
old workers and test the actual database role/grants. **An older PayPal-only
binary is not a safe rollback after QDay rows exist.** Prefer a compatible
forward fix or a verified coordinated restore; never delete financial history.
Local isolated dump/restore is tested and is not a hosted restore drill.

## Activation gates still open

1. Authentic approved merchant offerings, distinct recipient and expressly
   approved tUSD8 prices. Constructor terms alone are not a merchant UI.
2. Reviewed token implementation/proxy behavior, reproducible router build,
   bounded operator-approved testnet deployment and pinned runtime policy.
3. Protected HTTP and wallet UI are locally implemented/tested, deriving actor
   and current nonrevoked server-session hash, with explicit consent, wallet
   changes, rejection and recovery handling. Hosted validation remains.
4. Merchant approval of actual token terms and hosted wallet compatibility;
   local browser/provider doubles do not establish actual wallet execution.
5. Legacy invoice/SQLite/journal cutover and replay ownership, managed schema
   integration, old-worker exclusion, grants and hosted restore/recovery.
6. Background canonicality checks, negative-outcome/reorg review and authorized
   resolution. Generic RPC failure alone does not revoke historical PAID;
   reconciliation must be invoked to detect a valid canonical contradiction.
7. Actual wallet-approved transaction and correlated router/asset receipt,
   hosted journeys and exact-candidate CI before public activation.

No live-money production or complete submission is certified by this boundary.

## Reproduction

Use pinned `requirements-dev.txt` and `requirements-qday.txt`. Point
`TEST_POSTGRES_URL` only to a disposable database named `dealpilot_test`:

```bash
python -m pytest -q tests/integration/test_qday_goods_orders_postgres.py
```

The test creates a generated private schema and removes it afterward. Local
restore testing requires PostgreSQL 17 `pg_dump`/`psql`; CI uses the PostgreSQL
17 service container's own clients via `QDAY_TEST_PG_CONTAINER`. All identities,
offerings, signatures and RPC payment responses in these tests are synthetic.

## Genuine wallet funding observation

At 2026-11-28 07:24:26 UTC, a bounded read-only RPC check of the operator-supplied
public address confirmed **1 tQDAY and 5 tUSD8**, chain 44005, six asset decimals
and empty account code at block 4,326,196, with the block hash rechecked.
[Evidence](evidence/qday_wallet_funding_2026-11-28.json). No faucet transaction
hash was supplied/correlated; funding is not control or invoice settlement.
The address is not installed as a global merchant recipient or signing secret.
