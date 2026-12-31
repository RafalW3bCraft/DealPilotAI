# Reactive PriceGuard local operator guide

This is the isolated **Reactive Meets AI** preparation workflow. It does not
activate `ifdeal.tech`, enable payments, publish an entry or establish a genuine
chain-to-model demonstration. The evaluation catalog is explicitly labelled and
not for sale. Keep production commerce configuration out of this profile.

## Main-platform integration, disabled by default

The normal Flask `create_app` now supports the existing read-only workspace after
the shared identity and merchant directory are initialized. This is separate from
the evaluation launcher below. The code is local; no hosted flag or secret has
been changed by implementing it.

Before activation, explicitly migrate and review platform plus014/016/017 schemas,
prepare a direct restricted LOGIN history role, and validate its permissions and
recovery against the target database. Set `ENABLE_REACTIVE_WORKSPACE=true` and
store `REACTIVE_HISTORY_DATABASE_URL` through the deployment's private secret
configuration. It must target the same explicit single host and actual
server/database/schema as `COMMERCE_DATABASE_URL`, but uses the separate role.
There is no fallback to the broader merchant-web credentials. Existing restricted
role checks apply; no superuser, owner-role membership, unsafe writes or SET ROLE
substitution is accepted. The required history SELECT/row-lock permissions must
be reviewed; startup does not grant them. Hosted rollout remains approval-gated.

Successful registration exposes `/workspace/reactive` and the existing protected
history API, plus links in the merchant menu and `/integrations`. Current verified
sessions and approved organization authority still control access. Failures are
closed before background startup; repeat registration cannot replace the retained
history connection. An installed history page does not establish live contract,
model or provider readiness. Core `/api/ready` is not a sponsor-loop attestation;
component monitoring and actual execution remain operational acceptance gates.

No inference worker, wallet journal, grants, payment controls, migrations or chain
operations are enabled by this flag. The isolated sample launcher overrides both
new environment settings so broader ambient credentials cannot leak into its
explicit local setup.

## Local profile and private dashboard

Install the canonical pinned `requirements.txt` in a separate Python environment.
Use a separately created UTF-8 PostgreSQL database named
`dealpilot_reactive_sample` on loopback. The profile rejects other database names
and remote database hosts. Its database administrator connection is permitted
only for this local isolated profile; it is not an approved hosted runtime role.

Prepare an owner-readable private environment file outside the repository,
with directory mode `700` and file mode `600`. Explicitly configure
`COMMERCE_DATABASE_URL`, a generated `FLASK_SECRET_KEY` of at least 32 characters,
`FIREBASE_PROJECT_ID` and the Firebase web configuration required by
`commerce/reactive_sample.py`. Never copy provider keys, wallet secrets or the
commerce `.env` into this file. The scripts do not discover or load `.env`.

The prior `~/.local/state/dealpilot-reactive/profile.env` and its historical
organization33a9c13d-104d-41c1-8950-3284b21ae667 are retained. Its old temporary
database/runtime is not available; do not treat a new profile as recovered history.

A new isolated source-kit generation was explicitly initialized on4December at
`~/.local/state/dealpilot-reactive/source-kit-20261204/profile.env`, organization
`2dc802e7-758c-4d07-ba32-f958521f0ba7`. The existing public Firebase UID was
independently verified enabled/email-verified; no account was created. The old
files remain untouched. This generation has its own local database and cookie
secret, and does not adopt old grants, receipts or uncertain outcomes. A private
pg_dump/restore check verified its catalog and marker in a separate disposable
database. The operator subsequently confirmed that the dashboard loads and the
session endpoint reports authenticated:true. This is a manual report; private
cookies were not independently inspected.

The default HTTP port is now **5080**. The old5061 instruction was unusable in
Chromium (`net::ERR_UNSAFE_PORT`); browser-restricted ports are rejected. No unsafe
browser flags are required. To restart this initialized profile after stopping
only its own foreground server, use:

```sh
source ~/.local/state/dealpilot-reactive/source-kit-20261204/profile.env
python scripts/run_reactive_profile.py serve --port 5080
```

For the already initialized task profile, run **only** the `serve` command.

For a **fresh, separately prepared** isolated database, the explicit alternative
catalog is available with `initialize --owner-uid "$OWNER_UID" --catalog source-kit`.
It exposes the original MIT-licensed website/brief-builder bundle as a disclosed
USD9 evaluation service (`DP-WEB-SOURCE-001`), with zero physical stock. Ordering,
payments and delivery remain disabled. This does not publish the hosted draft or
approve a commercial price. Existing cable profiles preserve their original
manifest; initialization refuses another catalog or owner, and `serve` derives
the store from the retained marker. Never clear an existing database to switch.
Visit `http://127.0.0.1:5080/shopper/account`, sign in yourself, then open
`http://127.0.0.1:5080/workspace/reactive`. Use the same hostname throughout.
Check `/api/shopper/session` for the resulting authenticated state; a successful
Firebase Admin identity lookup is not proof of this browser sign-in.

The dashboard shows retained discovery, correlation, inference and review states
for the current authorized owner/operator. Historical recommendations explicitly
have no fresh chain check. Invalidated results are withheld. No HTTP action can
issue an inference grant, approve a wallet preflight or mark a transaction paid.
The ordinary sample AI endpoint deliberately returns unavailable; genuine model
execution belongs to the separately authorized foreground worker below.

## Reviewed wallet intents

The read-only check of the previously supplied wallet found no native gas on
any selected network. Funding references checked on 30 November 2026:

| Network | Native test gas | Official funding instructions |
|---|---|---|
| Base Sepolia, 84532 | Test ETH | [Base testnet faucets](https://docs.base.org/get-started/get-funds) |
| Lasna, 5318007 | lREACT | [Reactive testnet faucet](https://dev.reactive.network/reactive-mainnet) |
| Unichain Sepolia, 1301 | Test ETH | [Unichain faucets](https://developers.uniswap.org/docs/unichain/tools/faucets) |

The Lasna faucet documented there uses a testnet transfer; review and approve
that action in your own wallet. No faucet claim, transfer or wallet signature is
performed by this setup. Token balances alone do not establish deployed execution.

Finish funding before approving a final deployment plan. In particular, sending
Base Sepolia test ETH to the official Lasna faucet consumes this deployer's Base
nonce. Rebuild every predicted address and constructor binding from fresh nonces
afterward. The private4December `unsigned-proposal/DRAFT_NOT_APPROVED-*` files are
diagnostic proposals only; no wallet journal imports or spending approval occurred.
Their legacy `approvedMaximumCostWei` field is a proposed ceiling, not permission.
Never replace or reset an attempted journal to fit a new nonce: reconcile any
retained unknown/submitted attempt first.

Reproduce compiler artifacts and the six-step unsigned plan using the pinned
Omni checkout and `integrations/reactive/deployment.cjs`; see the
[contract build instructions](../../integrations/reactive/README.md).
The explicit offline operator command is now:

```sh
python scripts/plan_reactive.py --library "$PINNED_OMNI_CHECKOUT" \
  --node "$ABSOLUTE_NODE22_EXECUTABLE" --input "$REVIEWED_PLAN_INPUT_JSON" \
  --output "$NEW_PRIVATE_UNSIGNED_PLAN_JSON"
```

All paths must be absolute without symlinks. The output directory must belong to
the operator with mode700; files are created mode600 and never overwritten. The
input has exactly `actor`, `nonces`, `gas` and `funding`; the exact schema and
remaining approval boundaries are described in the integration README. This
command recompiles/authenticates the pinned compiler artifact and checks the
result against the wallet journal schema. It reads no dotenv, wallet, account,
RPC or model. A successful plan is **not** a preflight, spending approval, journal
activation or deployment; it can be retained while signing stays disabled.
Review the actual wallet, nonces, constructors, source/artifact digest, predicted
addresses, execution gas, reserve deposits and each chain's aggregate allowance.
Predicted runtime hashes are not verified deployments.

`WalletJournal.prepare(actor_uid, plan, approved_plan_sha256=...)` imports only an
exact reviewed plan into a private absolute SQLite path. It reserves its nonces
and leaves signing disabled. The actor is the verified Firebase UID; the wallet
address is the separate `plan.actor` value. Restrict the journal directory to
`700` and file to `600`. Preserve its WAL and database together when backing up.

Before calling the internal `approve_preflight`, independently obtain and review
fresh chain IDs, EOA status, pending nonces, balances, gas estimates, system/proxy
configuration, prior canonical receipts/runtime code, and L2 data/operator fees.
This method validates a supplied report's scope and limits; it does **not** prove
that those assertions came from an authentic chain. There is deliberately no
HTTP approval route. Do not fill the report with unobserved `true` values.
The automated trusted aggregate preflight and its concrete operator approval
remain activation gates. Nonzero unsupported OP operator-fee configurations fail
closed. L2 fee estimates are not network-enforced maximum fees.

### Reproduced plan and public-chain observations

The new read-only inspector re-creates the retained plan using the pinned compiler
before contacting any public endpoint. It verifies an exact ordered prefix of
prior receipts through the existing canonical transaction/runtime/fee verifier,
then checks chain IDs, native balances, empty-code EOA status, latest/pending
nonces, observed service code and exact official `debt(address)` calls. It
rechecks block hashes/nonces and has a shared100-read/60-second bound, without
redirects or retries. Only the exact next transaction can use `eth_estimateGas`;
future calls are not simulated as if their contracts already existed.

```sh
python scripts/inspect_reactive_plan.py --plan "$RETAINED_UNSIGNED_PLAN_JSON" \
  --plan-sha256 "$REVIEWED_PLAN_SHA256" --library "$PINNED_OMNI_CHECKOUT" \
  --node "$ABSOLUTE_NODE22_EXECUTABLE" --output "$NEW_PRIVATE_OBSERVATIONS_JSON"
```

After confirmed steps exist, add `--prior-steps "$PRIVATE_PREFIX_JSON"`, an array
of exact `{"step":"deploy-origin","tx_hash":"0x…"}` references in plan order.
Hashes alone cannot assert success. Inputs/outputs follow the same private/new
file rules as planning. Exit0 means **REVIEW_REQUIRED**, exit2 means **BLOCKED
observations were saved**, and exit1 means inspection failed without a valid new
report. None authorizes signing or marks a payment settled. The report is
deliberately incompatible with `approve_preflight`.

Execution-budget checks exclude unobserved future L2 surcharges. Observed
system/proxy hashes do not authenticate implementations or configuration. Exact
live fees/allowances, trusted service configuration, explicit identity/authority
and wallet approval still require review; this inspector does not replace those
gates or pretend an L1 fee estimate is an enforceable transaction maximum.

After those gates pass, start the same profile with its explicit reviewed journal:

```sh
python scripts/run_reactive_profile.py serve --port 5080 \
  --wallet-journal "$PRIVATE_JOURNAL" --wallet-id "$REVIEWED_PLAN_ID"
```

Each browser step requires a checkbox and a separate wallet confirmation. The
journal records `UNKNOWN` before prompting and treats a returned hash as
`SUBMITTED_UNVERIFIED`. Rejection, account/network changes and ambiguity lock the
plan; no automatic resend, replacement or nonce release exists. Internal
`verify_receipt` checks the actual canonical transaction, receipt, runtime and
fees before `confirm_receipt` can advance it. A fresh reviewed preflight is
required after each confirmed step. Recovery accepts only a fresh verified
receipt, retains the original attempt and requires another explicit approval;
absence of a receipt never authorizes a resend.

## One authorized origin signal

Only after all deployment/funding receipts and current service balances are
verified, the destination is configured and exact gas/authority is reviewed,
publish one explicit signal from the approved publisher wallet. The private
journal covers the six deployment/funding intents; the origin call is a separate
manual wallet action requiring its own review and retained transaction hash.

The existing `integrations/reactive/contracts/PriceGuardOrigin.sol` has no imports.
Load that source in the official [Remix IDE](https://remix.ethereum.org), compile
with the pinned0.8.39 compiler, and use the wallet environment on **Base Sepolia
84532**. Attach to the already verified origin address using the deployed-contract
loading control (documented as [Add Contract](https://remix-ide.readthedocs.io/en/latest/udapp.html)).
Read `publisher()` and confirm it matches the approved public wallet before
preparing `trip(bytes32,uint256,uint256)`.

For the disclosed source-kit profile, derive the SKU identifier using the pinned
ethers installation:

```sh
"$ABSOLUTE_NODE22_EXECUTABLE" --input-type=commonjs -e \
  'const {id}=require("./integrations/reactive/node_modules/ethers");console.log(id("DP-WEB-SOURCE-001"));'
```

Use that identifier only if it matches the retained grant's exact SKU binding.
For a reviewed evaluation at USD9, `referenceCents=900` and `observedCents=1200`
demonstrate an operator-authored price discrepancy. These are test-signal inputs,
not a measured external market quote; catalog price remains9USD. The call value
is0ETH; gas still costs native test ETH. Review account, chain, recipient,
function, parameters, nonce and wallet fees, then approve exactly once.

Save the actual transaction hash and receipt log index from wallet/explorer
history. An uncertain response requires reconciliation before another send.
The per-SKU60-second timestamp cooldown is additional contract protection, not
permission to retry. The funded protocol performs the Lasna request and Unichain
callback; the separately approved foreground worker discovers/verifies them.
No origin transaction, callback or successful inference is claimed by these setup
instructions. Judge verification uses the actual final references and policy.

## Foreground inference

Migration `017_reactive_foreground.sql` is additive after 014 and 016. It retains
worker fence epochs and append-only search progress, and tightens the existing
revocation-pair constraint. A half-revoked existing grant blocks migration rather
than being silently repaired. No migration runs at normal application startup.
For this isolated profile, verify the owner and explicitly apply/check it:

```sh
python scripts/reactive_foreground.py migrate --actor "$OWNER_UID" \
  --organization "$SAMPLE_ORGANIZATION" --output "$NEW_PRIVATE_MIGRATION_JSON"
```

Only after actual deployments and review, retain a policy through
`ReactiveOperations.register_deployment`. Its exact fields are `loop` (the
origin/reactive/destination `LoopPolicy` deployments) and `sku_bindings`
(on-chain SKU hashes to exact sample SKUs). Then use `issue_grant` with the exact
`sku_versions`, `provider`, `model`, `expires_at` and `max_daily_calls` payload.
The grant expires within one hour, permits at most two attempts per organization
per UTC day and supersedes older epochs. These are trusted internal operator
methods, not public authentication or authorization endpoints.

Save reviewed deployment starting blocks in a private JSON file containing
exact integer `origin`, `reactive` and `destination` fields. Export only the
explicitly approved `AI_PROVIDER`, `AI_MODEL`, corresponding provider key and
optional `AI_RESPONSE_FORMAT` in the operator terminal. Never put keys into a
manifest, source, shell history or evidence. Commit/review the entire candidate
before an authorized model run:

```sh
python scripts/reactive_foreground.py run --actor "$OWNER_UID" \
  --organization "$SAMPLE_ORGANIZATION" --grant-id "$REVIEWED_GRANT_ID" \
  --start-blocks "$PRIVATE_START_BLOCKS_JSON" --authorize-inference \
  --output "$NEW_PRIVATE_RUN_JSON"
```

The foreground process polls every 10 seconds for at most 15 minutes and 500
total RPC reads, including verification and post-model checks. PostgreSQL fences
one worker per organization; lock loss or takeover blocks later publication.
Search progress survives restart, and only unbilled discovery leases can renew.
The worker reserves verification/time headroom before dispatch. It debits shared
attempt quota before invoking the model; failed, interrupted and ambiguous calls
consume allowance and are never retried automatically. The provider must have
its own approved spending limit: attempt limits are not a dollar guarantee.

Stop the foreground process to roll back operation. Preserve grants, fence epochs,
wallet attempts, claims, quota and observations. Never clear them to obtain a
retry. Hosted scheduling, restricted runtime credentials, monitored recovery and
actual hosted restore remain separate production gates.

## Evidence required before recording or submission

Retain actual origin, Reactive and destination transaction hashes, contract
addresses, runtime pins, canonical log indices, timestamps, configuration and
the useful nonfallback catalog-grounded model result. Repeat only within the
approved allowance. Record the private authenticated walkthrough in under three
minutes and disclose the sample catalog and prior code. Local EVM/RPC/model
doubles, funded balances, prepared manifests and UI screenshots cannot replace
the genuine event-to-callback-to-model evidence.
