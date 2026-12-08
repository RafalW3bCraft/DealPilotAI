# Reactive commerce advice worker

## Foreground/private local workflow — current

Runtime `cf21614` adds the bounded foreground scheduler, PostgreSQL worker fencing
and append-only restart progress, isolated labelled sample profile, private
verified-session workspace and reviewed-step wallet journal/browser UI. Follow
[the current operator guide](REACTIVE_LOCAL_OPERATOR.md) for explicit setup,
authority, receipt and recovery commands. [Checkpoint evidence](evidence/reactive_foreground_checkpoint_2026-11-30.json)
separates actual local infrastructure from synthetic chain/model tests and the
remaining genuine-execution/hosted acceptance gates. The older component-only
notes below describe earlier sources and are historical where they differ.

## Current local operating extension — 30 November 2026

Source `36fdfe6` adds the optional `016_reactive_operations.sql` migration; apply
014 first. Neither migration runs automatically at startup. No hosted schema,
foreground scheduler or private web interface is activated by this source.

`ReactiveOperations` retains deployment policies, organization-wide grant epochs,
per-chain discovery cursors, unique logical-event queue entries, 60-second leases,
and append-only observations/reconciliation. A new epoch supersedes all older
ones; expiration or revocation never restores an older epoch. Grants bind exact
SKU versions and provider/model, expire within one hour and allow at most two
attempts per organization per UTC day. Failed and uncertain calls count. Existing
`ReactiveAdvice` remains the sole quota debit and at-most-once dispatch boundary.
Queue binding commits in that same transaction. No billed claim is reclaimable.
Once an organization has an operating grant, legacy in-memory workers cannot
dispatch or publish through the older path. Retained history remains readable by
its current authorized actor using `from_operating_grant` and its retained policy.

The runtime database role must authenticate directly as a restricted LOGIN:
administrator connections using SET ROLE are rejected. Every operating transaction
rechecks effective privileges, ownership, dangerous inherited roles and schema
creation. Grant SELECT and only the documented journal INSERT/UPDATE columns;
never grant DDL, DELETE, TRUNCATE, TRIGGER or application role/catalog writes.
016 adds an inert `reactive_lock_marker` column to `platform_memberships`,
`merchant_storefronts` and `tenant_products`. UPDATE on those markers alone enables
PostgreSQL row locking; UPDATE on roles, approval, versions or product content is
rejected. The worker never updates a marker. Use a separate migration principal.
This scoped worker-role check does not certify the rest of the application's roles.
Rollback stops the worker and retains its claims, quotas and optional schema;
never erase records or lower counters to retry an uncertain model dispatch.

`integrations/reactive/discovery.py` adds fixed-endpoint log discovery and a shared
read budget. Origin scans cover at most 88 new plus 12 overlapping blocks and move
the cursor only after the complete response is validated and queued atomically.
Filters bind the reviewed contract/topic, with at most 100 blocks, 500 logs and 1 MiB
per response. Indexed correlation yields candidate references only; successful
canonical receipts, runtime pins and all three leg checks remain mandatory.
Wrap **every** discovery and verification reader in the same `ReadBudget` to count
all reads, including post-model checks, toward 500 attempts over at most 900 seconds.
The deadline is soft and checked around bounded transport I/O, not a hard wall-time
guarantee. No polling scheduler or durable cross-chain search progress exists yet.

Mapped catalog facts are locked/rechecked during final publication after the
post-model chain checks. Stale facts yield REVIEW without resetting the billed
claim. Completion metadata is optional, bounded and server-observed; it contains
model/response identifiers, usage and an output digest, not prompts or reasoning.
It is provenance, not an independent provider bill or on-chain transaction receipt.

The unsigned deployment planner recompiles artifacts against the pinned checkout,
predicts CREATE addresses, patches constructor immutables, and prepares six ordered
transaction intents. Its runtime hashes are predictions, never deployed evidence.
Its value-plus-execution-gas limits exclude separately assessed L2 data surcharges;
signing must remain blocked until a concrete surcharge-aware aggregate preflight,
wallet approval and durable unknown-send journal are ready. No signing UI is active.

[Local acceptance and open gates](evidence/reactive_operating_checkpoint_2026-11-30.json) ·
[Canonical dependencies](evidence/canonical_dependencies_2026-11-30.json).

The sections below describe the original explicit operator CLI. The recommended
new foreground workflow remains unfinished; do not treat the legacy CLI as a
replacement for its durable authority, setup or deployment gates.

This optional operator workflow connects three checked PriceGuard receipts to
the existing catalog-grounded AI service. It is implemented locally; no contract,
worker, schema or new route has been activated at `ifdeal.tech` by this checkpoint.
No genuine Reactive transaction loop is recorded. The simulation remains a test
diagnostic, never a substitute for deployment evidence.

## Trust and architecture

`integrations/reactive/verified_loop.py` checks the origin `PriceGuardTripped`,
Lasna `CallbackRequested`, and destination `Handled` logs. Each receipt must be
successful, belong to the configured chain/contract, occupy its canonical block
transaction position, satisfy confirmations and match an independently reviewed
runtime hash at that block. The event identity uses Ethereum Keccak of the four
ABI uint256 words: origin chain, block hash, transaction hash and log index. SKU,
reference/observed cents, request transaction/index and reactive sender must agree.
All three canonical blocks are reread after the other legs have been inspected.

Pins authenticate equality with operator-reviewed immutable deployments; they
do not audit arbitrary bytecode, proxies or an RPC operator. Two RPC endpoints
are not automatically independent consensus evidence. Twelve L2 confirmations
do not establish L1 finality. The origin's publisher-only `trip` method produces an
unverified signal, not an authoritative merchant price or market-data attestation.

`commerce/reactive_advice.py` uses the canonical approved merchant catalog.
Only current owner/operator membership in the selected approved organization may
claim or read a result. The caller must already be authenticated: actor strings,
the manifest and `inference_authorized=True` are internal configuration, never
public bearer credentials. There is no public worker route or automatic scheduler.

A grant binds an actor, organization, 1–20 explicit SKU hash mappings, expiry and
1–100 attempts per organization per UTC day. Use short grant lifetimes and a low
cap. Every run requires explicit inference authorization. Quota and the unique
logical-origin claim commit together **before** model dispatch. The identity
excludes the origin block hash so a reorganized copy of the same transaction/log
cannot trigger a second charge. Conflicting evidence/owner/grant/transport requires
review. Parallel delivery, restart and failure do not reset quota or retry a job.
The cap counts attempts, including unavailable or possibly billed outcomes; it is
not a dollar-denominated provider billing guarantee. SDK retries are zero and
the frozen timeout is at most 20 seconds; one completion requests at most the
existing 768-token output budget. Provider spending limits remain an operator gate.

Only a validated nonfallback recommendation reaches `COMPLETED`. Prices come from
the merchant catalog, cart proposals are omitted, and a change to the mapped
product's price/currency/version/availability during inference withholds the result.
The worker cannot purchase, change catalog data, release inventory or fulfill an
order. Injected callable models retain `synthetic-model` provenance even when a
configured provider name says otherwise. A `provider-response` label identifies
the configured SDK path; submission evidence still needs an actually observed run.

## Durable states and recovery

| State | Meaning | Automatic retry |
|---|---|---|
| `CLAIMED` | Dispatch reserved; inference may have run before a crash | Never |
| `COMPLETED` | Grounded nonfallback result retained | Never |
| `UNAVAILABLE` | No publishable model result; costs may still have occurred | Never |
| `REVIEW` | Authority/expiry changed around dispatch or result persistence | Never |

Reads check retained evidence and result hashes and recompute the grant/event/
policy/transport binding. Historical `get` returns `fresh_chain_check:false` and
must not be presented as current chain canonicality or current catalog pricing.
A repeat `run` checks chain evidence again but does not invoke the model again.
Pending claims stay visible; no deletion, age-based retry or quota reset is offered.
There is no automatic operator resolution or new-call approval flow for ambiguous
jobs yet. Do not work around that by deleting or modifying a row.

The optional additive migration is `migrations/014_reactive_advice.sql`, schema1,
separate from platform9. It does not modify existing commerce tables or seed data.
Startup only verifies columns/types, checksum, owning-table constraint definitions,
validated/nondeferrable keys, and exact enabled trigger/function definitions.
Guards reject changing claim identities/evidence, rewriting terminal history,
deleting/truncating retained history, and reducing/resetting usage. They do not
defend against a privileged DBA who disables guards or forges all hashes.
Use a migration role for DDL and a restricted runtime role for SELECT/INSERT and
the required state/result/usage UPDATE columns; grant no DDL/DELETE/TRUNCATE.

## Reproduce deterministic verification

Use the pinned repository Python environment, with a disposable PostgreSQL database
named `dealpilot_test` only. Tests generate/drop their own private schemas.

```sh
python -m pip install -r requirements.txt
python -m pip check
python -m pip_audit -r requirements.txt
PYTHON_DOTENV_DISABLED=1 python -m pytest \
  tests/commerce/test_reactive_verified_loop.py \
  tests/integration/test_reactive_advice_postgres.py \
  tests/security/test_reactive_runtime.py tests/commerce/test_reactive_advisor.py -q
```

Export `TEST_POSTGRES_URL` for that disposable database; no production URL. Tests
use synthetic RPC, catalog fixtures and models. Existing [local contract
instructions](../../integrations/reactive/README.md) compile against the pinned
official Omni library and execute in an in-memory EVM, not Lasna.

The restore case also needs `pg_dump`/`psql` compatible with the server (PostgreSQL17
in this checkpoint), or `REACTIVE_TEST_PG_CONTAINER` naming its Docker container
so matching clients run there. It backs up/drops/restores only the fixture's
generated private schema in `dealpilot_test`. Hosted restore is still unverified.

## Explicit operator commands

The CLI never loads `.env`, deploys, signs, sends funds or retries. Install the
optional requirements, review/commit runtime changes and prepare a private JSON
manifest. There are deliberately no default deployment addresses or sample
transaction hashes. Required shape:

- `version`: integer1.
- `policy`: `origin`, `reactive`, `destination`, each containing integer `chain_id`,
  actual `contract`, reviewed `runtime_hash` and integer `confirmations`.
- Optional `grant`: `actor`, `organization_id`, `sku_bindings` (hash → exact SKU),
  integer Unix `expires_at`, integer `max_daily_calls`; required for `run`/`get`.

Origin and destination support Base Sepolia84532 or Unichain Sepolia1301, at least
12 confirmations; the middle leg must be Lasna5318007, at least one confirmation.
The fixed HTTPS public RPCs are rate limited, suitable for bounded verification,
and explicitly unsuitable for production-scale polling. Responses are bounded to
1MiB, socket inactivity to5s, the shared operation to24 reads/30s **soft** elapsed
time. Redirects, custom URLs, credential headers, writes and auto retries are denied.
Soft time and inactivity limits are not hard wall-clock execution deadlines.

First, verify actual receipts without a model or database write:

```sh
python scripts/reactive_advice.py verify --manifest /private/reactive.json \
  --origin-tx "$ORIGIN_TX" --origin-log "$ORIGIN_LOG" \
  --reactive-tx "$REACTIVE_TX" --reactive-log "$REACTIVE_LOG" \
  --callback-tx "$CALLBACK_TX" --callback-log "$CALLBACK_LOG" \
  --output /private/new-correlation.json
```

For a reviewed staging database, first back up and test restore, then export its
explicit `COMMERCE_DATABASE_URL` in the operator terminal and apply the optional
migration with its authorized DDL role:

```sh
python scripts/reactive_advice.py migrate --output /private/new-migration.json
```

Stop older workers before changing operational grants. Export the chosen
`AI_PROVIDER`, `AI_MODEL` and corresponding provider API key privately; never put
keys in the manifest, command text, public evidence or chat. Run the same three
references with command `run` and `--authorize-inference` only after the operator
has approved that bounded provider cost. Dirty tracked files or untracked worker
sources reject a model run. Output records the commit, tracked state and hashes
of selected worker files (not an exhaustive release manifest). Output files are
new-only and0600; a failed command can leave an empty output file, not success
evidence. Do not blindly repeat a `run`: inspect the durable claim first.

```sh
python scripts/reactive_advice.py get --manifest /private/reactive.json \
  --id "$ADVICE_ID" --output /private/new-history.json
```

Rollback stops the optional worker and revokes its access while preserving the
three tables and history. No downgrade drops claims or refunds consumed quota.
Hosted backup/restore, reviewed role grants and monitored claim-age/quota/provider
alerts still need operational acceptance before scheduling it.

## Official references checked 2026-11-28

- [Reactive Meets AI and execution/submission requirements](https://blog.reactive.network/reactive-omni-buildathon-thirty-days-to-find-out-what-one-second-buys/).
- [Omni LogRecord, onlySystem and callback request](https://dev.reactive.network/reactive-contracts).
- [Supported chains and callback proxies](https://dev.reactive.network/origins-and-destinations).
- [Lasna chain and RPC](https://dev.reactive.network/reactive-mainnet).
- [Base network/RPC limits](https://docs.base.org/get-started/connect-to-base).
- [Unichain network/RPC limits](https://developers.uniswap.org/docs/unichain).

Remaining qualifying gates: reviewed/authorized testnet deployment and funding,
actual correlated origin/request/callback transactions, authentic mapped offerings,
an approved genuine model run on those observations, hosted/judge reproduction,
build-window/reuse disclosure, registration and public repository/video submission.
No entry is `READY_TO_SUBMIT` from these local tests alone.
