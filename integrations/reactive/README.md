# Reactive PriceGuard integration

The optional [verified commerce advice worker](../../docs/hackathon-mania/REACTIVE_WORKFLOW.md)
now checks three runtime-pinned receipt legs and bridges them to a PostgreSQL
at-most-once, permission-scoped AI job. Its operator CLI is explicit and inactive
by default. Synthetic tests are not deployed or genuine sponsor evidence.

These contracts are disabled and undeployed. They compile against the official
[Omni library](https://github.com/Reactive-Network/reactive-lib-omni) at revision
`3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8`. The official
[reactive contract](https://dev.reactive.network/reactive-contracts) and
[callback contract](https://dev.reactive.network/callback-contracts) interfaces
specify `react(LogRecord)` and both callback authentication checks.

The deployer alone can set a nonzero destination. The event identity is the hash
of origin chain, block hash, transaction hash and log index from Omni's LogRecord.
Repeated deliveries of the same record request one callback; the receiver also
ignores repeated callbacks with that identity. This does not establish chain
finality: a reorganization can give the same transaction a new identity. A failed
or lost callback is not automatically retried by these contracts, and changing the
recipient does not transfer previously requested events to the new recipient.
Production needs an explicit finality, retry and reconciliation policy.
The Python loop remains a simplified diagnostic simulation, not an EVM or chain trace.

To reproduce the local contract test with Node 22 and git (no wallet, funds or
network transaction):

```sh
git clone https://github.com/Reactive-Network/reactive-lib-omni.git /tmp/dealpilot-reactive-lib-omni
git -C /tmp/dealpilot-reactive-lib-omni checkout 3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8
npm ci --prefix integrations/reactive --ignore-scripts --no-audit --no-fund
REACTIVE_LIB=/tmp/dealpilot-reactive-lib-omni npm test --prefix integrations/reactive
```

The local EVM test injects a simulated system contract; it does not prove real
subscription delivery, proxy behavior, funding, chain finality, or deployment.
The npm lockfile pins EDR 0.26.0, ethers 6.17.0 and solc 0.8.39. Install scripts
are disabled. The shared local EVM helper creates disposable accounts and a
fixed genesis clock; it reads no operator wallet or RPC configuration. Verify the
checked-out SDK revision when using an existing clone, and run
`npm audit --prefix integrations/reactive --audit-level=low`. Neither the package
nor the test contacts a chain or deploys outside the local in-memory EVM.

The separate offline build command emits compiler artifacts without creating an
EVM, accounts or transactions. With the pinned checkout and installed packages
above, choose a new absolute output path in a trusted local directory:

```sh
npm run build --prefix integrations/reactive -- \
  --library /tmp/dealpilot-reactive-lib-omni \
  --output /tmp/dealpilot-reactive-artifacts.json
REACTIVE_LIB=/tmp/dealpilot-reactive-lib-omni npm run test:build --prefix integrations/reactive
```

The JSON contains the three contract ABIs, creation bytecode, runtime **templates**,
immutable and link references, exact compiler version, compiler `soljson.js`
SHA-256, explicit compiler settings and their SHA-256, contract source hashes,
import hashes, and the pinned Omni revision. The settings hash covers recursively
key-sorted compact JSON. Identical inputs produce identical bytes; timestamps and
machine-specific paths are excluded. This is reviewable compiler output, not an
audit or deployed evidence. Constructor immutables must be patched during actual
deployment; a template hash cannot supply the worker's deployed runtime pin.
The eventual deployed code and constructor configuration require separate review.

The build requires a clean pinned library `src`, including no ignored or untracked
files, and checks every import's contents against its pinned Git blob. Imports
cannot traverse paths or follow symlinks. The output must be a new file: existing
files, symlinks and symlink parents are rejected. Use an operator-controlled local
directory; these path checks do not isolate it from concurrent replacement by
another local process. The build never loads `.env`, wallets, RPC configuration,
deployment tools or inference providers. Package script additions do not change
the dependency graph or require lockfile changes.

## Offline unsigned deployment plan

`scripts/plan_reactive.py` joins the pinned compiler and six-intent planner into
one explicit offline command. It requires Node22, the canonical Python
dependencies, a clean pinned library and a reviewed input file. It never loads
`.env`, sends RPC requests, starts a wallet, issues an inference grant or broadcasts.

The input is one JSON object with **only** these fields:

| Field | Required contents |
|---|---|
| `actor` | Direct deployer public EOA address; never a key |
| `nonces` | Exact `84532`, `5318007`, `1301` keys with canonical decimal strings |
| `gas` | Exact `deploy-origin`, `deploy-reactive`, `deploy-callback`, `set-destination`, `fund-reactive`, `fund-callback` objects; each contains decimal-string `gasLimit`, `maxFeePerGas`, `maxPriorityFeePerGas` |
| `funding` | Decimal-string `reactiveWei`, `callbackWei`, and `maxCostWei` object with the same three chain keys |

Use observed nonces and separately reviewed fee/reserve allowances. There are no
default operator budgets or implicit approvals. Duplicate JSON keys, JSON numbers,
unknown fields, oversized inputs, prototype keys and unsupported topology fail
closed. Use absolute paths, an existing operator-owned output directory mode700
and a new output filename:

```sh
python scripts/plan_reactive.py --library "$PINNED_OMNI_CHECKOUT" \
  --node "$ABSOLUTE_NODE22_EXECUTABLE" --input "$REVIEWED_PLAN_INPUT_JSON" \
  --output "$NEW_PRIVATE_UNSIGNED_PLAN_JSON"
```

The result contains actual compiled calldata, predicted constructor/runtime
bindings, explicit fee ceilings and a reproducible SHA-256. It is validated against
the Python wallet-journal schema before writing mode600. Existing files and
symlink paths are rejected. Inherited Node preloads and provider credentials are
excluded from the compiler child environment. Importing this plan into the
journal still leaves signing disabled. It is not current chain verification or
authorization to spend the indicated maxima. L2 data/operator fees, current gas
estimates, system/proxy configuration, prior receipts and explicit wallet
approvals remain separate gates; see the
[private operator guide](../../docs/hackathon-mania/REACTIVE_LOCAL_OPERATOR.md).

## Bounded read-only plan inspection

`scripts/inspect_reactive_plan.py` first reproduces the entire plan through the
pinned compiler, then uses fixed public testnet RPCs. It re-verifies an exact
ordered prior-receipt prefix and observes wallet balances/nonces/EOA code,
canonical headers, system/proxy code, plan-bound debt/reserves and the official
pricing getters documented in [Reactive's economy guide](https://dev.reactive.network/economy).
There are no pricing defaults. Only the next exact intent may use
`eth_estimateGas`; the observer does not simulate future undeployed dependencies.
All reads share a100-request/60-second budget with no automatic retries.

Outputs are private **BLOCKED** or **REVIEW_REQUIRED** observations, never wallet
approval or settlement evidence. They cannot enter the journal's approval API.
Current L2 data/operator fees, trusted service configuration and explicit spending
authorization remain review requirements. An observed runtime hash alone does
not authenticate an upgradeable service implementation. The
[operator guide](../../docs/hackathon-mania/REACTIVE_LOCAL_OPERATOR.md) supplies the
exact command, exit codes, funding/nonce sequencing and manual origin-event flow.
