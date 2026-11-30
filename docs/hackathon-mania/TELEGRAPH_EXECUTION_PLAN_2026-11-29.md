# Telegraph execution and remaining gates — 29 November 2026

## 30 November targeted trust recheck

Official final cutoff remains1December23:59UTC. Independent primary-source
review found no new verifier package in the unchanged docs tree. MCP withdrawal
selector checking is not delivery verification; the example EpochSubmitted ABI
uses an older Base Sepolia deployment and must not be substituted for current
Ethereum Sepolia trust. Exact pins, limits and four required provider artifacts:
[recheck evidence](evidence/telegraph_trust_recheck_2026-11-30.json).

The next code task remains bounded narrative/provider-output capture and durable
correlation in `anjoman_transport.py`/`anjoman_jobs.py`, without interpreting
narrative shipping prices as executable charges or marking provider claims paid.
This engineering work and shared-store cutover remain incomplete independently
of the external receipt/payer proof dependency. No renewed key request or paid
execution was made.

## Read-only recovery increment — 30 November

[Bounded job recovery](TELEGRAPH_JOB_RECOVERY.md) now retains optional private
answers and opaque source JSON, using the owned persisted job and original key
fingerprint. Expired/revoked spending grants permit reads only.221 focused tests
pass (100% selected jobs lines+branches);46 actual isolated PostgreSQL tests pass.
No dispatch, financial state, schema or hosted activation changes. Full answer
persistence is still missing; provider content is not an independently verified
receipt or typed shipping price. Full candidate/regression acceptance is recorded
separately when complete, not inferred from these focused counts.

### Next executable increment: durable private result snapshots

Read-only recovery does not close the full-answer durability gate. Keep the paid
transport disabled while implementing/reviewing this separately:

1. Preserve published `015_telegraph_escrow.sql` and its existing checksum guard.
   Design an explicit additive migration and tested upgrade/version handshake;
   never silently alter an existing migration or migrate during runtime startup.
2. Add immutable private result snapshots linked to the exact owned attempt/job,
   original credential fingerprint and persisted request digest. Store bounded
   raw bytes, SHA256 and capture metadata; provider status/cost/answer remain
   assertions. Repeated identical reads deduplicate; differing later provider
   reads append evidence instead of overwriting history or claiming consistency.
3. In `postgres_escrow.py`, extend only reviewed closed SQL mappings and restricted
   role checks. Reads/capture require the canonical shared store; no file/SQLite
   fallback in hosted mode. Retain all unresolved legacy holds during cutover.
4. Test existing/fresh database migration, concurrent reads/captures, denied tenant/
   key access, unknown commit acknowledgement, restart, immutable data, restricted
   permissions and actual dump/restore. No capture operation may POST, cancel,
   release a hold, authorize a new request or mark a job settled.
5. Define private-data retention and an explicit sanitized evidence projection;
   raw provider JSON must not enter public logs, HTML, model tools or submission
   files. Independently review before enabling any hosted reader/dispatcher.

Independent receipt/payer proof, meaningful downstream task, concrete capped
spending approval and actual paid evidence remain additional gates, not substitutes
for implementing this shared-store work.

## New persistence increment —54e06f8

The request/grant source690d814 below remains unchanged. New PostgreSQL backend
reuses that policy with fixed-lock READ COMMITTED writes, schema guard, immutable
history and restricted direct-login acceptance. REDdbc6759→GREEN54e06f8;58 focused
passes,96.70% combined coverage, independent17 adapter/10 actual DB checks. It is
unwired and makes no provider call. [Exact design/recovery](TELEGRAPH_POSTGRES_STORE.md).

Next: canonical legacy-hold cutover/hosted role acceptance and actual supported
result/accounting capture. Official receipt/payer binding and scoped spending
approval are still required. No paid/settled transition is enabled by persistence.

Target: **Apps & Agents / Consumer Automation**, final cutoff **1 December, 23:59 UTC**.
[Official rules](https://hackathon.telegraphprotocol.com/rules) require a genuine
intelligence purchase and useful reproducible result. This is not submission-ready.

## Implemented checkpoint

Latest source `690d814`: explicitly scoped shipping grants, bounded public place
labels/weight, exact durable outgoing request and shipping dispatch wrappers.
Legacy price payloads/digests are unchanged; old grants retain price-only scope.
RED `73e9fbf` (49 failures), review regression `616fea1` (8 failures), GREEN
`690d814` (317 focused passes; 93% rounded scoped lines/branches).
Independent 161-test review passes after repairing URL/separator validation.
This implements request preparation/reservation/dispatch boundaries, not a paid
shipping result, carrier booking or authenticated receipt.

- `credentials.py`, `escrow_ledger.py`, `anjoman_transport.py`: grant binds the
  actual normalized authorization key; aliases/key rotation cannot evade the global
  50,000-unit hold ceiling within one ledger. Expired/revoked/unresolved/legacy
  holds stay counted. Atomic additive migrations and concurrent constructor tests.
- `client.py`: bounded decoded streaming bodies, strict duplicate/non-finite/depth
  JSON handling, exact decimal parsing, no redirects and closed responses. Elapsed
  budget checked between chunks; an active socket read can still last its timeout.
- `client.py:require_published_intent`: unpaid exact-name catalog/schema agreement,
  canonical served provider and active lifecycle checks. It does not authorize a
  payment and is not automatically called by the existing purchase path.
- `purchasing.py`: same strict challenge decoding; fractional expiry is persisted
  compatibly. Unknown fractional numeric requirement extensions fail before
  reservation/signing rather than being rounded. Real x402 SDK compatibility was
  not exercised in this environment; positive payment tests use doubles.
- Tests: credential suite 80 passes; combined focused 189 passes, 90.30% scoped
  line-and-branch coverage. Independent code review plus focused reruns passed.

## Documentation correction: two distinct escrow rails

[API-key chat](https://anjoman.ai/docs/using/api-keys) uses the account API at
`https://backend.telegraphprotocol.com`. Documented capped route is
`POST /agent/chat` with `maxSpendUsd`, job lookup and spend history. A job result
or a self-reported cost is not independent settlement evidence. The key's backing
network/token is not established merely by the displayed balance.

[Wallet escrow](https://anjoman.ai/docs/using/escrow-inference) uses the dev-node
Engine, `X-PAYMENT` and EIP-191 authorization. Current documented Sepolia Diamond
is `0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b`; token is
`0xcc194e1a843B658526D0D5C431f670028582Ae17`. Old Diamond balances do not carry
over. These public addresses do not independently bind the API-key account.
Do not equate the smart-wallet token balance with account escrow.

Wallet receipt uses epoch settlement, not an invented per-job transaction hash.
The documented delivery proof is node-root
`/v1/blocks/{epochId}/deliveries/{receiptHash}`. Verifying it independently still
requires authoritative leaf encoding, proof ordering/hash, accepted-root anchoring,
request/cost/payer/provider binding and finality. Do not invent those algorithms
or weaken the existing exact-rail verifier to accept a provider assertion.

## Shortest remaining qualifying path

1. Read-only access is **restored after the operator's latest replacement**:
   balance and payment methods return200; available/escrow1 USDC, debt0, email
   account with escrow default and Solana x402 capability. Historical401 evidence
   is preserved. [Restored account evidence](evidence/telegraph_account_restored_2026-11-29.json).
   Current official docs identify default escrow as Ethereum Sepolia; the runtime
   replies still do not establish token contract or account-to-ledger payer binding.
2. Select one currently served intent with a useful buying result. Fresh preflight
   passed `SHIP_RATE_ETA_GENERAL` and `PRODUCT_AUTHENTICITY_GENERAL`. URL scan's
   first preflight timed out; a separate schema-only read succeeded. Preserve both
   observations. Shipping comparison is a candidate, not an implemented paid flow.
3. Shipping request/grant/dispatch boundaries are implemented locally. Existing
   price grants cannot authorize shipping; mixed scopes share the same global
   ceiling. New attempts persist exact canonical request JSON. Old price attempts
   migrate without changing their digest; shipping requires persisted input.
   Before actual execution, bind current discovery, explicit buyer consent and
   server-owned product/version/terms, configure reviewed bounded HTTP and durable
   evidence capture. Typed shipping-output extraction is still missing: the chat
   API promises narrative answer/sources, not a guaranteed typed shipping envelope.
   Do not invent one or use narrative numbers as executable shipping charges.
4. Implement provider-supported evidence verification once authoritative trust
   format is available; otherwise keep payment disabled. Cost/account history may
   be useful corroboration but must not be relabeled cryptographic verification.
5. Present a concrete one-request capped Testnet execution plan for operator
   approval. No spending authorization exists for this checkpoint. Never call the
   uncapped/default0.26-USDC auto-route as a substitute for a0.05-USDC limit.
6. Execute once, retain job/receipt/cost/provenance and reconcile unknown results
   without resending. Produce useful output, restart/replay/failure demonstration,
   exact-source tests, video/tutorial and final submission form.

[EVALUATION_INPUT.json](submissions/telegraph/EVALUATION_INPUT.json) is a fictional
cable/shipping scenario requested by the operator. It is neither merchant inventory
nor payable/fulfillable, and no runtime catalog loader reads it. Authentic hosted
sales still require an authorized merchant offering. A sample scenario is not paid
provider evidence, adoption, stock or a completed mission.

## Remediation review matrix

| ID | Severity | Source/boundary | Evidence and regression | Status |
|---|---|---|---|---|
| TG-01 | High | grant vs configured credential | Wrong-key dispatch rejected before HTTP/state mutation | Fixed; synthetic tests and independent review |
| TG-02 | High | alias/key global ceiling | All held grants counted, including revoked/legacy | Fixed within one canonical SQLite file |
| TG-03 | Medium | additive ledger migration | Concurrent upgrades and rollback of failed DDL | Fixed; local DB tests |
| TG-04 | Medium | provider HTTP/JSON | Oversize/deep/duplicate/non-finite/stream failure tests | Fixed; exact SDK extension compatibility remains bounded |
| TG-05 | High release gate | paid receipt trust | No independently verified receipt | Open; authoritative format and implementation required |
| TG-06 | High release gate | useful selected-intent runtime | Shipping request/grant/dispatch boundaries pass; no supported useful paid output | Open; actual result/evidence workflow and durable hosted store still required |
| TG-07 | Access | account key | New key: balance/methods200,1USDC; historical401 retained | Read-only access restored; account/network trust and spending remain separate |
| TG-08 | High | grant intent and durable shipping request | Price approval cannot reserve shipping; route/weight/cap tampering, migration, replay and shared holds tested | Fixed locally in690d814; no actual payment |
| TG-09 | Medium | shipping input labels | Independent review reproduced URL/separator acceptance; eight new RED cases then restricted Unicode place characters | Fixed; labels remain untrusted input |

Independent reviewers inspected the credential/ledger and HTTP/schema changes;
the author did not count self-review as independent. No paid call, new account,
wallet operation, deployment, push, social post or submission was performed.

Native ECC fresh-session skill activation is now verified; only task-relevant
skills are applied. Hooks remain untrusted/unexecuted. [Activation evidence](evidence/ecc_native_activation_2026-11-29.json).
Independent [receipt-format research](evidence/telegraph_receipt_trust_2026-11-29.json)
records the exact missing proof fixture, encoding/order, root composition, deployed
read ABI/finality and account/payer binding. Provider accounting is corroboration,
not cryptographic proof. No imaginary per-request escrow transaction hash.
