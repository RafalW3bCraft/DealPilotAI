# Current blockers — 2026-11-28 UTC

## Engineering still required

- Internal access cleanup now has default dry run, bounded batches/grace, atomic
  audit and timed managed preflight;26 checks plus independent contention probes
  pass. [Operating prerequisites](../pilot/ACCESS_RETENTION.md) still require
  hosted restricted grants, backup/restore, approved schedule and alerts. No
  hosted cleanup was performed. Financial/guest history is never purged here.
- T3 operator received developer credits. Optional TLS-key attestation fails
  behind the public Testnet ALB; signed-manifest/keyless enclave session checks
  succeed. Standard admin session setup guidance is corrected and reviewed;
  no unsafe trust. Replace the exposed developer credential before authorized
  organization creation. Actual DIDs/grants, useful protected workflow and
  accepted attested transport/adoption remain separate gates.

- Terminal3 now uses the official pinned stateless SDK for identity, read-only
  descriptor and delegation inspection,31 synthetic-transport tests and
  independent review. [Setup](TERMINAL3_SDK_READS.md) explains org/agent access.
  No real account/grants, contract ownership/attestation or protected operation
  is verified. Merchant-principal binding, a useful TEE workflow, durable
  execution/recovery and genuine adoption remain engineering plus access gates.

- Reactive now has a locally tested three-leg runtime-pinned verifier and
  internal governed AI worker with explicit operator CLI, immutable PostgreSQL
  history, quotas and restore/replay checks. See [scope](REACTIVE_WORKFLOW.md).
  It is not deployed. Reviewed deployment artifacts, coordinated grant/policy
  rollout, authoritative DB cutover/grants/hosted restore, monitoring and operator
  resolution of uncertain claims remain engineering/operational gates. Actual
  on-chain execution and authorized model evidence are separately missing.

- The optional internal QDay goods order/consent/settlement/stock and manual
  fulfillment boundary is implemented and independently tested (47 focused
  cases +5 adversarial probes). See [exact scope](QDAY_GOODS_ORDERS.md).
  Protected wallet HTTP/UI, scoped manual fulfillment and separate owner review
  flag counts are now implemented in source `efdc841` and tested locally. Actual
  merchant token-term approval, legacy cutover, hosted migration/grants/restore,
  monitored reconciliation and broader reorg resolution remain. This is a new
  candidate, not a public payment activation.

- Historical foundation: QDay has internally tested EOA proofs and canonical held-quote scoping;
  these proof-only modules are not financial-order conversion or transfer consent. See
  [proof scope](QDAY_WALLET_PROOFS.md). The internal PostgreSQL journal has shared policy epochs,
  immutable reservations/observations, unique business-reference and transaction
  slots. 42 actual DB cases pass independently. The new goods adapter reuses
  only its policy registry, keeping financial terms/receipt/stock in one atomic
  authority. Legacy journal/SQLite consumption and hosted cutover/grants/recovery
  remain; buyer UI is locally implemented, with genuine wallet validation pending.
  Existing SQLite adapters retain their limits. Never promote an
  observation or legacy transfer to paid.
- Telegraph escrow mapping and independently trustworthy paid receipt; deployed
  Reactive origin/event/callback plus real AI; Terminal3 protected SDK workflow; event-specific
  Algorand x402 remain incomplete code plus external access/authorization.
- Owner-only aggregate operations views are implemented and locally reviewed;
  actual scheduling/alerts and operational acceptance remain.
- Core refunds/disputes/shipping, authoritative negative-outcome inventory release,
  hosted backup restore, cleanup scheduling and operational/privacy/abuse procedures.

## Operator / external dependencies

- Catalog is empty. Supply authentic authorized offerings through `/workspace`
  and owner approval; the three approved Creators API credentials remain absent
  for the separate referral lane. Scraped offers are not merchant inventory.
- QDay token implementation review and explicit testnet deployment/payment
  authorization; no payment contract address, wallet signature or genuine transfer.
- Dedicated buyer wallet funding is resolved: 1 tQDAY and 5 tUSD8 independently
  observed on chain 44005. Recipient and real merchant token terms are still
  required; do not use the buyer address as its own payee.
- Sponsor account/eligibility/originality and submission destinations, genuine
  transaction/runtime evidence, video approval/publication and submission actions.
  BCH deadline passed; no late acceptance. No entry is ready to submit.
- Historical database credential rotation/revocation confirmation.

## Resolved / limited staging only

Public accounts and platform routes are enabled. Real hosted sign-in/owner/logout
passed on 75b1eb7; current 00038 preserves that account implementation and configuration.
Current application 7878875 passes all five exact-source CI jobs and runs at ifdeal.tech; no new
password-login repetition is claimed. Runtime readiness 200 is not catalog,
settlement or business readiness. Reviewed QDay prototype and inactive PostgreSQL journal code are deployed, along
with internal EOA/quote proofs and protected read-only owner operations. The hosted journal schema is absent;
payment controls remain off. Old Reactive optional test-tool
vulnerabilities are repaired in fe39fed (included in the current source-only image). Both current local package audits report 0.

See [current status](STATUS.md), [protocol gates](QDAY_INVOICE_PROTOCOL.md),
[release](RELEASE_CANDIDATE.md) and [evidence](evidence/qday_dispatch_2026-11-27.json).
The following snapshots preserve historical diagnostics; statements about disabled
accounts, older deployments or unimplemented prototype files are superseded above.

Historical diagnostics are preserved in [the prior blocker snapshot](../archive/2026-11-27/BLOCKERS_BEFORE_QDAY_PROTOCOL.md).
