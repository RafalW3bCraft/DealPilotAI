> Historical snapshot before the 2026-11-27 QDay protocol rollout.
> Superseded by the current docs/hackathon-mania release and status files.

# Current blockers — 2026-11-27 UTC

## Hosted activation supersedes earlier disabled-route notes

Managed migrations, verified-UID owner bootstrap and limited public account/platform
activation are now complete. Anonymous HTTPS/cookie/CSRF/revocation and real SDK
loading pass. Operator-led hosted password sign-in, session restoration, logout
and owner access also passed on source 75b1eb7; finalcb58080 changes only legacy
public-entry redirects, with anonymous session continuity verified. Runtime readiness is 200 while the catalog remains empty.

Authentic merchant data, approved Creators API access, remaining financial and
sponsor code, genuine authorized transaction evidence, recovery/operations and
submission gates remain open. No fabricated stock, scraped substitute merchant
inventory, live payment or submission was introduced. See
[activation evidence](HOSTED_ACCOUNTS_2026-11-27.md) and [current status](STATUS.md).

## Previous diagnostic notes (superseded where stated)


## Latest operator update

User asks for Amazon affiliate offers instead of inventing merchant products,
and reports no verification email/auth:false. The previous Firebase account is
already verified/enabled by read-only lookup. Cached local template/script
mismatch was corrected; improved recovery/stage-specific feedback is tested.
Operator-led recovery subsequently succeeded: real local session POST/GET returned
200 at 15:07 UTC. Hosted account activation remains unverified.

The supported referral pipeline is locally tested and independently reviewed;
Creators API credential ID, secret, version and site/marketplace/use access are
missing. The partner tag and Featherless key are configured. A single bounded
actual topic-selection request succeeded. No actual Amazon data or scheduled
hosted refresh exists. Affiliate products cannot substitute for merchant stock.
See [affiliate setup](../AFFILIATE_OFFERS.md) and [account guide](../ACCOUNT_ACCESS.md).

## Operator and authentic-data dependencies

- Authentic merchant items, rights, prices, quantities and delivery/service terms
  have been requested. None have been invented or inserted. The live catalog is empty.
- Real local Firebase-to-server-session verification passed at 15:07 UTC; email
  delivery was operator-reported. Hosted cookie forwarding, authenticated cache
  behavior and real logout/revocation remain activation gates. Credentials stayed
  private. See evidence/account_local_session_2026-11-27.json.
- Managed hosted migrations 003–009, verified-UID owner provisioning and approved
  store publication remain gated. No hosted platform data was changed here.
- Merchant sandbox app/recipient binding and genuine buyer-approved PayPal
  capture, signed webhook and hosted restart evidence remain unverified.
- Historical database credential rotation/revocation still needs confirmation.

## Unfinished engineering and operations

- Tenant sandbox orders, ambiguous inventory retention, verified exactly-once stock
  consumption and manual fulfillment are now implemented and independently reviewed.
  Full source `85fa789` passes 1,019 local tests. These provider results use doubles.
- Refund/dispute workflows, shipping-address operations and safe authoritative
  post-dispatch negative-outcome release remain engineering. Do not release an
  unknown payment's inventory or call it failed to simplify a demonstration.
- OpenMinion sample workflow now passed twice with actualSDK/model on87dddde.
  Earlier failures remain recorded. Fresh optional install and a local video passed; operator publication approval and
  official submission destination/eligibility remain; no hosted merchant workflow
  or Portal/Gemma4 access is claimed.
- QDay same-file cross-store replay and retained-evidence replacement are repaired
  on00dd90d (115 focused checks). Separate-file history/cutover, invoice-specific
  on-chain binding, buyer-approved wallet flow and genuine payment remain open.
- Reactive deployed-loop, Terminal3 actual SDK/protected-data
  runtime and Algorand x402 remain incomplete engineering plus access/authorization.
- Hosted inventory audit/recovery remains necessary after the earlier rejected
  candidate may have upserted fixture records. No previous values were captured.
- Hosted restore drill, cleanup scheduling, monitoring/alerts, privacy/support/
  moderation operations and storefront CSP migration remain production work.
- Exact-source CI now passed (run 46000463857). It does not establish real
  authenticated use, provider settlement or production readiness.

## Completed review/rollout scope

The source and ingress independent reviews ran. Findings on unsent retention,
reconciliation, prepare UI, SDK completion, cached404s and baseline headers were
repaired/rechecked. Source `85fa789` is deployed at ifdeal.tech as revision `00021-lir`;
HTTPS/mobile/popup/header checks pass. Old public review/session URLs are removed;
previous revisions remain available for rollback. Accounts/platform/tenant-payment
flags stay off; legacy checkout's flag is true but effective checkout is blocked.

No sponsor has completed qualifying settlement/runtime plus submission evidence.
CMC still needs a campaign/originality ruling; event access/eligibility, genuine
transactions, videos and submission actions remain distinct gates. BCH's build
window ended, with no late-entry acceptance evidenced. No production, merchant-
pilot or submission readiness is claimed. See RELEASE_CANDIDATE.md and the
machine-readable tenant_orders_2026-11-27.json evidence.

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
