# Telegraph execution and remaining gates — 29 November 2026

Target: **Apps & Agents / Consumer Automation**, final cutoff **1 December, 23:59 UTC**.
[Official rules](https://hackathon.telegraphprotocol.com/rules) require a genuine
intelligence purchase and useful reproducible result. This is not submission-ready.

## Implemented checkpoint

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

1. Resolve current read-only API-key rejection: payment-method endpoint 401;
   balance unavailable even after replacement. Recognized prefix, one local entry,
   no outer whitespace were checked without publishing the value. Check actual
   key status/account/expiry with the provider; no alternate auth scheme guessed.
2. Select one currently served intent with a useful buying result. Fresh preflight
   passed `SHIP_RATE_ETA_GENERAL` and `PRODUCT_AUTHENTICITY_GENERAL`. URL scan's
   first preflight timed out; a separate schema-only read succeeded. Preserve both
   observations. Shipping comparison is a candidate, not an implemented paid flow.
3. Extend the symbol-only experimental grant/payload workflow to the selected
   exact schema, immutable input and useful advisory output. Prices/stock remain
   merchant-controlled. Review consent, unknown outcomes and replay before wiring
   an actual HTTP transport. This remains engineering work, not just a credential.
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
| TG-06 | High release gate | useful selected-intent runtime | Existing workflow only crypto-price reference | Open; generic bounded workflow/output engineering required |
| TG-07 | Access | account key | Read-only401; no funds used | Blocked by provider/account access |

Independent reviewers inspected the credential/ledger and HTTP/schema changes;
the author did not count self-review as independent. No paid call, new account,
wallet operation, deployment, push, social post or submission was performed.
