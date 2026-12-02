# Decisions

## 2 December 2026 — interactive testing and source-code offering

Operator confirmed public wallet0x8C885F09623149d94771F79a9bc3E316a8b5889C and
selected an unpublished hosted merchant draft, rather than publishing sample
inventory. Reuse the existing verified account; create no temporary password or
email-based role link. Prepare the actual original source kit and inactive service
CSV; the operator completes secure merchant UI steps. No commercial price/SLA,
public publication, wallet spending or model charge is inferred. Reactive comes
first; Telegraph Season II is closed and any December event needs separate rules.

## 2026-11-29 — Reuse escrow policy with explicit PostgreSQL ownership

Reuse the existing bounded financial policy through a closed SQL adapter rather
than duplicate authorization logic. One canonical database/schema and fixed
advisory lock serialize all writes. Set READ COMMITTED before beginning and acquire
the lock separately before policy reads. No DDL at runtime and no automatic
fallback/retry/import. Preserve all legacy unknown holds through a separately
approved frozen-writer cutover; an empty replacement store is not a reset budget.

Keep the structural fingerprint's trusted migration-owner assumption explicit.
Require a direct restricted login each transaction; reject privileged session role
switching, owner/NOINHERIT escalation and excessive DML/DDL rights. Snapshot restore
retains known holds but does not prove absence of later accepted provider work.
No restore authorizes replay or release; reconcile post-snapshot activity before
resuming dispatch. [Implementation/cutover](TELEGRAPH_POSTGRES_STORE.md).

## 2026-11-29 — Shipping authority is separate from price authority

Explicitly scope new shipping approvals to SHIP_RATE_ETA_GENERAL. Existing grants
and authorization callers remain price-only by default. Both intent paths use the
same atomic actor/merchant/credential/expiry/cancellation/global-hold checks.
Persist canonical outgoing JSON and compare it and the digest before dispatch;
legacy NULL payload is supported only for old price attempts. Neither successful
discovery nor a restored account balance grants spending authority.

Use a fixed shipping message, typed params, restricted untrusted place labels and
positive six-decimal weight subset. Do not derive executable shipping prices from
chat narrative. Provider job/cost/source reports stay unverified accounting until
authoritative current receipt/proof/contract/payer binding can be checked. No paid
HTTP implementation is enabled by this local increment. Native skills are active
in this fresh session; hook trust is a separate unperformed action.

## 2026-11-29 — Compile artifacts separately from deployed evidence

Reactive RPC evidence rejects duplicate fields recursively and non-finite/overflow
numbers; Ethereum quantity/type validation remains independent. Keep fixed read
methods/endpoints and do not treat an HTTP reply as a trusted on-chain event alone.

Use a pinned clean Omni source and compiler to export deterministic ABI/creation
bytecode/runtime templates with source/import/settings hashes. Guard file imports
and new-only output, use trusted local parent directories and label constructor
immutable templates explicitly. Never copy a template hash into deployed runtime
policy. Future chain deployment/constructor/runtime-code checks require separate
review and authorization. Preserve the operator-confirmed submitted experiment.

## 2026-11-29 — Freeze confirmed submission; fail closed on escrow and provider input

Record Flagsmith SUBMITTED only as an operator statement until receipt/artifacts
are supplied. Preserve pre-submission manifests as historical evidence and never
rewrite experiment results. Publication/deployment/spending limits for other work
remain unchanged. A synthetic requested product belongs in isolated evaluation
input, never authentic merchant inventory or checkout.

Bind grants to the normalized actual credential using a domain-separated digest;
account aliases are not identities. Count all held funds globally within the
canonical ledger, including revoked/legacy attempts. Persist dispatch before HTTP;
no timeout automatically releases authority or authorizes a retry. Legacy unbound
grants remain readable/cancellable but cannot dispatch. Additive migrations retain
an explicit write lock and roll back on failure.

Use strict bounded exact JSON for provider/challenge data. Reject ambiguous keys,
non-finite/unsupported metadata rather than rounding. Intent/schema discovery is
unpaid and does not certify settlement. Document account API escrow separately
from wallet escrow; do not invent their network/account linkage or Merkle verifier.
Native ECC plugin installation does not retroactively inject skills into this
session or authorize hooks. [Evidence and plan](TELEGRAPH_EXECUTION_PLAN_2026-11-29.md).

## 2026-11-29 — Private eligibility is fixed to one quote and cannot spend

Use server-owned buyer-held quote commitments and bounded integer money in the
TEE; return only eligibility and commitment. No agent-selected threshold/subject,
no private budget response and no delegated policy writes. Pin agent/function and
host-supplied identity/time. Stable immutable quote creation time preserves
byte-idempotent preparation. [Contract and reuse](TERMINAL3_PROTECTED_PROCUREMENT.md).

Default discovery uses the official SDK's verified TLS-key transport and persisted
manifest floor, never plain fetch. Isolate the SDK's uncancellable manifest call
in a credential-free bounded worker; retain parent-process version high-water and
check concurrent completions. Worker fetch is fixed-origin GET/manual redirects/
64KiB/8s; parent terminates after10s. V8 old-generation limit is not a total memory
cap. EndpointHTTP400 remains a provider gate; no key is sent as a workaround.
No registration, delegation, funding, business invocation or adoption is inferred.

## 2026-11-28 — Provision actual identities once; preserve independent authority gates

Authenticated the operator-confirmed replacement developer credential using the
actual pinned Testnet SDK and verified encrypted admin session. The supplied DID
is the developer, not an org. Read memberships before creating one org; verify
admin/empty roster before one private agent. Retain private pending markers and
one-time credential without logging it; never retry ambiguous creation blindly.
No public directory card, automatic agent funding or delegation. Actual DIDs
and private card are setup evidence, not a protected commerce workflow, tenant
ownership mapping, accepted TLS binding, genuine adoption or submission approval.
Old exposed-key revocation remains unconfirmed. [Record](evidence/terminal3_provisioning_2026-11-28.json).

## 2026-11-28 — Access cleanup is bounded and separate from financial recovery

Replace blanket access deletion with a default-dry-run batch, max1000 rows/table,
at least1h expired grace, paired quota keys, skip-locked PostgreSQL and atomic
aggregate audit. Check managed schema after timeouts in the same transaction;
bound CLI connection establishment. No public endpoint, automatic schedule or
financial/guest/evidence deletion. Restricted hosted grants/retention/restore/
alerts require operating acceptance. [Maintenance guide](../pilot/ACCESS_RETENTION.md).

## 2026-11-28 — T3 setup separates identity, verified session and TLS attestation

Initial identity policy uses only actual agent/org DIDs and expiry. It cannot
inspect a contract. Do not invent subjects/scopes just to verify setup. The
official public Testnet's optional TLS-key quote currently fails behind its ALB;
SDK5.44.1 explicitly documents this rollout state. Standard admin sessions retain
signed-manifest and enclave-DKG encryption, independently reviewed and keylessly
tested; never use unsafe trust, OAuth-token bypass, custom anchor or production
for this setup correction. This does not certify opaque-key/protected-data
transport. Replace exposed credentials before establishing new ownership.

## 2026-11-28 — Terminal 3 SDK discovery is not protected execution

Use the officially documented standalone `@terminal3/t3n-client`0.8.0 for the
actual three stateless reads, keeping the Python commercial policy independent.
Accept org-owned opaque keys only; no tenant wallet key, invocation, grant writes,
account creation or funding. Pin testnet, exact identity/version/function/scope
and expiry. Positive discovery remains a point-in-time observation with explicit
unverified ownership/attestation and no execution/payment authority. Bound fetch
and body waits against SDK abort without awaiting hostile cancellation. Record
synthetic transport honestly and use an explicit private operator CLI, no public
route. [Setup and remaining protected-workflow gates](TERMINAL3_SDK_READS.md).

## 2026-11-28 — Reactive inference is a separate durable, explicitly governed workflow

Use the existing approved merchant catalog and grounded shopping service; keep
unverified event prices outside catalog/financial authority. Correlate all three
runtime-pinned receipt legs before dispatch. Persist a unique logical-origin
claim and shared organization/day attempt quota before any model call; keep
failed/crashed claims and never retry automatically. Reorganizations cannot
authorize another call for the same origin transaction/log. Freeze provider
settings with zero SDK retries. Preserve independent synthetic transport labels.

Use an optional additive PostgreSQL schema and an explicit operator command,
with no public unauthenticated trigger, startup DDL, automatic scheduling,
deployment or financial action. Coordinate manifests, grants and one retained
database across workers. This choice advances the running-model boundary while
actual deployment/transactions/catalog/model authorization are unavailable.
[Operator scope, limits and recovery](REACTIVE_WORKFLOW.md). Synthetic tests and
source packages do not satisfy the event's genuine execution gate.

## 2026-11-16 — Work on the writable hackathon-mania clone

`/mnt/hostshare/DealPilotAI` is owned by uid 1000 and is not writable by this user. The implementation continues in `/home/watcher/work/DealPilotAI` on `hackathon-mania` at `0f24820`. `main` is not checked out for edits.

Alternative considered: editing the host-share tree. Rejected because every write returned permission denied.

## 2026-11-16 — Telegraph is the only integration started

Official dev-node discovery and an unpaid ask both succeeded. The other competitions are either closed, missing a required credential, or a poor product fit. BCH is not started because registration cannot be confirmed after the published close date.

## 2026-11-16 — Telegraph stays out of PayPal

The new code lives in `integrations/telegraph/` and one commerce route. Checkout state, PayPal capture, and catalog prices are unchanged. An external USD reference is displayed as evidence and converted with `Decimal` only for a budget comparison.

## 2026-11-16 — Default networks are the dev-node testnets

The observed 402 accepts `eip155:11155111` (Sepolia), `eip155:84532` (Base Sepolia), a Solana devnet cluster, and an escrow personal-sign option. The client pays only an `exact` option on the configured allowlist, which defaults to the two EVM testnets. Escrow and Solana are not silently substituted.

## 2026-11-16 — x402 is an optional signer, not a core lockfile dependency

`x402==2.28.0` with the `evm` extra was installed in the local virtualenv and inspected. It is imported only when a private key is present. It was not added to `requirements.lock`, so the existing application install does not grow a Web3 stack until a purchase is authorized.

## 2026-11-16 — Gensyn is excluded

Agent Arena scores evidence submitted to Delphi prediction markets. DealPilotAI's catalog, quotes, and checkout do not perform that job. Building a forecasting product only to enter would be a different application.

## 2026-11-16 — Faucet checks are not bypassed

The throwaway signer is `0x8f262935A5Bc86e831Be3bf9055D8c99CC9b944D`. Its private key stays in gitignored `.env`. Sepolia ETH was not mined because the PoW faucet requires a Cloudflare human check, and Circle's Base Sepolia drip requires reCAPTCHA. The QDay faucet additionally requires a small existing Ethereum mainnet balance. No mainnet key was loaded and the on-chain faucet was not called to get around that rule.

## 2026-11-16 — OpenMinion echo is not a Cortensor submission

`openminion==0.1.20` runs through `integrations/cortensor/advisor.py`. The verified provider is `echo`. Echo repeats the prompt, so the advisor ignores it when choosing a product and always prices from the catalog. A tool-capable provider is required before `model_backed` can be true. The package stays out of `requirements.lock`, matching the earlier x402 decision.

## 2026-11-16 — A paid Aevum invoice cannot be replaced

Once an invoice stores a transaction hash, a different hash is rejected. A paid record stays paid. A missing receipt still leaves the invoice awaiting payment.

`integrations/aevum/` records an invoice and marks it paid only when the configured RPC reports chain id `0xabe5` and the receipt contains an exact tUSD8 `Transfer` to that invoice's merchant. Overpayment becomes `requires_review`. A missing receipt stays `awaiting_payment`. There is no checkout route, because no testnet payment has been observed. A bare Python request to the RPC returned HTTP 403; the same call with a user agent returned `0xabe5`.

## 2026-11-16 — November 2026 CoinMarketCap Round 2 is a reference client only

The Round 2 page at `https://coinmarketcap.com/api/resources/api-hackathon-2026-11/` opens submissions on 2026-11-18 00:00 UTC and closes them on 2026-12-09 23:59 UTC. It requires each participant's own campaign key. `CMC_API_KEY` is not set. `integrations/coinmarketcap/` calls `/v3/cryptocurrency/quotes/latest` with `X-CMC_PRO_API_KEY` and refuses a missing key, HTTP 429, error codes 1008–1011, a non-v3 body, and any price that is not one exact positive USD decimal from that body. The returned object sets `checkout_rate` false. No live call was made, including the keyless public path. Older round dates were not reused.

## 2026-11-16 — Terminal 3 is a local delegation boundary

The Build+Scale grant is open through 2026-12-24 15:59 UTC on DoraHacks. The member-delegation document requires an agent DID from an authenticated ADK session and separate member and org grants. `@terminal3/t3n-sdk` was not installed or called. `integrations/terminal3/` records allow and deny decisions for one function, denies payment-named functions, and stores no traction figure. `sdk_called` is false on every decision.

## 2026-11-16 — Reactive Omni has source and a simulated loop, not a transaction

The Omni docs describe `react()`, `requestCallbackV_1_0`, a zero-address placeholder, and destination checks for the proxy and the reactive sender. Those rules are encoded in `integrations/reactive/`. The in-memory test leaves `observed_testnet_hash` null. `https://lasna-rpc.rnk.dev/` returned `eth_chainId` `0x512577` (5318007). No contract was compiled or deployed, and no callback transaction was sent. The published `reactive-lib` main branch still shows the older callback-event interface, so these sources were not compiled against that package.

## 2026-11-16 — AlgoBharat stays unimplemented

Participation is confirmed. The exact open regional event was not found. DoraHacks `algobharat-regional-hack` is the host sponsorship program through 2026-12-31. The sponsorship page requires a working x402 endpoint on Algorand TestNet for that track. `algorand.co/hackathons` does not list a new named regional event open on this date. No header, endpoint, or payment module was added.

## 2026-11-16 — BCH BLAZE is an observer, not a completed payment

`bchblaze.cash` closes registration on 13 November 2026 and the build window on 22 November 2026 at 14:00 UTC. The operator confirmed participation during the build window. The DoraHacks resources page tells builders to use Chipnet for tests and, for the mainnet track, only minimal funds they can recover. It names CashScript, Mainnet.cash, Libauth, BCH Connect, and the XO stack. It does not name WizardConnect; CompeteHub and Hackathon Radar do. A PayPal merchant checkout does not send BCH, so it does not by itself qualify. `integrations/bch/` can match a chain document to a cashaddr and an amount. It stores no seed, accepts no user-supplied hash without outputs, and has no broadcast path. `checkout_complete` stays false. Blockchair reported height 977651. No payment transaction was requested.

## 2026-11-16 — Anna stops at the SDK requirement

The Founding Builder program needs an approved published app. The official CLI is `@anna-ai/cli` 0.1.64, and its npm `engines` field requires Node `>=22`. This machine reports Node v20.19.2. The shopping workflow was not run, and no landing page was added.

## 2026-11-16 — Signup and faucet attempts stopped at identity and balance checks

The browser opened the public forms and did not submit any of them. CoinMarketCap Basic signup asks for an email, a name, and a password. Terminal 3's claim dialog asks for Google sign-in or an email. Anna registration asks for an email verification code. No mailbox or Google session was available, and those checks were not bypassed. No account, API key, or DID was created. The Reactive docs fund lREACT by sending Sepolia or Base Sepolia ETH to a faucet contract. The test wallet's balance on both networks was `0x0`, so nothing was sent. The Chipnet faucet asks for a cashaddr. No BCH seed was generated or stored. `.env` was not given a new secret.

## 2026-11-16 — Offline checkout stays a rejection, and the shop must say so

`python scripts/run_web.py --offline` leaves PayPal credentials empty. The cart used to promise PayPal approval, and the community-deals lane described Amazon checkout, while both paths were off. The cart now says approval is unavailable. "Check checkout" calls the existing `/checkout/start` route and shows the 503. It does not create an attempt. The affiliate lane is shown only when external affiliate links are enabled. A missing order renders an HTML page for browsers and JSON for other clients. Checkout failures log the exception type and return a fixed message. Concurrent first requests no longer drop durable SQLite storage when `create_all` loses a race. None of this is a captured payment.

## 2026-11-16 — A 402 is not a completed purchase

Receipts are written only after a signed retry returns HTTP 200 and the body has one positive USD price plus a provenance identifier. Missing signer, timeout, invalid body, and a rejected signature leave no paid receipt.

## 2026-11-20: CMC exhausted-credit response

The official CMC guidance distinguishes minute and IP throttles from daily and monthly allowance exhaustion. The reference service holds 1009/1010 in memory until an operator verifies the account reset and restarts the instance, rather than probing repeatedly. A 1008 response waits at least one minute. Unknown 429s use bounded exponential backoff. This deliberately conservative single-process control does not coordinate workers or survive restarts; distributed quota policy is required before pilot. See [CMC's guide](https://coinmarketcap.com/api/resources/how-to-handle-coinmarketcap-api-errors-and-rate-limit--responses/).

## 2026-11-27 — Catalog provenance and staged account activation

Only explicit offline mode may load repository JSON fixtures or seed legacy
stock. Non-demo storefronts use approved tenant records; without that configured
source they expose an empty catalog and skip inference with clear guidance.
An empty catalog is preferable to presenting test products as merchant stock.
The rejected candidate and possible legacy writes remain recorded for audit.

The new account profile remains gated until real session exchange, guest
cutover, identity-bound write quotas and independent ingress/authorization review.
The backend Firebase IAM role grants only createSession and users.get, not
user create/update/delete or password-hash permissions. Sources:
https://firebase.google.com/docs/projects/iam/permissions/ and
https://firebase.google.com/docs/auth/admin/manage-cookies .

Original Flask discussion/support code was built instead of copying the ZIP's
unverified source. Its checksum and revision comment remain documented after
user-authorized removal. No duplicate Node/MongoDB service was introduced.

### One-time guest cutover and identity write budget

Platform writes count against the server-verified principal across sessions as
well as existing cookie quotas. Legacy signed-cookie conversion is opt-in,
GET-only, bounded by an explicit at-most-seven-day deadline and the original
signature lifetime. It preserves only guest actor ownership, not account state.
Migration 007 adds an atomic hashed-actor consumption journal retained beyond
logout/expiry. Order access still needs explicit account claim consent. Never
roll back authentication to signed cookies after consuming ownership proofs.

### Tenant inventory holds before financial integration

A physical product quote binds the merchant, verified shopper, SKU, quantity,
price, currency and product version. Quoting never holds stock. A separate
consented request can hold units until the original ten-minute quote deadline.
A separate durable ledger leaves physical on-hand stock unchanged; public and AI
availability subtract only active unexpired holds. Stock adjustment and hold
creation serialize on the product row (SQLite serializes writers). A partial
unique index prevents the same buyer stacking holds for a merchant SKU.

These holds are always UNPAID. They never authorize payment or fulfillment. Do
not attach a payment rail until merchant recipient/order binding and ambiguous
outcome reconciliation have been implemented and reviewed; an uncertain payment
must not release inventory using this unpaid-only expiry rule. Migration 008 is
additive. No prior migration is rewritten and no hosted schema changed here.

### Reviewed secret-scanner false positives

Only exact historical commit/file/rule/line fingerprints for reviewed non-secret
fixtures, empty-key commands, source hashes and detector definitions are excluded.
No broad path or rule allowlist is used. Preserve the initial 17-match count and
triage evidence; a clean reviewed scan does not prove old credentials were revoked.
CI fetches full history, and a new synthetic-token negative control must remain
detectable. Keep raw reports private even when redacted.

## 2026-11-27 — retain unknown payments; require positive SDK completion

Source `5347144`. Convert a buyer-approved unpaid hold to a separately retained
order atomically under the product lock. Unsent prepared orders share the original
quote deadline; dispatched/ambiguous outcomes never use unpaid expiry. The browser
cannot choose payee/amount or attest PAID. Authoritative bound provider GET plus
unique capture and one transactional stock event are required. Keep manual
fulfillment independent and sandbox activation explicitly gated. Do not implement
unknown-outcome release as an unconditional timeout.

Require SDK completed/final_answer metadata before model-backed acceptance; expose
only bounded status labels, never raw SDK reasoning/prompts. The changed real run
still failed strict recommendation parsing and remains failed evidence.

Apply baseline headers and no-store to API/private/error responses before public
activation, including disabled404s. Preserve stronger route CSP. Remove only known
obsolete task review/session tags after rollout; keep revisions for rollback.

## 2026-11-27 — account recovery and supported affiliate offers

User steering replaces fictional/guessed inventory with Amazon affiliate offers,
and prioritizes the reported account failure. Amazon data remains a separate
link-out feed; it never becomes merchant-owned stock, checkout authority or a
substitute for authentic merchant services/products. Keep unverified HTML
scraping disabled. Use current Creators API credentials and marketplace approval,
not the partner tag alone or the deprecated PA-API endpoint.

AI selects an operator-owned allowlisted search topic. Do not send Amazon product
content/customer data to the model or let it invent prices, expiry or products.
Refresh is DB-leased every five hours, with provider-end/freshness expiry and a
shared five-inference-call/24 hour bound. The new worker is not hosted or enabled;
API access is missing. No scheduler or automatic live publication is claimed.

A read-only verified-account lookup and actual SDK page load are diagnostic
facts, not real password login evidence. Retain opaque secure sessions, CSRF,
verification, revocation and same-origin controls. Distinguish unknown status
from signed out and verify a session read before reporting successful sign-in.

## QDay replay scope and retained history — 2026-11-27

Use one authoritative SQLite file for both invoice adapters. Normalize hashes
for uniqueness, reject cross-store claims atomically, and preserve retained terms
and evidence against UPDATE, DELETE and implicit REPLACE deletions from older
connections. Fail startup on conflicting history; do not delete claims to make
a migration pass. This is not multi-file coordination or invoice-specific payment
proof. Review observations remain requires_review, with no financial authority.


## 2026-11-27 — Separate account activation from purchase authority

The operator explicitly requested public accounts and supplied the intended
owner's public Firebase UID. Admin verification and internal bootstrap establish
that exact principal; no email comparison grants a role. Limited staging accounts
are enabled after scoped review, backup and managed migrations. New merchant and
tenant payments remain disabled. Readiness checks runtime dependencies, not the
existence of a usable catalog or qualification for a competition.

Keep browsing and CSRF registered even with all financial/referral switches off.
Non-demo legacy pages redirect to supported public workflows, while synthetic
fixtures and security test profiles remain available only for testing. Removing
public demo branding does not authorize removing sandbox/payment disclosures.

Record operator-led sign-in/owner/logout as genuine evidence on its actual source
75b1eb7; do not claim it was repeated on cb58080. The final redirect-only image
preserves the same account implementation/configuration and shared session store.
Rollback must use compatible 00024, preserving the guest-consumption journal.

The provider now enforces the same 12-character minimum required by the UI.
Existing passwords are not forcibly upgraded and no account/session is revoked by
that policy update. Keep improved email privacy enabled. Desired policy is an
operator-reviewed JSON record, not an automatically applied Hosting rule.


## 2026-11-27 — Invoice proof is separate from settlement authority

Preserve direct-transfer review states. An invoice-aware on-chain commitment is
required; a matching token transfer alone does not bind an invoice. The new
fixed-chain/fixed-asset router and read-only verifier return verified_observation
with settlement_journaled=false. No public payment flow until a single-workflow
dispatch lock, authoritative cross-store consumption, wallet ownership and restart
reconciliation exist. Never pin a token implementation merely because the same
RPC reports a runtime hash; review proxy/implementation trust separately.

Use generated local EDR accounts and synthetic token/system fixtures for contract
CI. Pin native test tooling, official Omni library and compiler versions. A fixed
simulated chain clock corrects test reproducibility without relaxing production
expiry guards. Replacing vulnerable optional tools is not on-chain evidence.

Keep merchant product/service entry distinct from Amazon referrals. No temporary
scraped listing becomes authoritative merchant stock. Preserve accurate sandbox,
inactive-wallet and unavailable-catalog language while improving public UI.
App bbc2d97 was safely promoted without financial activation. fe39fed changes only
test tools/CI/docs; record actual deployed source separately from Git head.


## 2026-11-27 — Retain ambiguous dispatch; do not infer payment from a reservation

A committed plan can already be signed or sent even if the client never receives
its response. Never release/replace its reservation automatically after timeout
or expiry. Store exact original terms/policy, reject incompatible schema/history,
and preserve old review claims. Inspection yields metadata only, not new calldata
or settlement. Actor identity and policy must come from trusted server authority;
the internal module is not authentication or consent.

Enforce the current store-instance confirmation minimum but document stale-process
configuration risk. Public activation needs a shared policy epoch/authoritative
configuration, business-order mapping, wallet ownership and durable settlement
journal. Local SQLite process-recovery is not hosted durability; never rely on a
Cloud Run instance filesystem for financial records. No module is activated by
merely deploying its source. Keep all public payment controls disabled.

## 2026-11-28 — PostgreSQL journal observations do not grant payment authority

Source 39cb235 adds an explicitly migrated, independent PostgreSQL journal,
version 1, outside hosted platform schema 9. A database head epoch/CAS and immutable
plan/policy snapshots fence stale workers; unique business references and
chain/transaction identities apply only inside this journal. Authenticated
platform order/quote/inventory and wallet ownership are not inferred from
caller-supplied strings. Legacy SQLite files remain separate until reviewed
single-authority cutover. No public route or hosted migration activates the code.

Inspection replays stored RPC evidence offline and returns fresh_chain_check:false;
it does not attest current chain finality. New observations still return
settlement_journaled:false. Neither successful mock verification nor checksum-only
history establishes paid status. Independent review repaired canonical-proof,
key/trigger/function and conditional/argument-bearing guard drift cases; 42 actual
isolated PostgreSQL cases pass independently. The app role must not own DDL or
search-path authority before a later rollout. A privileged malicious database
owner is outside these drift checks' protection.

Local postcommit worker-exit and PostgreSQL dump/restore evidence are separate
from hosted recovery and genuine sponsor payment. Preserve first observations
and reservations through failures, expiry, pause and rollback. Future settlement
must also journal durable review/reorganization decisions before fulfillment.

## 2026-11-28 — Wallet control does not authorize settlement

Use server-generated ERC-4361 messages, ERC-191 verification and a one-use
PostgreSQL challenge bound to the current authenticated actor/session and canonical
terms. Support EOAs only in this increment; contract/delegated wallets fail closed.
Derive quote scope from approved merchant catalog and buyer-owned held quotes.
Neither the proof nor its read-only EOA code observation authorizes a transfer or
converts a quote into an order. Atomic cross-rail stock/order authority, explicit
merchant token pricing/recipient and buyer consent are the next financial boundary.

The operator selected QDay TestNet, not live-money processing. Affiliate referrals
cannot substitute for authorized merchant offerings. Owner operational counts are
private read-only observations, never a release/payment approval or automated
reconciliation action. Keep current hosted financial switches off until reviewed
engineering and genuine evidence gates pass.
# 2026-11-28 — Optional QDay financial authority and historical evidence

Use the shared goods-order unique quote and inventory accounting for QDay/PayPal
rail exclusion. Keep explicit integer token prices separate from USD catalog
quotes and control proofs separate from buyer transfer consent. Persist pending
authority before calldata release. Reuse the existing PostgreSQL journal's policy
registry only; do not pretend its separately committed invoice methods are atomic
with financial orders. The new terms/receipt ledger commits with stock/order.

Revalidate retained receipt evidence offline for historical reads, and label it
`fresh_chain_check:false`. Persist a monotonic canonical-contradiction review
flag, deny fulfillment under shared stock locks, and leave already-consumed stock
consumed. No automatic resolution or fresh-canonicality monitoring is claimed.
Optional migration13 is independent v1, not auto platform schema13. Stop old
workers before cutover; an old PayPal-only binary is not a rollback once QDay rows
exist. Keep public activation off pending HTTP/UI/merchant approval, hosted
grants/recovery/legacy cutover and genuine reviewed network evidence.


## 2026-11-28 — Opt-in wallet transport and visible review state (384d688)

Use the existing verified Firebase principal and opaque PostgreSQL session for
all QDay routes. Derive the proof session hash server-side. Exact buyer consent
commits pending authority before unsigned calldata is returned; the browser
requests separate explicit wallet approvals. There is no server signing or
broadcast. First/same selected account permission events are compatible; real
account/network changes invalidate plans. A local in-flight mutex, attempt
guards, invoice/protocol/calldata comparison and final expiry rechecks prevent
observed duplicate/late browser requests. Released calldata remains irrevocable.

Check merchant SKU/version/token-total/recipient eligibility before displaying
checkout or requesting control signatures, then recheck transactionally at
conversion. Render the QDay link only for supported held quotes. Do not pretend
catalog USD is an executable test-token conversion. Trusted operator manifests
are bounded and strict; actual merchant approval is an independent prerequisite.

Keep testnet checkout default off, require the master merchant-checkout switch,
managed accounts/schema and HTTPS, verify shared policy at startup, and use only
the official RPC. Independent proof/reconciliation quotas and response/call/soft
time budgets limit availability exposure; socket timeouts are not hard wall-time
bounds. Optional image builds explicitly install the pinned verifier.

Expose minimal current-member/buyer fulfillment lists, deny review-flagged
fulfillment and separately count QDay flags in owner operations even when the
historical payment remains PAID. This is visibility, not a background monitor,
automatic shipment/refund or authorized reorg-resolution workflow. Keep hosted
activation and genuine settlement separate from deterministic browser tests.


## 2026-11-28 — Consistent order/receipt snapshot (efdc841)

Exact-source CI384d688 exposed a spurious verification failure when parallel
settlement committed between the separate order and receipt SELECTs under
PostgreSQL READ COMMITTED. Preserve atomic accounting and retained evidence
validation; do not loosen those checks or retry the same failed CI without a fix.
A deterministic read pause reproduced the failure. Read order and terms through
one parameterized JOIN snapshot, and project list state/version from that
validated row. Avoid historical-read locks across network activity. The repair
passed 66 affected tests, independent 7 race cases plus 1 listing probe, and the
exact-source optional CI job175/0. No double debit or funds loss was observed.


## 2026-11-29 — Track01 collection and interpretation

Use the official SDK and native keyed experiment; keep environment, experiment
and identity configuration frozen. Claims are persisted before dispatch and
uncertain attempts are not automatically replayed. Exposures follow rendering;
conversion follows persisted quote success. Neither controls financial authority.

Preserve interrupted diagnostics and show their events in the205/102 total.
Synthetic behavior validates instrumentation, not human preference. Retain the
actual dashboard's Control-winner label but do not infer business uplift or roll
out a variant. Keep loopback evaluation, publication and production readiness
separate. [Evidence and source](submissions/flagsmith/LIVE_EVIDENCE.md).


## 2026-11-29T10:58:30.937369+00:00 — publication deferred by operator

The operator answered “Keep everything local” to the reviewed source/video
publication request. Package checkpoint `d8d272c` remains local. No push, public
upload, deployment, production flag change or competition submission is authorized
by this response. Retain all implementation, tests, recordings and evidence;
resume external publication only on a later explicit instruction. Public-candidate
CI and actual submission remain open. No runtime or package artifact changed.

## 2026-11-29 — Limited staging publication and honest activation gates

Current operator instruction supersedes local-only publication for reviewed source
push and existing staging deployment. Deployed runtime is c9117cc, independently
reviewed at zero traffic before promotion. Preserve old00038 rollback, exact image
and source provenance, all credentials and frozen Flagsmith originals/results.

Readiness checks enabled account storage and each enabled payment rail without
constructing services or making provider calls. QDay-only does not depend on
PayPal; configured checkout with no working installed rail fails closed.

Reuse immutable verified runtime only after dependency lock equality and actual
image source hashes are verified; record the PyPI fresh-build failure rather than
claiming it passed. Source CI installs dependencies afresh. No financial schema,
role or flag is implicitly activated by copying source into the image.

Latest CMC reference200/cache check does not implement an agent or confirm campaign
eligibility; the present panel aligns more closely with Data/Visualisation.
Authentic merchant data, agreed token recipient/terms and actual wallet settlement
remain independent release gates even when public activation is requested.
