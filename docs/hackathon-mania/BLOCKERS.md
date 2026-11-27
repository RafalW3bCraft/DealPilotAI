# Current blockers — 2026-11-27 UTC

## Engineering before public account activation

- Principal-bound write limits and a bounded one-time guest cutover are now
  implemented with 39 focused passing checks and 889 full-suite passes. They
  are deployed with public flags off; independent review remains before activation. Cutover stays disabled until
  migration 007, a coordinated deadline and guest ownership audit are verified.
  No roles or authentication are inherited from old signed cookies.
- Hosted ingress/authorization review remains independent work; local source
  review is not an independent security assessment.

## Operator/provider gates

- Real Firebase browser session exchange remains unverified. The existing account
  is enabled/email-verified by a fresh Admin SDK lookup. The staging backend's
  minimal session IAM role is configured. No password needs to be shared.
- Apply managed platform migrations, provision the owner through a verified UID,
  and enter authentic merchant goods/services. Public catalog remains empty.
- Exact-candidate CI, historical credential revocation confirmation, hosted
  backup/restore, cleanup scheduling, monitoring and privacy/support operations.

## Financial and submission work

- Audit legacy staging inventory after the rejected no-traffic candidate's
  potential JSON upsert. Its previous values were not captured; records were
  preserved. Corrected non-demo runtime neither reads fixtures nor seeds stock.
- Tenant-bound quotes and unpaid holds are now locally implemented with 29
  focused checks and 913 full-suite passes. Independent review remains; merchant
  recipient/payment/order binding, refunds and disputes remain engineering. Genuine PayPal capture, signed
  webhook and recovery evidence and live-payment authorization remain absent.
- Cortensor SDK/provider execution works but final strict model selection fails.
  Diagnose SDK finalization locally before another paid inference request.
- Sponsor protocol implementation/access, eligibility, genuine runtime/settlement
  evidence and videos/forms remain incomplete; see SUBMISSION_DASHBOARD.md.
  BCH's published build window ended; no late-entry acceptance is evidenced.

Original Flask community/support code is locally tested and copied no archive
source. The ZIP was removed after checksum verification; provenance is retained.
The corrected application is deployed as staging with account/platform and
payment gates retained. It is not merchant-pilot or submission ready.

## Historical blocker context — November 21

- **BCH:** Registration was user-reported, but project-specific participation and controlling track/bounty rules remain unverified. [Organizer schedule](https://bchblaze.com/) says hacking ends November 22 at 14:00 UTC. Confirm those gates before starting BCH work.
- **Telegraph:** The application deliberately supplies no production independent verification adapter, so signing remains disabled. Genuine signed purchase, authenticated provider-consumption evidence, funded permitted test assets, and restart-safe delivery recovery are missing. A chain receipt alone does not authenticate provider consumption.
- **QDay:** Invoice-specific binding and buyer-authorized testnet payment remain incomplete. The old claim that the faucet requires a mainnet balance is historical and superseded: [QDay's current challenge page](https://qday.io/builder-challenge) describes testnet faucet assets without that stated requirement; the faucet itself was inaccessible to the research tool on November 21. Do not infer that a claim succeeded.
- **CMC:** Live read-only API connectivity was observed, but the original client predates the round opening. Organizer confirmation of the new-integration requirement is needed; no social post, video or submission exists. Quota control is per-process and non-durable.
- **Cortensor:** No real model-backed OpenMinion run or trace is evidenced; echo is diagnostic only.
- **Reactive:** No correlated real event, reactive transaction and callback; no submission-ready demo.
- **Terminal 3 and AlgoBharat:** SDK/account and event-specific eligibility respectively remain unverified.
- **Merchant pilot / live money:** Non-demo checkout remains blocked pending tenant-scoped inventory and payment isolation. Real PayPal buyer-approved capture, signed webhook and recovery, historical credential rotation confirmation, production operations and exact-candidate CI are still unverified.
- **Review:** Independent agents reported no filesystem tools; their reports contain no source review. Review financial changes independently before calling them complete.

See [acceptance registry](ACCEPTANCE_MATRIX.json) for criterion-level status. The registry is deliberately incomplete and is not a denominator for an overall completion percentage.

Telegraph research on November 21 identified an official [signal-hash verification path](https://anjoman.ai/docs/using/x402-inference) and [epoch delivery proof description](https://anjoman.ai/docs/using/escrow-inference). Neither by itself establishes the full trusted-root, request binding and transfer-allocation policy required by the existing fail-closed verifier. One documented public example lookup returned HTTP error; no paid call was made.
- **PayPal event field length:** the webhook now rejects IDs over 128 characters and event types over 64 characters rather than truncating them. These are existing application/storage limits, not verified PayPal maximums: [PayPal's event schema](https://developer.paypal.com/api/webhooks/v1/definitions/event/) describes strings without specifying these limits. Validate against real provider events and expand storage safely if needed.

## User-provided updates — 2026-11-21

The user reports BCH BLAZE registration and Mainnet Track participation, and supplied the following requirements: useful BCH mainnet transaction capability, public demo, WizardConnect or XO template, a top-of-page presentation/repository/CashTokens donation banner, disclosure of pre-existing code and demo, and stream roll call plus Telegram check-in unless waived. These are user-supplied requirements; the DoraHacks details page remains inaccessible to our research tool and the attendance/check-in status is pending. Do not sign or broadcast mainnet transactions without explicit authorization. Official [BLAZE bounty guidance](https://bchblaze.com/bounties/) recommends testing on Chipnet and exercising care with minimal mainnet funds; it does not independently establish every Mainnet Track rule above.

The user reports a successful claim of Telegraph Sepolia test USDC. The funded public wallet address, on-chain asset/balance and association with the configured signer have not been verified. The independent settlement/consumption gate remains open; possession of test funds does not authorize signing or establish a paid call.

Correction: the user's $1 Sepolia balance is shown as Anjoman account escrow, not
an independently verified faucet transfer to the configured x402 wallet. A local
address comparison found that the configured signer differs from the supplied
smart wallet. Anjoman's [API key documentation](https://anjoman.ai/docs/using/api-keys)
describes a separate account-escrow route; it is not implemented here. The user
reports missing BCH roll call; the available waiver is discretionary and has not
been confirmed by the organizer.

A fixed-endpoint read-only Anjoman balance check is now implemented. Until the
user places a key in the ignored worktree `.env`, authentication remains
unverified. Per [Anjoman's API guide](https://anjoman.ai/docs/using/api-keys),
the key can spend account funds and cannot be given a per-key spending cap. The
documented auto-routed `/engine/ask` may reserve 0.26 USDC; it must not silently
replace this application's 0.05-USDC maximum. A payment adapter needs verified
bounded-spend semantics, durable idempotency/reconciliation, user authorization,
actual receipt verification, and independent review. This checkpoint enables no
paid call.

The Anjoman API key configured by the user was verified via a read-only balance
request on 2026-11-21; missing-key access is resolved for that local check. The
key is in the main checkout's ignored `.env`, not the recovered worktree. This
access check does not resolve the paid-adapter, spending-cap, receipt-verification,
independent-review or network-confirmation gates above.

On November 21, read-only RPC checks independently confirmed the documented
Sepolia chain, Diamond code and its test token (subject to trust in the selected
RPC). They did not establish which network or contract backs the Anjoman API
account. The dev-node ledger for the user-supplied smart wallet showed zero
available while the authenticated account API showed 1 USDC available. Do not
assume the API account is safe to spend against a testnet policy until the
provider explains and authoritative evidence binds the account to its network.
The documented November 17 Diamond replacement is a possible diagnostic lead,
not an established cause. No payment was attempted.

A capped Anjoman chat request builder exists, but it performs no HTTP or payment.
The official provider says `maxSpendUsd` caps a single chat request, while the
API key itself has no per-key cap. Verify that a concrete API account is bound to
the testnet environment and complete authorization, durable reservation,
ambiguous-result reconciliation and authenticated receipt verification before
wiring or enabling paid calls. The builder alone does not enforce these controls.

The user confirms the supplied address is the Anjoman smart wallet and reports
zero wallet balance separately from 1 USDC in account escrow. A read-only
`GET /agent/payment-methods` succeeded on November 21 and listed escrow, but did
not identify the chain, token contract, or relationship to the dev-node ledger.
The zero dev-node ledger versus account balance mismatch remains unresolved.

## Clarification: Anjoman API-key account and node ledger

The zero result for the supplied wallet on the node ledger is not proof that the authenticated API-key escrow balance is unavailable. The [API-key guide](https://anjoman.ai/docs/using/api-keys) describes payment from account escrow; the [wallet guide](https://anjoman.ai/docs/using/escrow-inference) describes the address-based node ledger for the wallet-signed rail. Their precise account-to-contract mapping remains unverified, but a support reply is not required to understand the documented account payment flow. An authenticated job lookup is a provider report, not independently verified settlement. Paid transport, consent, reconciliation, independent consumption evidence and review remain open.
