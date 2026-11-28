# Hackathon Mania status

Updated 2026-11-28 UTC. Canonical checkout `/home/watcher/work/DealPilotAI`,
branch `hackathon-mania`. The operator's untracked task notes remain untouched.

## Current candidate — bounded access retention and initial T3 identity

Replaced the internal unbounded cleanup with one default-dry-run batch:
500 rows/table by default,1000 maximum, at least1h expired grace, paired quota
keys, PostgreSQL skip-locked partitioning and atomic aggregate audit. Schema
preflight is inside the same timed transaction; CLI connection establishment
is bounded. No financial, guest-claim or existing audit history is removed.
[Operations](../pilot/ACCESS_RETENTION.md). No hosted cleanup/schedule/deploy.

Frozen Python runtime: **1534 passed/5 skipped/37 warnings in765.01s**, **87.97%**
line coverage (8802/10006), real disposable PostgreSQL17.6/Chromium and synthetic
business/provider inputs. Focused26 pass; new cleanup41/41 lines and18/18 branches.
Independent26 plus real CLI/SQLite/audit contention probes pass. Review repaired
the initial preflight timeout gap. A fixture mixed persisted order state with an
expired presentation field; corrected without changing financial behavior.

T3 identity now accepts exactly agent DID/org DID/expiry; operation inspection
rejects this minimal policy before HTTP. Final34 SDK/CLI checks pass95.87%;
independent33 before final test-only additions, runtime reviewed. The prior
39816f8 checkpoint passed all6 [CI jobs](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46140334766).
Exact-source new CI, source hashes and final checks are tracked in
[evidence](evidence/access_cleanup_2026-11-28.json).

The operator obtained T3 developer credits but optional TLS-key attestation
failed before the credentialed organization request. Reproduced without keys:
public HTTPS endpoint returns400 saying TLS is required. Official SDK documents
its ALB rollout limitation. Genuine pinned signed-manifest and keyless encrypted
enclave handshake succeeded, unsafe trust false; no identity/auth/contract/org
created. [Evidence](evidence/terminal3_public_trust_2026-11-28.json). Reviewed
standard **Testnet admin session** guidance retains required manifest/DKG checks;
it makes no protected-data/token/opaque-key production claim. An exposed developer
credential must be replaced privately before the authorized organization creation.
Never record its value in this repository or reuse it for new ownership.

Registry34:20 TESTED_MOCK,7 TESTED_LIVE,7 BLOCKED,0 VERIFIED_COMPLETE; not an
exhaustive completion denominator. Hosted7878875/00038-kow, catalog and financial
controls unchanged. Main/.env/operator notes preserved. No entry is ready.

Next: fresh credential → one-time authorized T3 organization/agent setup with
retained actual DIDs; then scoped reviewed protected workflow. Continue monitored
operations and sponsor code; authentic merchant terms, deployment approvals,
genuine transactions/runtime/adoption and event eligibility remain separate gates.

## Verified source39816f8 — initial official Terminal 3 SDK discovery boundary

Added the optional [SDK inspector](TERMINAL3_SDK_READS.md), pinned official
`@terminal3/t3n-client`0.8.0. Actual identity, versioned read-only descriptor and
member/org delegation methods; fixed testnet host, strict scopes, no redirects,
bounded reads, generic errors and private new-only evidence CLI. No protected
invocation, grant write, account creation or financial action. Credential-org
membership is explicitly not contract ownership or TEE attestation.

**31 SDK/CLI tests pass**,95.73% scoped line coverage; actual SDK with injected
synthetic HTTP, no real credentials or credit use. Independent31 tests plus a
real-timer stalled-body probe passed. Review repaired abort handling and clarified
ownership limits. Final source includes explicit untracked-runtime provenance.
Pinned npm install/audit (zero vulnerabilities), Node syntax, Ruff, compile,
pipcheck and diff checks pass. Exact-source CI/secret scan are recorded in the
[checkpoint evidence](evidence/terminal3_sdk_reads_2026-11-28.json).

That checkpoint tracked33 criteria:19 TESTED_MOCK,7 TESTED_LIVE,7 BLOCKED,
0 VERIFIED_COMPLETE; not an exhaustive submission denominator. Full T3 protected
operation and adoption remain blocked by engineering plus real account/delegation
access. Setup instructions explain how to obtain prerequisites before supplying
any key. `.env`/operator notes/main/hosted deployment are unchanged.

Next: official Algorand x402 protocol/access analysis and the next unblocked code
boundary. Reviewed deployments, authentic offerings, sponsor-specific genuine
evidence and production operations remain required; no submission is ready.

## Previous verified source — ddcca3d, governed Reactive commerce advice

Added the optional [Reactive worker](REACTIVE_WORKFLOW.md): runtime-pinned
origin → Lasna request → callback correlation, current merchant authority,
expiring SKU/call grants, atomic PostgreSQL claim/quota before inference,
immutable history, no automatic retry and grounded retained results. Explicit
operator CLI only; no public route, hosted migration or financial action.
Independent review repaired schema drift/ownership, evidence integrity,
configuration mutation and synthetic-model provenance. Product changes during
inference withhold advice. Local backup/restore preserves output, quota and replay.

Frozen runtime: **1,507 passed /5 skipped /38 warnings in362.32s**, **87.92% line
coverage** (8,759/9,963), real disposable PostgreSQL17.6 and Chromium; provider,
identity/catalog and settlement inputs synthetic. The restore test was added
after full collection; final focused **122 passed /0 skipped in36.04s**, **93.03%**
(507/545) includes it. Independent121 focused +8 probes +1 restore passed, with
no remaining material finding in the internal scope. Compile, Ruff, pipcheck,
core/new-lock/npm audits and fresh pinned install/import/Keccak/help checks pass.
Exact-source [CI46139262359](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46139262359)
passed all five jobs. Python3.14 core1383/14 skipped,82.80%; Reactive122/0,92.64%;
optional QDay175/0,92.56%; local EVM/SDK jobs green. Counts overlap. Final secret
scan and artifacts are recorded in [evidence](evidence/reactive_advice_2026-11-28.json).

Genuine read-only chain-ID requests through the new bounded public transport
matched Base Sepolia84532, Lasna5318007 and Unichain Sepolia1301 at11:14:39UTC.
No origin/reactive/callback transaction or associated genuine model run occurred.
[Submission preparation package](submissions/reactive/README.md) is explicitly
not ready. Hosted source remains7878875/00038-kow; payment controls remain off,
catalog0 and the new optional worker/schema remain inactive. Ignored.env and
untracked operator notes were preserved; main unchanged.

That checkpoint tracked32 criteria:18 TESTED_MOCK,7 TESTED_LIVE,7 BLOCKED,
0 VERIFIED_COMPLETE. It remains an incomplete denominator, not a submission score.
Remaining code includes coordinated deployment/cutover/monitoring/review
operations, Terminal3 protected SDK workflow and event-specific Algorand x402; authentic
merchant data, sponsor access/eligibility and genuine settlement/runtime evidence
remain separate gates. No event is ready to submit or live-money-production-ready.

Next executable work: reviewed testnet deployment/unsigned operator plan and
coordinated Reactive policy/grant/authoritative-history operation. Enable nothing
until deployment/funding and genuine model authorization are concrete and approved.

## Previous source checkpoint — efdc841, protected QDay wallet workflow

Implemented the opt-in [wallet checkout](QDAY_WALLET_CHECKOUT.md), scoped merchant
fulfillment list/actions and separate owner QDay review counts. Default off;
strict operator manifest, managed schema/HTTPS/accounts and the master merchant
checkout gate are required. Unsupported SKUs/versions/token totals and self-pay
are rejected before a control signature. The browser checks account/network,
invoice/protocol/calldata/expiry and separates control proof, consent, allowance,
payment submission and authoritative reconciliation. No keys or automatic sends.

Independent review repaired initial permission events, duplicate/late wallet
requests, plan substitution checks, honest activation wording and unsupported
quote eligibility. CI 46130068657 then exposed a READ COMMITTED order/receipt
read race. A deterministic regression reproduced the failure; efdc841 joins both
financial rows in one MVCC snapshot and uses validated listing state/version.
**66 final affected tests pass**, plus independent 7 race cases and 1 listing probe.
The frozen source `efdc841` full run passed **1,392 tests /5 live skips /38 warnings
in 329.82s**, **87.65% line coverage**. Exact-source
[CI 46130534505](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46130534505)
passed all five jobs: Python 3.14 core 1,267/14 skipped at 82.42%; optional wallet/
goods/HTTP/browser 175/0 at 92.56%. Earlier 125 affected checks are supplementary.
[Current evidence](evidence/qday_wallet_checkout_2026-11-28.json).

Optional nonroot container built from 216 allowlisted runtime files; dependencies
and source hashes checked without network. No hosted deployment/migration or
wallet operation occurred. Anonymous HTTPS check 09:23:20 UTC: health 200,
readiness 200, catalog 0, `/qday/orders`404. Hosted source remains7878875/00038-kow;
accounts remain available, all payment controls remain disabled.

Remaining: authentic merchant goods and approved distinct recipient/token terms;
reviewed token/router deployment and shared policy; legacy ownership/cutover,
hosted role/grants/migrations/restore; monitored canonicality and authorized review
resolution; actual wallet-approved settlement and hosted journey. These include
engineering and operator gates, not only missing credentials. Buyer funding is
resolved; a public address is neither control proof nor transaction consent.

Tracked registry: 31 criteria, 17 TESTED_MOCK, 7 TESTED_LIVE, 7 BLOCKED and 0
VERIFIED_COMPLETE. It is not an exhaustive submission completion denominator.

Next executable task: prepare reviewed deployment/cutover using actual merchant
inputs and reviewed runtime policy. Preserve all
legacy history and never free an uncertain payment's stock by age.

## Previous source checkpoint — d3f1499, optional QDay goods rail

The supplied buyer wallet is funded: read-only chain 44005 verification at
2026-11-28 07:24:26 UTC confirmed **1 tQDAY / 5 tUSD8** with a same-block hash
recheck. [Funding evidence](evidence/qday_wallet_funding_2026-11-28.json).
This is neither control proof nor a purchase; no transaction was requested/sent.

Implemented [internal goods orders](QDAY_GOODS_ORDERS.md): atomic exclusive
PayPal/QDay quote conversion, separately approved integer token prices, scoped
EOA/session binding, durable exact consent before calldata release, independent
router receipt verification, one stock debit, replay/restart handling and manual
fulfillment permissions. Canonical contradictions persist a review flag that
blocks concurrent fulfillment without counting consumed stock twice. Historical
reads revalidate retained evidence but do not attest fresh chain canonicality.
Optional explicit PostgreSQL schema; no hosted migration or public registration.

Independent review passed **47 focused PostgreSQL/signature/restore tests** and
**5 adversarial probes**, synthetic RPC only. It found and verified repairs for
retained-receipt integrity, canonical contradictions/fulfillment races, final
consent expiry and nullable-review/schema drift. Local restore initially exposed
equivalent PostgreSQL cast rewriting; narrow normalization repaired it while
altered CHECKs remain rejected. Frozen full run: **1,318 passed / 6 skipped /
38 warnings in 397.14 seconds**, **87.44% line coverage** (8,141/9,310).
Five skips are opt-in provider probes. A separate PostgreSQL evidence-ledger
variable was unset; that sixth skipped case subsequently passed independently
against the same disposable database (1 passed,1.01s), not counted into the full
run. Compile, Ruff, pipcheck, both dependency audits and staged secret scan pass.
[Source CI](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46122723087)
passed all five jobs: Python 3.14 core **1,213 passed /12 skipped**,82.71% coverage;
optional financial job **102 passed /0 skipped**,91.10% coverage. [Checkpoint evidence](evidence/qday_goods_orders_2026-11-28.json).

**Hosted source remains 7878875 / 00038-kow. Public payments remain off.**
Next code: authenticated/rate-limited wallet HTTP/UI and review operations,
merchant token-term approval, legacy/hosted cutover and full reorg resolution.
External inputs: authentic offering and distinct merchant recipient/token price,
reviewed token/router deployment and genuine buyer-approved transaction. Wallet
funding is resolved; do not ask the operator to claim it again.

## Operator setup follow-up — public Aevum RPC

Confirmed the ignored local `.env` already contains the official `AEVUM_RPC_URL`;
retained all values and 0600 permissions. No wallet secret or unsupported variable
was added, and the legacy history path is unchanged. A bounded read-only request
through that exact configuration confirms chain 44005 and six token decimals.
Updated `.env.example` comments and the [wallet setup instructions](PAYMENT_ACTIVATION.md#prepare-the-test-wallet),
including current MetaMask token import, distinct buyer/merchant recipients and
public-address-only handoff. No API credential is needed for this public RPC.
Application/runtime configuration, hosted revision and payment activation are
unchanged. Both implementation 7878875 and documentation 32e7c45 passed all five CI
jobs; this follow-up changes comments/instructions only, not runtime image files.

## Current source checkpoint — 7878875, financial adapters inactive

The operator selected QDay TestNet checkout. New internal EOA wallet-control
proofs bind short-lived signatures to actor/session/domain/chain/order terms;
a canonical PostgreSQL held-quote wrapper derives terms from merchant records.
No public wallet route, order conversion, payment dispatch or settlement is
activated. See [wallet boundary](QDAY_WALLET_PROOFS.md) and
[activation/evidence steps](PAYMENT_ACTIVATION.md).

55 real local-signature/PostgreSQL cases pass (synthetic RPC), with 95.38% line
coverage of the two new proof modules. Independent review repeated 43 wallet and
12 quote cases plus adversarial probes; malformed-signature error handling was
repaired. The new owner-only operations page/API show aggregate catalog, payment
review and cleanup counts without mutation. Six focused SQLite/PostgreSQL/browser
cases pass, independently six. Frozen full source: **1,272 passed / 5 skipped /
38 warnings in 312.16 seconds**, Python 3.13.5, **87.33% line coverage**; actual
local PostgreSQL/Chromium. Compile, Ruff, pipcheck, both lock audits and staged
secret scan pass. All five [exact-source CI jobs](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46116602853)
passed: Python 3.14 core **1,213 passed / 11 skipped**, 85.46% coverage; dedicated
wallet job **55 passed**, 94.80% proof-module coverage; both EVMs and SDK.
Source-only image/local boot and no-traffic probes passed before promotion.

Fresh ifdeal.tech HTTPS health/readiness checks pass, catalog remains empty;
sandbox OAuth succeeds. Fresh Aevum read-only metadata confirms chain 44005,
published token code and six decimals. None is genuine settlement evidence.
Creators credential fields remain 0/3. Scraped referrals cannot create merchant
inventory or permission to invoice an Amazon purchase.

## Current hosted checkpoint — 7878875 / 00038-kow

https://ifdeal.tech serves **dealpilotai-staging-00038-kow**, source **7878875**,
at 100% traffic. Image digest:
`sha256:65d3e8c150563ec1c279177bd1cf457ffb20f8c5dfe18ad77ebaf2b702cc4351`.
Only 224 allowlisted committed runtime files entered the image. Public
`/api/health` and `/api/ready` return 200; protected owner operations redirect/deny
anonymous access. The new `/owner/operations` view is available to the verified
platform owner. No real password login or authenticated owner inspection was
repeated in this rollout; local identity-double browser checks do not substitute.

At **2026-11-28 06:33 UTC**, HTTPS, public pages, mobile 320 layout, popup guidance,
anonymous session/CSRF continuity and missing-CSRF rejection passed after promotion.
Environment/secrets references, resources, account identity, managed schema 9,
concurrency 4 and max 1 are unchanged. Financial controls and affiliate fetching
remain off. Optional proof SDK is not installed, no wallet/journal schema was
created, and no public wallet endpoint is enabled. Review tag removed. Compatible
rollback: **00036-pob**, source 39cb235; older 00033 remains historical fallback.

[Checkpoint evidence](evidence/qday_wallet_proofs_2026-11-28.json). Limited staging,
merchant pilot, live-money production and sponsor submission readiness remain
separate; none of the latter three is declared complete.

## Previous verified source checkpoint — 39cb235, journal inactive

Implemented the independent PostgreSQL QDay policy/reservation/observation
journal. Shared epoch/CAS fences stale workers; canonical business references and
transaction hashes are unique inside one journal. Immutable plans and first
receipts survive worker exit and a local PostgreSQL dump/restore. Inspection
revalidates retained evidence offline and explicitly performs no fresh chain check.

**42 actual isolated PostgreSQL cases pass**, independently **42**. Review repaired
canonical-evidence and schema/trigger drift gaps. Frozen full source: **1,211
passed / 5 skipped / 38 warnings in 229.12 seconds**, Python 3.13.5, **87.07% line
coverage**; actual local PostgreSQL/Chromium. Compilation, Ruff, dependency
consistency/audit and staged secret scan pass. Provider/chain evidence is
synthetic. [Exact-source CI 46108784161](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46108784161)
passed all four jobs: Python 3.14 core **1,207 passed / 9 skipped**, SDK **94 passed**,
both local EVMs, audits and secret scan. Source-only image preflight passed.

No hosted journal migration, public route, wallet signing, broadcast, settlement
or fulfillment was enabled. Trusted platform order/wallet/quote/inventory mapping,
legacy cutover and real provider evidence remain engineering/activation gates.
See [journal boundaries](QDAY_POSTGRES_JOURNAL.md) and
[evidence](evidence/qday_postgres_journal_2026-11-28.json).

## Test-only CI follow-up

Documentation commit dd6f0d0's CI 46109468905 exposed an existing browser fixture
race: its synthetic offer expired five seconds after setup, before Chromium
navigation on that runner. The server correctly hid it. The fixture now pins
server/browser Date, proves a valid referral, then advances exactly to expiry;
the real interval must remove it and the API must return an empty list.
**3 focused tests passed**, independently **1 browser case passed**. Independent
review found no weakened assertion or product change. Full application/CI numbers
above remain exact evidence for runtime 39cb235; this follow-up changes only a
test and documentation, so the deployed application does not require rebuilding.
Correction **a0a6291** passed [all four CI jobs](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46109965919):
Python 3.14 **1,207 passed / 9 skipped**, 87.12% coverage, SDK, both local EVMs,
audits and secret scan. All 218 runtime-image source files match that commit.

## Previous hosted checkpoint — superseded by 00038

https://ifdeal.tech runs application **39cb235**, revision
**dealpilotai-staging-00036-pob**, at 100% traffic. Source-only image, local isolated
PostgreSQL boot, no-traffic checks and promoted-domain verification passed.
HTTPS, health/readiness, mobile navigation, anonymous cookie/CSRF behavior and
protected-route denial pass. Runtime configuration, secrets, schema 9,
concurrency 4 and service/revision max 1 are unchanged. Review tag removed;
account-compatible rollback is **00033-juc**. The independent journal remains
unmigrated and inactive. New domain checks passed at 2026-11-28 04:48 UTC;
pre-rollout anonymous session/CSRF continuity survived promotion.

Limited shopper/platform accounts, merchant applications, community and private
support remain enabled. Real operator sign-in, session restore, owner access and
logout passed on 75b1eb7/revision 00024; account code/config are unchanged here.
Fresh password sign-in was not repeated on 00036. All new merchant checkout,
tenant sandbox payments, affiliate fetching and sponsor financial controls remain off.

## Previous hosted engineering checkpoint

- Original QDay invoice contract, exact-amount plan and read-only router receipt
  verifier. Local Python/Solidity agreement, EVM failure/replay cases and strict
  evidence checks pass. Existing transfers remain in review; observations do not
  grant settlement or fulfillment authority.
- Durable internal same-ID router reservation: persisted immutable plan/policy,
  atomic concurrency guards, older-writer/REPLACE protection, retained ambiguous
  attempts, canonical inspection and malformed-history denial. Scoped independent
  review repaired configured-floor and blank-actor gaps. **205 combined QDay
  tests pass**, independently repeated with extra adversarial probes.
- Separate-process abrupt exit/recovery retained the identical local reservation
  and denied a competing router. This is local SQLite evidence, not hosted
  financial durability or an actual payment. No public route activates the module.
- Merchant onboarding/store cards, product/service form requirements and mobile
  CSV wrapping; public inactive Aevum setup guidance and corrected cart wording.
- Vulnerable optional Reactive test tools replaced with pinned EDR; both local
  EVM suites and npm audits pass. CI pins the official Omni library.

Full source 45d30c7: **1,168 passed / 5 skipped / 39 warnings**, 216.09 seconds,
Python 3.13.5, **87.01% line coverage**; actual disposable PostgreSQL/Chromium.
Exact-source [CI 46051802129](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46051802129)
passed all four jobs: Python 3.14 core **1,164 passed / 9 skipped**, SDK **94 passed**,
both local EVMs, audits and secret scan. Follow-up 41aee98 closes one test fixture
connection and clarifies durability docs; runtime unchanged, 32 focused tests pass and all four follow-up CI jobs pass.
A final test-only abrupt-exit regression passes with 33 reservation cases
(independently 33) and 206 combined QDay cases.
No project-wide types, branch coverage or warning-free release is claimed.

Genuine Aevum read-only RPC confirmed chain 44005, code present and 6 decimals;
no independently reviewed token implementation, public deployment or transfer.
Catalog remains empty and the assistant returns an honest 409 without model use.
Creators API credential fields remain **0/3 present**; no HTML scraper ran and
no scraped offers were published as merchant inventory.

## Remaining executable queue and gates

1. QDay: protected order/quote/inventory/wallet workflow is locally implemented.
   Complete reviewed deployment, actual merchant token terms, monitored
   settlement/reorganization and cross-rail/legacy cutover, restricted database
   grants and hosted recovery before any public wallet/payment activation.
2. Merchant operator: apply at `/workspace`, enter authentic offerings/CSV, then
   approve at `/owner`. Select PRIMARY_STORE_SLUG after publication. Approved
   Creators access is a separate referral lane; it cannot create merchant stock.
3. Complete Telegraph paid/account/receipt verification, deployed Reactive loop
   with runtime AI, T3 protected SDK workflow and event-specific Algorand x402. Obtain genuine
   authorized evidence; CMC originality/access and Cortensor publication/official
   submission destination remain gates. BCH's build period ended.
4. Refund/dispute/shipping, safe ambiguous-outcome inventory release, hosted
   restore, cleanup/monitoring, privacy/abuse/support operations and historical
   credential revocation remain production work.

No entry is ready to submit and no production readiness is claimed. Remaining
work includes engineering as well as external dependencies. No funded action,
public contract deployment, post or submission occurred. Guest cutover deadline
remains 2026-11-28T17:29:59Z; retain its journal.

[Release](RELEASE_CANDIDATE.md) · [Evidence](evidence/qday_dispatch_2026-11-27.json) ·
[Protocol and gates](QDAY_INVOICE_PROTOCOL.md) · [Acceptance](ACCEPTANCE_MATRIX.json) ·
[Blockers](BLOCKERS.md) · [Submissions](SUBMISSION_DASHBOARD.md) ·
[Earlier status history](../archive/2026-11-27/STATUS_BEFORE_QDAY_PROTOCOL.md).
