> Historical snapshot before the 2026-11-27 QDay protocol rollout.
> Superseded by the current docs/hackathon-mania release and status files.

# Hackathon Mania status

Updated 2026-11-27 UTC. Canonical checkout `/home/watcher/work/DealPilotAI`,
branch `hackathon-mania`. The operator's untracked task notes remain untouched.

## Active local candidate — QDay protocol and merchant publishing UI

New invoice-aware contract, exact-amount wallet planning and a read-only router
receipt verifier pass local EVM/Python checks. They do not sign, broadcast,
persist settlement or change existing invoice states. Merchant service forms,
onboarding, CSV wrapping and test-wallet setup guidance pass focused browser
checks. Public payment controls remain disabled. Source changes have passed
scoped independent review; the complete frozen-candidate verification and rollout
are pending. See [protocol and activation gates](QDAY_INVOICE_PROTOCOL.md).

## Current hosted checkpoint

https://ifdeal.tech runs application `cb58080`, revision
`dealpilotai-staging-00027-zuq`, with 100% traffic and one service/revision instance
maximum. Limited Firebase account, platform, community and merchant-application
routes are enabled. The operator-supplied exact public UID was Admin-verified and
bootstrapped as platform owner. Legacy merchant password login, new merchant
checkout, tenant sandbox payments and affiliate fetching remain off.

The operator completed real hosted sign-in, authenticated session read, owner and
moderation access, reload and logout on source 75b1eb7/revision 00024. Managed request
logs corroborate 200 sign-in/read/owner/logout followed by 401 session read. No
password, token or cookie was entered/read by the agent. Current 00027 changes only
public legacy-entry redirects; anonymous cookie continuity across that rollout
passed. Real user password login was not repeated on 00027.

HTTPS, health and runtime readiness return 200. Real Firebase SDK loading, secure
opaque-cookie forwarding, CSRF enforcement, invalid-token denial and anonymous
revocation pass. Registration is available, with Firebase-enforced 12-character
minimum and email enumeration protection; no forced upgrade of existing passwords.
The catalog is empty. No unverified HTML scraper ran or fake merchant stock was
published. Runtime readiness does not establish business/submission readiness.

## Latest implementation and verification

Payment-disabled storefront/CSRF browsing, shared navigation and account/offer
layouts, keyboard navigation, setup/privacy guidance and safe legacy
redirects are implemented. Old `/deals` now redirects to `/offers` outside test
mode. The unconfigured non-demo root redirects to setup guidance.

Final local source cb58080: **1,075 passed, 5 skipped, 38 warnings, 294.34 seconds**, Python 3.13.5,
**86.81% line coverage**, actual disposable PostgreSQL and Chromium. Exact-source
[CI 46042987218](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46042987218)
passed: Python 3.14 core 1,071 passed/9 skipped; pinned SDK 94 passed. Compile, Ruff,
pipcheck, dependency audits and secret scans pass. ResourceWarnings remain;
branch coverage and project-wide types are not claimed. Initial four UI-contract
failures were repaired and affected plus full checks rerun.

Independent review validated 20 distinct account/route/browser cases, 12 page and
three keyboard-menu checks, then six final redirect cases; no remaining material
scoped finding. Cloud SQL backup 1795799821307, migration 003–009 execution
`dealpilot-platform-migrate-7wb4r` and owner execution
`dealpilot-owner-bootstrap-qmffk` succeeded. No catalog seeding or destructive
hosted fixtures ran. See [activation record](HOSTED_ACCOUNTS_2026-11-27.md) and
[sanitized evidence](evidence/hosted_accounts_2026-11-27.json).

## Remaining gates and executable queue

1. Supply authentic merchant offerings through `/workspace`; owner reviews at
   `/owner`, and approved stores appear under `/stores`. Select the intended
   PRIMARY_STORE_SLUG for `/shop` after real data exists. Alternatively obtain
   approved Creators API access for the separate referral feed; all three required
   Creators variables remain absent. Do not invent inventory.
2. Continue QDay invoice-specific on-chain payment binding and buyer wallet flow;
   the shared replay journal alone does not prove invoice payment. Remaining
   sponsor protocols/runtime evidence and core refund/dispute/shipping operations
   still require engineering, not merely credentials.
3. Obtain authorized provider/network evidence and external event/access/originality
   decisions; finish track-specific demos/publication/submissions. Cortensor's
   genuine sample-model runs and local unpublished video remain separate evidence.
4. Finish monitoring/cleanup scheduling, hosted restore, privacy/abuse operations
   and historical credential-revocation confirmation before a merchant pilot.

No production release or hackathon entry is ready. No wallet funds, live payment,
public post or submission was executed. Rollback now targets account-compatible
revision 00024; never return to signed-cookie authority or drop the guest journal.

## Historical checkpoints below (superseded where stated)


## Local account and market checkpoint

The recovered worktree's local account profile now has an individual merchant
sign-in and a CoinMarketCap reference panel. See
[local setup](LOCAL_ACCOUNT_MARKET_2026-11-20.md). A live read-only BTC API
reference was observed on 2026-11-20; this does not verify campaign eligibility
or any payment. Owner provisioning is still a local operator action. The key
shared in chat should be rotated. Checkout remains disabled outside the offline
demo pending authoritative tenant inventory and payment isolation.

The host-share checkout has tracked deletions and cannot be written by the
current account. The working implementation lives in the recovered worktree;
its lost previous Git objects and old evidence ledger have not been restored.

## 2026-11-20 delivery checkpoint

See [delivery audit](DELIVERY_AUDIT_2026-11-20.md) and [baseline](BASELINE.md). The recovered branch was 16 commits ahead of its fetched remote and required no merge. A bounded read-only BTC reference succeeded against CMC; it does not verify competition eligibility. CMC quota handling now distinguishes minute limits and exhausted daily/monthly plans; the protection is per process and resets at restart. Focused tests passed; the complete candidate run and independent review are tracked in test evidence. Pilot, production and all submission gates remain open. Next: verify BCH participation and rules, then pursue the highest-value eligible workstream without enabling unsafe checkout.

Candidate validation: 603 passed, 10 skipped, 84% overall coverage; an additional isolated PostgreSQL run passed 29 tests including the five PostgreSQL cases skipped in the main run. Checkout service coverage remains about 72%. The candidate is still uncommitted and remote CI has not run it. A requested independent reviewer lacked tool access and did not review the code. The original CMC client predates the round opening; organizer confirmation is required on eligibility.

## 2026-11-21 checkpoint

Fetched remote unchanged at `5038843`; local `76c0b1d` remains 16 commits ahead. Previous working-tree changes were preserved. Added `ACCEPTANCE_MATRIX.json` and `BLOCKERS.md` as an initial non-exhaustive registry; they do not claim overall completion. BCH registration is reported, but participation and qualifying rules remain unverified; build ends November 22 at 14:00 UTC. Telegraph's production builder still fails closed before signing without independent verification. QDay's current organizer page no longer states the historic mainnet-balance prerequisite.

Fixed PayPal webhook validation so non-object JSON, non-string/blank/oversized event identifiers and types are rejected before signature verification, without truncating IDs. The prior implementation produced 500s and coerced/truncated values. `pytest tests/security/test_web_security.py tests/commerce/test_checkout_service.py tests/commerce/test_market_references.py tests/commerce/test_cmc_transport_security.py -q`: 93 passed, one warning; Ruff and `git diff --check` passed. This is mock/local evidence; a genuine signed webhook remains unverified. Independent reviewer could not access source. Next: investigate real Telegraph consumption verification and preserve the no-signing gate until trustworthy evidence can be checked.

The November 21 full working-tree suite passed 611 tests, with 10 skipped, 16 warnings and 85% rounded total coverage. Checkout-service coverage remains 72%. The test run does not establish external provider settlement or merchant-pilot readiness. Telegraph documentation research identified a signal-hash check and an epoch delivery proof, but neither has been implemented as a trusted complete verifier; see `TELEGRAPH_INTEGRATION.md`. Exact candidate CI and independent review are still outstanding.

## Telegraph work, 2026-11-21

User confirms registration for BCH BLAZE and intends the mainnet track; specific
organizer track rules and bounty remain to be verified, and mainnet actions are
not authorized without a separate explicit instruction. A fresh Telegraph unpaid
live probe passed on the dev node: discovery and an unsigned HTTP 402 only, with
no payment. The obsolete probe was updated to work with current authorization
boundaries. The paid-response parser now retains the actual routed provider ID,
requires the matching intent and symbol, rejects an invalid price-field status,
and accepts only a syntactically valid signal hash. These checks do not verify
signal authenticity or receipt settlement. The payment signer remains blocked
without an independent verifier. 89 focused mocked tests passed; full candidate
verification and independent source review remain open.

User reports a successful Sepolia test-USDC faucet claim and supplies BCH Mainnet
Track rules; the funded public address/signer relationship and BCH attendance and
check-in are not yet verified. No live signing or mainnet operation has occurred.

Full working-tree regression after the Telegraph changes: 620 passed, 10 skipped,
16 warnings, 85% rounded total coverage. Five PostgreSQL and five opt-in live
sponsor cases skipped; the unsigned Telegraph dev-node probe passed separately.
No paid transaction or independently authenticated provider receipt was observed.

## Telegraph funding clarification

The user clarified that the reported claim appears as a $1.00 Sepolia **escrow
balance** in their Anjoman account, associated with a smart-wallet public address.
This is not proof of a liquid USDC balance controlled by the locally configured
x402 signer. A local comparison found that signer does not match the supplied
smart-wallet address; the private key was not displayed. Anjoman documents a
separate API-key account escrow route, which the application does not yet support.
No account credentials or signed payments were used. BCH roll-call attendance was
not completed; a waiver or alternative eligibility path remains unconfirmed.

## Anjoman escrow readiness, 2026-11-21

A read-only balance client and local command now use Anjoman's documented fixed
`GET /engine/escrow/balance` endpoint. They do not submit a paid request. The
client rejects redirects, bounds responses, avoids logging the key, and validates
balance fields. The initial run returned a missing-key error; no authenticated
Anjoman balance has been independently verified. A user action was requested to
place a short-lived `TELEGRAPH_API_KEY` in the recovered worktree's ignored `.env`.
The Anjoman key itself can spend the account balance; no paid method is implemented
or enabled here. The current x402 path remains separately fail-closed. Independent
review was requested but unavailable because the reviewer could not access files.

The user configured an Anjoman API key in the separate main checkout's ignored
`.env`. A single authenticated read-only balance request using the client at
`09e5bce` succeeded: effective and escrow balance 1 USDC, debt 0, on 2026-11-21
at approximately 03:22 UTC. No payment was made. The account API response did not
independently identify network or token; the user's dashboard reports Sepolia.
The paid adapter, spending controls, independent review and receipt verification
remain incomplete. The key stays in the user-configured file and is not copied.

## Sepolia diagnostic, 2026-11-21

The official documented Sepolia Diamond and its test-USDC token were checked
read-only against an official-listed public RPC: chain ID 11155111, nonempty
Diamond code, and expected token address were observed. This is not verification
that the authenticated Anjoman account uses that network or contract. The dev-node
ledger for the public address supplied by the user reports zero available while
the authenticated Anjoman API reports 1 USDC available; the discrepancy is not
explained. No signing or spending was performed. `scripts/check_telegraph_testnet.py`
reproduces the contract check. Paid account activation remains blocked pending
provider clarification, explicit bounded authorization, a safe adapter and
independent review. Focused tests: 113 passed.

A no-network Anjoman chat request builder now validates supported symbols and
amounts up to 0.05 USDC and prepares the documented `maxSpendUsd` request. It
is not wired into a route, does not submit requests and does not grant spending
authority. The account-to-network mismatch, durable accounting, provider receipt
verification and independent review remain open. 133 focused tests passed.

The user confirms the previously supplied public address is the Anjoman smart
wallet, with zero wallet balance and 1 USDC shown separately as account escrow.
On 2026-11-21 an authenticated read-only `GET /agent/payment-methods` returned
HTTP 200 and listed `escrow` as a payment method. Its returned fields did not
include chain, token contract or account-to-dev-node ledger linkage. This does
not explain the previously observed zero dev-node ledger balance; no payment
was made. Continue to require a verified account/network binding and independent
receipt evidence before enabling the paid adapter.

## Anjoman escrow reservation checkpoint, 2026-11-21

Based on `5e0234e`, a separate SQLite escrow ledger now binds grants to an
actor, merchant, workflow and opaque account reference, limits each grant and
request to 0.05 USDC, and atomically reserves the maximum before dispatch.
A dispatch boundary cannot be retried after restart; uncertain amounts remain
held for review. This is a local building block, not a user authentication
system, provider adapter, settlement verifier or enabled paid workflow. No
network request or spending is performed by this component. Account references
must not contain credentials. The network/account mapping and independently
verifiable consumption receipt remain unresolved, as does independent review.
Next: obtain provider documentation or confirmation for account-to-network
binding and authenticated receipt verification; implement and review a guarded
transport and reconciliation without releasing held funds on ambiguous outcomes.

Full working-tree verification with project virtual environment: 675 passed, 10 skipped, 6 warnings, including configured browser tests; full Ruff passed. Local tests do not establish live payment or receipt verification.

## Anjoman API-key and wallet escrow distinction, 2026-11-21

The [official API-key guide](https://anjoman.ai/docs/using/api-keys) states
that API-key calls are paid from the account balance and require no client
wallet signature. Its `GET /agent/jobs/{id}` returns job state and reported
cost; `GET /agent/spend` reports account-wide costs. The separate
[wallet escrow guide](https://anjoman.ai/docs/using/escrow-inference) describes
`/v1/ledger/account/{wallet}` for a wallet-signed node payment. Therefore the
previous zero wallet-ledger response does not prove the API-key account is
unfunded; the assumption that the two readings must match was unjustified.
The exact account-to-contract mapping is still not independently established.

A read-only `AnjomanJobClient` can retrieve a known UUID job's status and cost
from the fixed account endpoint. It does not issue paid requests, verify a
transaction, authenticate a delivery independently, or automatically settle a
reservation. No actual job was available to test this endpoint live. The docs
also describe a direct `/engine/ask` with a 0.26 USDC budget, exceeding our
0.05 USDC ceiling; it must not be substituted for capped chat. Paid execution
remains disabled pending the transport, authorized consent, recovery, receipt
verification and independent review. No support inquiry is a prerequisite merely
to establish that the API key uses account escrow.

## BCH observer address validation, 2026-11-21

Based on `393a119`, the BCH observer now validates the CashAddr network-bound
checksum, canonical case, padding and supported version/length before accepting
a merchant destination. It accepts conventional P2PKH, P2SH20 and P2SH32;
token-aware address types are not supported. The former Chipnet test reused a
mainnet checksum and was replaced with a published testnet vector. The observer
still trusts caller-supplied chain documents and cannot verify settlement, sign,
broadcast, fulfill orders or establish BCH BLAZE submission readiness.

The targeted BCH, QDay and Telegraph tests passed 50 tests; whole-repository
Ruff and compilation passed. Independent review remains outstanding. Next:
a trusted BCH chain data source and wallet integration require a separately
reviewed design and eligibility confirmation; paid Telegraph transport still
requires consent, recovery, verified receipt binding and independent review.

## QDay invoice recheck, 2026-11-21

Based on `70ba161`, `BoundInvoiceStore.recheck` performs an explicit fresh
RPC verification against the original transaction block and amount, with actor
authorization and current confirmation policy. A changed block, insufficient
confirmations, or unavailable/malformed evidence fails closed. The historical
invoice status and immutable evidence remain unchanged: callers must treat a
failed recheck as requiring review and must not infer that payment did not
occur. This method is not wired to a dashboard, automated fulfillment or an
alerting worker; it trusts the configured RPC and is not finality proof.
QDay genuine invoice payment, invoice-specific on-chain binding, operational
reconciliation, independent review and submission requirements remain open.

Focused QDay tests: 80 passed. Full repository Ruff and compilation passed.
No live RPC or payment was used by these tests.

## Telegraph reserved-payload dispatch boundary, 2026-11-21

Based on `44d30da`, the Anjoman escrow ledger rebuilds the canonical capped
request when dispatch begins and checks its digest and amount against the
durable reservation before moving the attempt to dispatching. It returns the
checked payload to a future transport. Mismatched symbols or spending caps fail
without changing state. This component is not itself a transport and no caller
is currently enabled to spend. Trusted identity/consent, account network and
token binding, recovery, independent consumption verification, and independent
security review remain outstanding.

Focused Telegraph/QDay regression: 133 passed; whole-repository Ruff passed.
No external payment was attempted.

## Experimental Anjoman transport, 2026-11-21

Based on `d935b77`, the experimental `AnjomanTransport` submits the exact
ledger-bound capped request to the documented `/agent/chat` endpoint only
when a caller injects a POST transport. There is no default network transport
and it is not wired to an application route. Before I/O the ledger persists
the dispatch boundary. A 200/202 with a valid job UUID is retained against the
attempt for read-only reconciliation; an error, timeout, malformed response or
persistence failure leaves funds held and prevents replay. The response is not
classified as paid or as verified consumption. A database migration adds a
unique job ID reference. Tests use mocks, not a provider.

This is not safe to activate yet: actor/merchant identity and buyer consent are
not connected to trusted authentication; the account reference is not bound to
the API key or a confirmed testnet asset; the injected transport must have no
hidden retries; there is no independently verified delivery/settlement receipt
or durable recovery for an HTTP response lost before its job ID is recorded.
Independent financial review is outstanding. No API key was used or funds spent.
Focused Telegraph, QDay and BCH regression: 214 passed; Ruff and compilation
passed. Next: resolve the listed activation gates and review before a real test.

## Reactive callback evidence checkpoint, 2026-11-24

Based on `1966ba5`, `integrations/reactive/callback_evidence.py` checks a
caller-specified destination callback receipt, ABI event, sender, canonical
block and confirmation count against an injected RPC. It re-reads the block
after the head to detect a reorganization during observation. The configured
contract and sender are not independently attested; an operator must verify
deployment identity and RPC trust. L2 confirmations do not establish L1 finality.
It does not establish origin-event correlation, actual Reactive execution, an
AI result, settlement or submission readiness. No chain was contacted.

Independent source review identified unpinned deployment identity and a
reorganization race; the block re-read was added and tests cover that race.
The reviewer could not independently compute the topic; the coordinator later
cross-checked the event signature with local ethers and eth_utils; both yielded
`0xbf700e8aecbb18ffe62b520c3fb5a3f03e0b2e55131f8b0606c93974a0d957e7`. Telegraph review separately identified missing
trusted consent/account-to-key binding, grant-level rather than account-level
spend caps, possible hidden transport retries and missing independent receipt
verification. Paid execution remains disabled. Next: pin independently verified
deployments, verify the origin-to-callback chain, and implement an actual
catalog-grounded model workflow; do not claim live execution without evidence.

## Reactive catalog-grounded advice checkpoint, 2026-11-24

Based on `5f54de5`, `integrations/reactive/advisor.py` connects a supplied
callback observation and trusted SKU mapping to the existing AIShoppingService.
It reads product prices from the same merchant catalog, labels origin price
signals unverified, and excludes cart proposals from the advice. It does not
perform a purchase, execute automatically, authenticate a caller or prove chain
provenance. A real model and on-chain loop have not been run.

Independent review identified untrusted product-title instructions and a case
where the event product may be missing from model context. The user prompt now
uses one bounded search term, and a preflight refuses to call the model if the
SKU is missing from the first eight candidates. The shopping service also checks the required SKU in the exact rows used to
build the model prompt, and falls back without a provider call when it is
missing. A race regression covers a changing catalog. Complete versioned
catalog snapshots remain needed for stronger consistency across the whole flow. Other open gates: verified deployment and
origin, trusted actor/tenant, model cost authorization and durable deduplication.
Focused cross-integration tests: 162 passed. Full Ruff and targeted compilation
passed. No genuine provider model or blockchain request was made.

## Telegraph shared identifier cap, 2026-11-24

Based on `bb00fbd`, escrow reservations now apply a conservative 0.05 USDC
maximum to all held amounts sharing the exact `account_ref` in the same SQLite
ledger, across grants. Reservation and the aggregate check use one immediate
transaction; dispatch also refuses pre-existing over-cap holds. Revoked and
expired reservations remain held, because reconciliation is not implemented.
This is a cumulative lifetime hold, not a renewable budget or a verified
provider-account limit. Caller-supplied aliases, unrelated API keys, separate
databases, missing trusted consent and transport retries remain unresolved.
The paid path is still disabled.

Independent review identified legacy over-cap dispatch and cross-instance
concurrency gaps; dispatch now rechecks and tests cover separate ledger objects.
No actual provider request or payment occurred. Next: authenticated canonical
account/key identity, a single authoritative ledger, explicit consent, safe
reconciliation and independently authenticated consumption evidence.

## Escrow cancellation and Reactive replay checkpoints

Based on `e321b32`, the Anjoman ledger atomically cancels an attempt only
while still reserved and releases that hold, preserving an immutable cancellation
record and the idempotency key. Dispatched or uncertain attempts cannot be
cancelled this way. Cancellation and dispatch serialize in the same SQLite
database. Buyer and merchant values must still be authenticated by the caller;
account-to-key binding, authoritative shared storage, receipt reconciliation and
transport review remain activation blockers. No real money or provider API was used.

A separate Reactive callback journal records one claim per configured chain,
contract and event before model processing, across restarts and concurrent
workers sharing one SQLite database. Changed event evidence or ownership is
rejected; uncertain runs stay held for review. It is not wired to a worker
and neither CallbackEvidence nor caller-supplied addresses establish provenance
or authorization. Different reorg identities may still replay an origin event;
trusted deployment, finality policy, tenant binding and full origin-to-callback
verification remain required. No chain or model was contacted.

Independent source review covered both primitives; review findings led to
additional cancellation rollback/ownership tests and Reactive bounds/conflict
tests. Focused deterministic regression: 158 passed. Full Ruff and compilation
passed. Next: establish authenticated caller and account/provider binding and
reliable correlation before enabling either workflow.

## QDay invoice association safety checkpoint, 2026-11-24

Working tree based on `7c0d83a`: matching ERC-20 transfers now remain in
`requires_review`, since a matching amount and recipient do not prove which
invoice a buyer intended to pay. Historical `paid` records are presented as
requiring review while retaining their original database state and evidence.
Legacy transaction bindings can no longer be cleared and reused. Focused tests
pass; independent source review found no further material issue within this
limited scope. The two invoice stores still have separate replay namespaces;
older binaries or direct SQL bypass the read projection. Neither store is a
fulfillment authority. An invoice-bound contract or equivalent, unified replay
control, buyer-approved wallet flow and genuine Aevum payment remain open.
No live provider or blockchain transaction was performed.

## Firebase staging preparation, 2026-11-26

Created Firebase project `dealpilotai-hackathon-261126` on the signed-in account;
billing was not enabled at inspection. Prepared a Hosting rewrite to a future
Cloud Run staging service and a static 404 page. No backend, hosting release,
new database, real payment or public application URL has been deployed. The
staging entrypoint now refuses `DEMO_MODE`, which can open legacy dashboard
routes. A dedicated database and explicit billing/paid-resource approval remain
necessary. See [Firebase staging](FIREBASE_STAGING.md).

## Firebase deployment attempt, 2026-11-26

The operator authorized a single-instance billed staging deployment, subject to
checking database costs before creating a paid database. Firebase CLI is signed
in as the project owner, but the active Google Cloud CLI account lacks access to
the Firebase project. Owner-account Cloud CLI authentication is pending. A
Cloud SQL staging option and cost estimate are recorded in `FIREBASE_STAGING.md`;
no billing link, cloud service, database or hosted app was created in this
attempt. Live payments remain disabled.

## Firebase billing and database provisioning, 2026-11-26

The operator approved the disclosed staging costs. Billing is linked, a private
image repository and staging service identity were created, and creation of the
approved small PostgreSQL instance was requested. The temporary project billing
role used to link accounts was removed. No Cloud Run service or Hosting release
exists yet. Local staging startup exposed missing `libpq` and an incorrect smoke
test health path; the Dockerfile is being repaired and tested before release.

## Firebase staging deployed, 2026-11-26

Hosting https://dealpilotai-hackathon-261126.web.app/ now routes to Cloud Run
revision `dealpilotai-staging-00001-kbv`, built from application commit
`4bd4496`, with max instances 1. Isolated Cloud SQL is running with backups;
the application has no elevated database role. Public health and shop requests
returned 200, the protected users API returned 403, and readiness returned 503
with durable commerce storage available and PayPal credentials absent. Browser
shop loads at desktop and mobile viewports returned 200. No live payment or
sponsor integration was enabled. This is staging, not submission or production
readiness; billing is active and the database incurs charges. Details:
[FIREBASE_STAGING.md](FIREBASE_STAGING.md).

## Assistant and storefront repair, 2026-11-26

Live audit found `/api/ai/recommend` returned deterministic catalog results,
because the staging revision had no configured model provider. The legacy owner
link led to an unavailable route, merchant self-service was disabled, and the
crypto/payment integrations were not enabled. Added a keyboard-accessible
assistant dialog using the existing grounded endpoint, clear fallback and demo
status text, and navigation that respects the actual account configuration.
Provider requests now have a per-process aggregate limit and output-token bound;
this is not an account-wide or durable spending cap. The user authorized using
an existing Featherless key. The configured 27B model returned BadRequestError;
a bounded local run with the available `Qwen/Qwen3-8B` returned a real grounded
recommendation. No secret was printed. Domain DNS records were added by the user;
Firebase still reported ownership and certificate validation pending at the time
of the check. Owner settings, crypto checkout and production readiness remain
open. See TEST_EVIDENCE.md for tests and deployment verification.

## Assistant staging deployment — 2026-11-26

Cloud Run revision `dealpilotai-staging-00002-86n` serves application commit
`bf34860` through the Firebase Hosting site. With user authorization, an existing
Featherless key was placed in Secret Manager and bound only to the staging
service. Live browser tests opened and closed the assistant popup at desktop and
mobile widths. One public staging popup request returned provider `featherless`,
`fallback=false`, and one catalog-grounded item. The model is `Qwen/Qwen3-8B`;
retries are disabled and the one-instance service has a per-process provider
request limiter. The limiter is not durable or an account-level spending cap.
No PayPal credentials are configured; CMC and Telegraph remain disabled.
Firebase reports `ifdeal.tech` ownership active and certificate validating; HTTPS
was not yet valid when checked. Merchant self-service settings and crypto payment
workflows are not implemented or enabled; no submission readiness is claimed.

## Custom domain and owner workspace checkpoint — 2026-11-26

HTTPS on `https://ifdeal.tech/shop` returned 200 with certificate validation
successful. A real mobile browser assistant request returned Featherless,
`fallback=false`, and a catalog-grounded item. Added a public platform overview
and a tenant-scoped merchant workspace with catalog creation and audited stock
adjustments. Merchant accounts remain disabled in public staging: trusted ingress
rate limiting and end-to-end storefront/checkout tenant integration remain open.
Crypto payments, CMC and Telegraph remain disabled; no payment is claimed.
Focused tests: 42 passed, two deprecation warnings; Ruff, JS syntax and diff
checks passed. Deployment verification is recorded separately.

## Custom-domain release — 2026-11-26

Cloud Run revision `dealpilotai-staging-00003-jvz` serves app commit `fc13fb6`
through Firebase at `https://ifdeal.tech`. HTTPS verification succeeded. Shop,
platform and health returned 200; protected users returned 403 and readiness
returned 503 because payment prerequisites are absent. A live mobile browser
request returned `provider=featherless`, `fallback=false`, one grounded item,
and no page errors. The dialog closed with Escape. The owner workspace is
implemented and locally tested but remains disabled in staging pending its
security and storefront/checkout integration gates. Crypto payments and sponsor
integrations are not enabled. This staging release is not a production release.

## Frontend audit and selection fix — 2026-11-26

Targeted ECC security, verification and production audit continues in
[FRONTEND_RELEASE_AUDIT_2026-11-26.md](FRONTEND_RELEASE_AUDIT_2026-11-26.md).
The inline and popup assistants could show stale cart selections; a browser
regression reproduced this and the selection controls were synchronized. The
root changelog moved into `docs/` with links updated. This is a targeted audit,
not a claim of a completed function-by-function review. Owner accounts and
crypto payments stay disabled in staging; merchant-pilot, live-money and
hackathon submission gates remain open.

Application commit `5af4f56` is deployed on `ifdeal.tech` as Cloud Run
revision `dealpilotai-staging-00004-699`. Live mobile assistant inference
returned Featherless with no fallback; local selection synchronization tests
passed. Non-browser tests: 748 passed, 10 skipped; selected browser tests: 19
passed. Lockfile audit found no known vulnerabilities. This targeted pass did
not complete a function-by-function audit or resolve the documented owner,
crypto, sponsor settlement and production gates.

## Merchant invitation UI — 2026-11-26

Added an owner-only invitation form and invited merchant registration page to
the existing disabled-by-default account feature. The code does not send email;
owners must share one-use invitation codes privately. A browser flow covers
invitation, registration and separate sign-in; the acceptance endpoint requires
CSRF, rate-limits locally and rejects replay. Account responses use `no-store`.
Focused tests: 58 passed, one datetime deprecation warning. Merchant accounts
remain disabled in staging: trusted shared ingress controls, independent security
review and end-to-end tenant checkout are outstanding. Shopper email accounts,
verification, recovery and durable order ownership are not implemented; the
next steps are in [ACCOUNT_AUTH_PLAN_2026-11-26.md](ACCOUNT_AUTH_PLAN_2026-11-26.md).

## Shopper identity groundwork — 2026-11-26

Added a durable Firebase-project/subject to opaque shopper actor mapping and a
separate Firebase Admin session boundary. Focused deterministic tests reject
unverified email, stale authentication, wrong project and revoked/invalid
sessions, and verify SQLite persistence and concurrent mapping. These modules
are not connected to app routes or checkout; Firebase Admin is not installed or
configured and no provider call was made. Merchant and shopper registration
remain disabled publicly. Guest-order ownership, shared ingress controls,
PostgreSQL migration and a real end-to-end verification remain open. Details:
[ACCOUNT_AUTH_PLAN_2026-11-26.md](ACCOUNT_AUTH_PLAN_2026-11-26.md).

## Account and workspace inventory — 2026-11-27

The branch contained test checkpoint `900a31f` and an untracked shopper session
route. The route was checked with its existing tests; it remains unregistered.
Firebase Admin 7.8.0 was pinned and installed in an isolated environment; a real
SDK initialization and invalid-token rejection were observed, not a real user
login. A disposable PostgreSQL identity concurrency/restart test passed.
Guest-order claims, registration and recovery UI, live Firebase configuration,
shared ingress, independent security review and account enablement remain open.
A private archive of worktrees, distinct environment files and historical
recovery bundles was created and integrity-read before any consolidation.

## Workspace consolidation and guest-order claim — 2026-11-27

The single active checkout is `/home/watcher/work/DealPilotAI`, on
`hackathon-mania`. The other requested top-level directories were removed after
their contents, including distinct ignored environment files, SQLite databases
and recovery bundles, were archived and the archive was read successfully. The
private archive and the main checkout's prior `.env.example` patch are under
`.git/dealpilot-preserved/` (not tracked or public). The existing root `.env`
and untracked `task-check-dec22.md` were preserved. The `.env.example` conflict
was resolved using the branch version, which includes the existing CMC key
placeholder and the branch's newer settings. No secrets were merged or printed.

An isolated one-time guest-order read grant was added and tested on SQLite and
PostgreSQL. It does not change payment ownership/state and is not wired to public
routes. Session routes are likewise unregistered. Firebase UI, account recovery,
real verified users, protected route integration, versioned migrations, ingress
controls and independent security review remain open. Public account enablement
and production readiness are not claimed.

After consolidation, the existing `.env` specified a relative SQLite database
`commerce.db` that was absent in the primary directory. The recovered snapshot
from the private archive passed `PRAGMA integrity_check`; it was restored to the
missing configured path using exclusive creation, with no existing file
overwritten. The restored database and `.env` are ignored by Git. Do not run
production or destructive tests against it.

## Shopper account integration — 2026-11-27

The optional shopper blueprint now has a Firebase-backed account page and an
explicit CSRF-protected guest-order claim endpoint. Local tests use SDK doubles;
claimed-order reads skip payment reconciliation. The blueprint is not registered
in the deployed app. A read-only Firebase Auth configuration check returned HTTP
403, leaving email/password enablement and domain authorization unverified.
Account activation still requires the gates in ACCOUNT_AUTH_PLAN_2026-11-26.md.
The task checklist was moved unchanged to `docs/hackathon-mania/task-check-dec22.md`.

A follow-up on 2026-11-27 found the Identity Toolkit API disabled and enabled it
for the existing Firebase project. The configuration GET using that project for
quota then returned 404; Authentication initialization, email/password and
authorized-domain configuration remain unverified. This did not enable public
registration. Focused shopper, merchant and security verification: 82 passed,
three datetime deprecation warnings. A mobile live assistant call returned a
real Featherless result with no fallback.

## Staging revision — 2026-11-27

Cloud Run revision `dealpilotai-staging-00005-gg9` serves application commit
`1675a46` at `https://ifdeal.tech`. A mobile browser verified shop HTTP 200 and
one real Featherless response with `fallback=false`; no browser page errors.
The shopper account page returns 404 because the optional blueprint remains
unregistered, and merchant accounts, CMC and Telegraph remain disabled. Firebase
Authentication initialization and the other account/security gates remain open.
The project remains staging, not production- or hackathon-submission-ready.

## Firebase account configuration — 2026-11-27

The user completed Firebase console setup. A read-only project configuration
request returned HTTP 200 with email/password enabled and `ifdeal.tech` an
authorized domain. Shopper account components are now wired only for an
explicitly opted-in local demo profile; non-demo startup rejects that switch.
Tests use isolated stores and fake provider responses, not a real user or email.
Public staging accounts stay disabled until provider and security gates pass.

## Local real-email test preparation — 2026-11-27

Added `scripts/run_shopper_auth_demo.py` to start an isolated loopback-only demo
with a temporary SQLite database, no payment or AI credentials, and the existing
Firebase web configuration. A local page load returned 200 and an unauthenticated
session returned 401. A browser rendered the page with no page errors; no test
account or email was created. Google Application Default Credentials were not
available when checked, so real server-side session verification awaits operator
Google sign-in. This is a development-only test and must not be publicly hosted.

The user reported no signup email. Firebase Admin confirmed the requested test
account does not exist. ADC's quota project was configured for the existing
Firebase project, resolving the lookup permission problem. Signup UI error
feedback and minimum password guidance were improved; real registration and
email verification still need user-led confirmation. No secrets were saved.

A user-authorized real Firebase registration succeeded in the local demo.
Firebase Admin confirmed the test account exists and is currently unverified;
email delivery and user verification are pending. The temporary generated
password was not stored; the user can set their own with password recovery. The
public account feature remains disabled.

The user reported a failed verification-link experience, but Firebase Admin
subsequently confirmed the test account's email is verified. The cause of the
reported UI failure is unknown. The user must set their own password through the
local recovery page and test sign-in; public accounts remain disabled.

The user reports successful password recovery and local shopper sign-in.
Firebase Admin independently confirms the test account is enabled and verified.
Server-session behavior and order access still need independent confirmation;
public account activation, ingress controls and independent security review
remain open.

The user reported `authenticated: false` after the local shopper sign-in.
Root cause is not yet confirmed. The local server was launched before ADC's
quota project was fixed and may have cached earlier credentials. Added redacted
SDK error-category logging without tokens or provider messages; 21 focused tests
passed. A local-server restart and user-led sign-in/session recheck are pending.

2026-11-27: The original local process was still running with its old start
time; a separate loopback-only demo was started on port 5056 for a fresh check.
The account page previously reported success without confirming that the
browser could read the server session. It now checks the session first, and a
CSS rule correctly hides the sign-out button when signed out. Focused browser
and session tests passed (19); the real-session root cause remains unverified,
and public account activation remains gated.

## Firebase Hosting session diagnosis — 2026-11-27

The custom domain returned HTTPS 200 with a valid certificate. Two consecutive
live CSRF requests did not retain a stable token; the response set Flask's
`session` cookie. Firebase Hosting documents that only `__session` is forwarded
to Cloud Run. A separate live assistant request returned a Featherless result;
this is not proof that the entire browser flow is reliable. The staging entrypoint
now uses `__session` for the Flask session. This rotates existing guest sessions;
it does not enable shopper accounts, whose separate cookie requires a compatible
session design and the outstanding security gates. The imported chat archive
contains an MIT license declaration and stores delete passwords in plaintext;
its code has not been integrated or removed.

The fix was deployed as Cloud Run revision `dealpilotai-staging-00006-tej`
from source commit `4eb0ccf`. The no-traffic candidate passed health, shop and
session persistence checks before promotion. After promotion `ifdeal.tech`
returned a stable CSRF token and the `__session` cookie. A mobile Chromium
popup test returned HTTP 200 with `provider=featherless`, `fallback=false`,
and no page errors; its query returned zero items, so recommendation usefulness
is not established. Shopper accounts remain disabled. Community and messenger
pages are not implemented. Staging is neither production- nor submission-ready.
The live `/api/catalog` returned an empty list, explaining why a catalog-grounded
response cannot recommend a merchant product. Merchant self-service is still
disabled; adding actual products requires a secure owner workflow and verified
merchant-provided data. No fictional inventory was inserted.

## Platform implementation — shared sessions, 2026-11-27

Added encrypted database browser sessions and moved opt-in shopper routes/order
claim checks to that single session. Login rotates the opaque cookie and CSRF;
logout revokes the database row. SQLite security tests and actual isolated
PostgreSQL contention/restart tests passed. See PLATFORM_COMPLETION.md for the
agreed scope and remaining steps. These changes are not deployed and do not
enable public accounts, live payments, or any hackathon completion claim.
