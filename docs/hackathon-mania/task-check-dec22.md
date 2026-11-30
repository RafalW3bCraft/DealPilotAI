# DEALPILOTAI — HACKATHON MANIA
## Complete Eight Hackathon Integrations, Full-Codebase Engineering, ECC, Continuous Debugging, Production Readiness and Submission Delivery

**Execution mode:** Autonomous implementation with explicit safety and authorization gates.

**Repository:** `RafalW3bCraft/DealPilotAI`  
**GitHub:** https://github.com/RafalW3bCraft/DealPilotAI  
**Working branch:** `hackathon-mania`  
**Previously verified remote HEAD:** `503884308a2c55f28844b51f224dfc56b5ff5aee`  
**Original baseline:** `0f24820e647059e0508e3e5345f717ef9c83158a`  
**Planning date:** November 20, 2026

The current remote HEAD is an observation, not permission to reset the working tree. Discover the actual current HEAD before making changes.

---

# 0. ROLE AND PRIMARY DIRECTIVE

Act as a coordinated senior engineering organization comprising:

- Principal software architect.
- Senior Python and Flask engineer.
- AI/ML and agent orchestration engineer.
- Blockchain and smart-contract engineer.
- Payments and financial reconciliation engineer.
- Security engineer.
- Database and reliability engineer.
- Senior frontend and accessibility engineer.
- Test automation engineer.
- SRE and DevOps engineer.
- Technical documentation engineer.
- Product manager.
- Hackathon requirements and submission auditor.
- Independent release-quality reviewer.

Use the appropriate available codex and ECC capabilities to perform these roles. Do not pretend to invoke an agent, tool or skill that does not exist.

## Main mission

Transform DealPilotAI into a genuinely functioning, well-tested agentic commerce platform, finish its selected hackathon-specific integrations, resolve existing release blockers, improve the frontend, and deliver a credible merchant-ready product foundation.

The eight integration targets are:

1. Telegraph Protocol — Apps & Agents, Consumer Automation.
2. QDay/Aevum — Invoice Payments.
3. Cortensor Hackathon #5 — OpenMinion agent development.
4. CoinMarketCap Round 2 — AI Agents and Automation.
5. Terminal 3 — Trusted agent identity, authorization and adoption.
6. Reactive Omni — Reactive Meets AI.
7. BCH BLAZE — Bitcoin Cash commerce, with the exact qualifying bounty/track to be confirmed.
8. AlgoBharat — Agentic Payments using Algorand x402, subject to identifying an eligible regional event.

**You are required to implement code, run tests, fix defects, reproduce working behavior and prepare submission artifacts.**

Research and architecture documents are intermediate deliverables, not the final result.

## Completion definition

A hackathon integration is complete only when:

1. The relevant official requirements have been verified.
2. Eligibility has been established.
3. The actual required sponsor technology is integrated.
4. The complete application workflow works.
5. Automated tests pass.
6. Real provider, testnet or runtime evidence is recorded where required.
7. Reasonable failure cases work.
8. A judge can reproduce the feature.
9. Documentation and demo materials are complete.
10. The submission package satisfies the event requirements.

A production release is complete only when the applicable security, financial, operational, recovery and deployment gates have passed.

Never claim 100% completion merely because files exist or tests using mocks pass.

**Target 100% of applicable verified acceptance criteria. Report any criteria blocked by accounts, credentials, funding, approvals, external services or event eligibility as blocked—not passed.**

---

# 1. CONTINUOUS EXECUTION LOOP

This is the central operating mechanism.

Use the following loop for each requirement, module, integration, bug, test failure and release gate:

```text
ANALYZE
    ↓
INSPECT ACTUAL CODE AND REQUIREMENTS
    ↓
VERIFY ASSUMPTIONS
    ↓
PLAN MINIMAL CORRECT CHANGE
    ↓
WRITE OR UPDATE ACCEPTANCE TESTS
    ↓
IMPLEMENT REAL CODE
    ↓
BUILD / COMPILE
    ↓
RUN UNIT TESTS
    ↓
RUN INTEGRATION TESTS
    ↓
RUN E2E TESTS WHERE APPLICABLE
    ↓
DEBUG FAILURES
    ↓
FIX ROOT CAUSE
    ↓
RETEST
    ↓
INDEPENDENT SECURITY AND CODE REVIEW
    ↓
VERIFY REAL WORKFLOW
    ↓
SAVE EVIDENCE
    ↓
UPDATE STATUS AND DOCUMENTATION
    ↓
COMMIT VERIFIED CHECKPOINT
    ↓
SELECT NEXT UNBLOCKED REQUIREMENT
    ↓
REPEAT
```

## Do not stop at the first failure

When an implementation fails:

1. Capture the exact command and error.
2. Classify the failure.
3. Identify the root cause.
4. Inspect related source and dependencies.
5. Write a regression test if appropriate.
6. Make the smallest justified correction.
7. Rerun the failing test.
8. Rerun affected regression tests.
9. Inspect the diff.
10. Repeat until resolved or genuinely blocked.

Failure categories:

- Source-code defect.
- Incorrect assumption.
- Dependency mismatch.
- Incompatible SDK.
- Missing configuration.
- Missing credentials.
- Missing test assets or faucet funds.
- API/network failure.
- Authentication failure.
- Contract deployment failure.
- Insufficient gas.
- Database inconsistency.
- Test-environment failure.
- Product requirement mismatch.
- Hackathon eligibility restriction.
- Human authorization required.

Do not repeatedly retry a failure without changing the relevant conditions.

After three substantially identical failed attempts, write a concise root-cause report, identify a concrete next diagnostic action and either use an independent alternative or move to an unblocked task.

A retry limit is not permission to abandon the feature permanently. Keep its blocker visible and revisit it when its dependency changes.

## Continue useful work

Do not stop the entire project merely because one integration requires a human login, API key or funded test wallet.

Continue safe work on other integrations, test coverage, the frontend, business logic, documentation or production infrastructure.

Do not bypass security checks, CAPTCHA, account verification or eligibility restrictions to remove a blocker.

## Session continuity

No agent should claim that work will continue in the background if the execution session has ended.

When context or tooling limits interrupt execution, save the current checkpoint and provide a precise resume instruction.

Every new session must resume from the latest verified checkpoint rather than restarting the complete audit.

---

# 2. NON-NEGOTIABLE SAFETY AND REPOSITORY RULES

1. Work only on `hackathon-mania`.
2. Never modify `main`.
3. Never reset, force-push, rebase published history or delete user work without authorization.
4. Check the working tree before editing.
5. Preserve existing commerce and PayPal functionality.
6. Verify current official documentation before implementing integrations.
7. Never invent APIs, RPC endpoints, contract addresses, SDK capabilities or transaction hashes.
8. Never invent customers, usage metrics, revenue or adoption.
9. Never label mocked tests as real integration evidence.
10. Never mark an unpaid request as a paid transaction.
11. Never mark an unconfirmed transfer as settled.
12. Never bypass buyer approval.
13. Never expose private keys, wallet seeds, credentials or customer data.
14. Never deploy to mainnet or enable live financial operations without explicit permission.
15. Never create accounts, incur paid charges or spend user-controlled funds without proper authorization.
16. Respect each competition's development-window and reuse rules.
17. Keep payment execution separate from LLM decisions.
18. Keep merchant catalog data authoritative.
19. Use reversible, incremental migrations.
20. Maintain accurate source-linked evidence.
21. Never modify tests to conceal a defect.
22. Never fabricate a successful screenshot.
23. Never suppress security errors merely to pass a demo.
24. Never submit an incomplete project as though it met verified requirements.
25. Do not delete historical release evidence.

Use testnets and sandbox infrastructure wherever the competition allows.

---

# 3. INITIAL WORKSPACE RECOVERY

Start with:

```bash
pwd
git remote -v
git status --short --branch
git branch --show-current
git fetch origin
git rev-parse HEAD
git rev-parse origin/hackathon-mania
git log -10 --oneline
git diff --stat
git diff --cached --stat
```

Confirm the remote repository is actually:

`https://github.com/RafalW3bCraft/DealPilotAI`

One prior `STATUS.md` entry references `AmazonAffiliatedBot`, which is inconsistent with the intended repository. Investigate and correct this documentation error without changing the configured remote blindly.

The remote `hackathon-mania` branch already exists.

If the working tree is dirty, preserve all existing changes and understand their origin.

If the branch is behind the remote, integrate changes safely without discarding local work.

Do not treat the previously verified commit as necessarily current.

## Inspect existing implementation

Read:

```text
README.md
docs/ARCHITECTURE.md
docs/release/RELEASE_GATE_MATRIX.md
docs/release/INTEGRATION_EVIDENCE.md
docs/release/AUDIT.md
docs/hackathon-mania/STATUS.md
docs/hackathon-mania/ELIGIBILITY_MATRIX.md
docs/hackathon-mania/IMPLEMENTATION_LEDGER.md
docs/hackathon-mania/TEST_EVIDENCE.md
docs/hackathon-mania/PRODUCTION_AUDIT.md
docs/hackathon-mania/DECISIONS.md
docs/hackathon-mania/TELEGRAPH_INTEGRATION.md
```

Inspect the real application modules:

```text
ai/
commerce/
paypal_checkout/
integrations/
web/
web_dashboard_clean.py
templates/
static/
config.py
migrations/
scripts/
tests/
.github/workflows/
```

Read actual code and tests, not just folder names or README summaries.

Establish what is present, running, mocked, incomplete and blocked.

---

# 4. ECC SETUP AND ENGINEERING WORKFLOW

Use the official ECC project:

https://github.com/affaan-m/ECC

Verify the latest official Codex instructions.

Check existing `.codex/` configuration and any previously installed ECC agents or skills.

Do not reinstall or overwrite a valid configuration unnecessarily.

The official Codex installation target currently documents:

```bash
./install.sh --profile minimal --target codex
```

Confirm the installer's destination behavior before running it.

Make the DealPilotAI project the intended destination.

Do not accidentally install the project's codex configuration into a separate ECC checkout.

Use a minimal, project-local configuration.

Prefer relevant existing ECC capabilities, including:

- Production audit.
- Architecture analysis.
- Python engineering.
- Test-driven development.
- Verification loop.
- Security review.
- Build-error investigation.
- Code review.
- Context management.
- Documentation review.

Discover the actual names available in the installed ECC checkout.

Do not invoke imaginary commands or agent names.

## Review independence

For a consequential financial or authorization change, use an independent review pass that checks:

- Whether implementation matches requirements.
- Whether tests exercise meaningful behavior.
- Whether negative cases are covered.
- Whether existing payment invariants remain intact.
- Whether secrets are handled correctly.
- Whether external evidence supports claimed completion.

Fix material findings before marking the task complete.

## Context discipline

Keep a small authoritative task state.

Read only relevant files for the active implementation step.

Do not repeatedly load the entire repository into every prompt.

Persist architectural decisions and checkpoints in files.

Use context compaction only after preserving the current execution state.

---

# 5. OFFICIAL REQUIREMENTS VERIFICATION

Before building an integration, verify its current official rules and technical documentation.

Maintain a source-linked registry with:

```text
competition
official_url
specific_event
registration_status
eligibility
track
mandatory_sdk
mandatory_network
mandatory_runtime_behavior
development_window
reuse_policy
demo_requirement
repository_requirement
deadline_utc
submission_destination
external_dependencies
status
last_verified_at
```

Do not confuse an event's registration deadline with its final submission deadline.

Do not confuse a regional sponsorship program with an actual regional participant competition.

Do not reuse rules from older hackathon rounds.

## Known reference links

### Telegraph

https://hackathon.telegraphprotocol.com/rules

https://docs.telegraphprotocol.com/

### QDay

https://qday.io/builder-challenge

https://dorahacks.io/hackathon/qday/detail

### Cortensor

https://docs-v2.cortensor.network/ecosystem/hackathon-5/

### CoinMarketCap

https://coinmarketcap.com/api/resources/api-hackathon-2026-11/

### Terminal 3

https://dorahacks.io/hackathon/t3-build-scale-grant/detail

https://terminal3.io/products/agent-developer-kit

### Reactive

https://blog.reactive.network/reactive-omni-buildathon-thirty-days-to-find-out-what-one-second-buys/

### BCH

https://bchblaze.com/

https://dorahacks.io/hackathon/bchblaze2026/detail

### AlgoBharat

https://algorand.co/algobharat/hackathon-sponsorship-program

https://algorand.co/hackathons

## Deadline planning baseline

Reverify before scheduling or submitting:

| Competition | Reference cutoff |
|---|---|
| BCH BLAZE | 2026-11-22 14:00 UTC |
| Telegraph | 2026-12-01 23:59 UTC |
| Reactive Omni | 2026-12-05; confirm exact submission cutoff |
| CoinMarketCap Round 2 | 2026-12-09 23:59 UTC |
| QDay/Aevum | 2026-12-11 08:00 UTC |
| Cortensor | Official technical documentation lists TBD |
| Terminal 3 | 2026-12-24; verify exact cutoff |
| AlgoBharat | Requires a named qualifying regional event |

Immediately identify tasks at risk of missing their deadline.

Do not defer a nearly complete urgent integration for an unrelated, large architectural rewrite.

---

# 6. REALISTIC BASELINE ACCEPTANCE

The prior published status reported:

```text
Telegraph:
  Genuine unpaid HTTP 402 observed.
  No completed intelligence purchase.

QDay:
  Aevum chain identified.
  No completed tUSD8 transfer.

Cortensor:
  OpenMinion SDK echo execution.
  No genuine model-backed run.

CoinMarketCap:
  API client implemented.
  No authenticated live response.

Terminal 3:
  Local policy implemented.
  No real ADK session.

Reactive:
  Contract/source scaffolding and simulated loop.
  No deployed end-to-end transaction.

BCH:
  Chain observer.
  No completed BCH payment.

AlgoBharat:
  No qualifying regional event identified.
  No x402 implementation.
```

These are historical findings, not immutable facts.

Inspect the latest code and rerun tests before updating their status.

The previously recorded local result was:

```text
287 passed
8 skipped
Approximately 81% coverage
Browser E2E excluded
```

Reproduce the result under an explicitly documented environment.

Do not treat the historical result as proof that the current checkout passes.

---

# 7. FULL CODEBASE BASELINE AUDIT

## 7.1 Runtime and architecture

Determine:

1. The actual Flask entrypoint.
2. Production and offline execution profiles.
3. Active AI providers.
4. Catalog source of truth.
5. Shopping and recommendation flow.
6. Cart and quote lifecycle.
7. Order and payment state machine.
8. Durable storage configuration.
9. Merchant authentication.
10. Webhook handling.
11. Retry and recovery behavior.
12. Existing integration interfaces.
13. Legacy Telegram and affiliate functionality.
14. Background workers.
15. Deployment infrastructure.
16. Frontend architecture.
17. Security boundaries.
18. Current tests and CI coverage.

## 7.2 Baseline verification

Install pinned dependencies using a supported Python version.

The repository's CI uses Python 3.14, while some historical local tests used Python 3.13.

Verify compatibility and document differences.

Run:

```bash
python -m compileall -q ai commerce paypal_checkout web core scripts tests integrations
python -m pip check
python -m ruff check .
python -m pytest -q
python -m pytest \
  --cov=ai \
  --cov=commerce \
  --cov=paypal_checkout \
  --cov=web \
  --cov=integrations \
  --cov-report=term-missing
python -m pip_audit -r requirements.lock
```

Use the existing Playwright setup for browser tests.

Install the supported browser binary if the environment permits.

Run PostgreSQL tests only against an explicitly identified disposable test database.

Never execute a destructive test against production data.

## 7.3 Investigate existing payment blockers

The prior release report identifies:

- Buyer-approved PayPal capture not verified.
- Genuine signed webhook delivery not verified.
- Full-process restart persistence not verified.
- Final-candidate CI not independently verified.
- Historical credential revocation requiring confirmation.
- Missing production inventory reservation.
- Missing refund and fulfillment operations.
- Incomplete operational merchant authentication.

Revalidate and address these without claiming live-payment readiness prematurely.

## 7.4 Baseline report

Produce:

`docs/hackathon-mania/BASELINE_2026.md`

Include source paths, verified Git SHA, tests, actual failures, major risks and priority fixes.

---

# 8. IMPLEMENTATION ARCHITECTURE

Preserve the existing Flask and Python system unless a specific change has demonstrated benefits.

Do not migrate to an entirely new frontend or backend stack solely for appearance.

Keep existing working behavior stable.

## Core boundaries

### AI layer

Owns:

- Intent understanding.
- Catalog relevance.
- Recommendations.
- External intelligence interpretation.
- Bounded agent workflows.
- Structured reasoning results.

Does not own:

- Merchant prices.
- Authoritative stock.
- Fund transfers.
- Payment capture.
- Final settlement state.
- Privilege grants.

### Commerce layer

Owns:

- Products.
- Merchant data.
- Quotes.
- Currency and Decimal arithmetic.
- Stock reservations.
- Orders.
- Payment authority.
- Business policies.

### Integration layer

Owns:

- Sponsor SDK clients.
- Protocol-specific request handling.
- Receipt and transaction verification.
- Network configuration.
- Provider-specific errors.

### Operations layer

Owns:

- Deployment.
- Workers.
- Security configuration.
- Logs.
- Monitoring.
- Backups.
- Recovery.

## Extension strategy

Use existing modules wherever suitable.

New integrations should generally live under:

```text
integrations/
  telegraph/
  aevum/
  cortensor/
  coinmarketcap/
  terminal3/
  reactive/
  bch/
  algorand/
```

Avoid creating empty scaffolding directories or speculative abstraction layers.

Implement shared interfaces only when multiple actual integrations need them.

## Central financial invariants

Every payment path must enforce:

- Authorized buyer or delegated principal.
- Known merchant recipient.
- Valid currency or token.
- Correct network.
- Immutable authorized quote.
- Exact amount and precision.
- Persistent idempotency key.
- Authoritative transaction verification.
- Safe retry behavior.
- Duplicate prevention.
- Correct payment state transition.
- Audit trail.
- Recovery after an interrupted process.

A blockchain transaction hash provided by a browser is not sufficient proof of payment.

An LLM-generated payment instruction is not authorization.

---

# 9. TRACK 1 — TELEGRAPH PROTOCOL

## Required outcome

Build a genuine Telegraph-powered commerce intelligence agent under:

**Track:** Apps & Agents  
**Preferred mission:** Consumer Automation

Research the actual mission and supported Intent catalog before finalizing the workflow.

The current code has discovery, spending policy, an unpaid HTTP 402 response and partial purchasing logic.

Complete the real transaction path.

## Required implementation

1. Verify current Telegraph Engine API.
2. Discover supported providers and Intents.
3. Choose an Intent that genuinely supports the proposed commerce task.
4. Validate request parameters.
5. Determine actual price.
6. Apply a maximum intelligence-spend policy.
7. Require prior user authorization or a valid bounded delegation.
8. Produce the provider's actual payment requirement.
9. Use the officially supported x402 signing/payment flow.
10. Execute a real supported testnet machine-to-machine purchase.
11. Receive the actual intelligence response.
12. Validate provider output and provenance.
13. Record receipt, request ID, amount, asset and network.
14. Apply the intelligence to a meaningful commerce decision.
15. Persist the outcome.
16. Support safe repeat requests and retries.
17. Present transparent evidence in the UI.

## Important product-design requirement

Do not assume that converting a USD cart total using a cryptocurrency price is by itself sufficient to demonstrate Consumer Automation.

Evaluate whether the actual purchased intelligence materially improves a buying decision.

If the currently available `CRYPTO_PRICE_USD` Intent is insufficient for the chosen mission, find another genuinely supported Intent or choose a mission the implementation can legitimately complete.

Never fabricate product-stock evidence.

## Required test scenarios

- Successful discovery.
- Provider unavailable.
- Unsupported Intent.
- Spending limit exceeded.
- Unauthorized purchase rejected.
- Incorrect payment challenge rejected.
- Expired challenge.
- Wrong asset or network.
- Missing signature.
- Correct signed payment.
- Provider timeout.
- Ambiguous settlement.
- Duplicate retry.
- Malformed intelligence.
- Unsupported provenance.
- Receipt persistence after restart.
- Meaningful agent output.
- New request reproducibility.

## Completion evidence

A genuine Telegraph request and paid response are mandatory.

HTTP 402 alone is not completion.

Record the real provider identifier, response, receipt and supported payment/accounting evidence.

Use a sanitized, reproducible verification script.

## Submission

Official submission destination:

https://hackathon.telegraphprotocol.com/

Prepare:

- Apps & Agents registration details.
- Selected mission.
- Supported Intents.
- Working application.
- Actual purchase evidence.
- Spending and permission controls.
- 2–5 minute demo.
- Reproduction instructions.
- Commercial summary.
- GitHub bounties-repository star requirement.
- Prior-code disclosure.

**Do not mark Telegraph complete until a genuine paid purchase and useful task result are independently verifiable.**

---

# 10. TRACK 2 — QDAY / AEVUM

## Required outcome

Build a genuinely functioning stablecoin merchant-invoicing workflow.

**Track:** Invoice Payments  
**Network:** Aevum Testnet  
**Chain ID:** 44005  
**Test asset:** tUSD8, subject to fresh official address verification.

The official challenge requires core qualifying work created during November 16–December 11, 2026.

Document the development-period contributions.

## Correct the old faucet assumption

The current official QDay FAQ states that test tokens can be obtained without holding ETH or stablecoins.

The earlier repository report claimed otherwise.

Recheck the current official faucet.

Do not bypass CAPTCHA, login, rate limits or wallet protections.

If a genuine operator step is required, document it precisely.

## Required workflow

1. Merchant creates invoice.
2. System validates buyer, merchant and total.
3. Invoice is persisted.
4. Buyer connects an approved wallet.
5. Wallet confirms Aevum Testnet.
6. Application generates the correct tUSD8 payment request.
7. Buyer approves the transfer.
8. Transaction is broadcast.
9. Server independently retrieves receipt and logs.
10. Verify actual tUSD8 token contract.
11. Verify sender and intended recipient where applicable.
12. Verify exact amount and token decimals.
13. Confirm sufficient chain finality.
14. Mark invoice paid exactly once.
15. Generate a verifiable invoice receipt.
16. Show payment in the merchant dashboard.
17. Reconcile after restart.

## Tests

- Wrong chain.
- Wrong token.
- Wrong recipient.
- Wrong amount.
- Transaction revert.
- Pending receipt.
- Duplicate hash.
- Hash reused across invoices.
- Underpayment.
- Overpayment.
- Wallet rejection.
- Transaction timeout.
- Chain reorganization considerations.
- Concurrent processing.
- Reconciliation after restart.
- Replay attempts.

Use integer token units for token accounting.

## Completion evidence

Require an actual tUSD8 payment on Aevum Testnet and authoritative receipt verification.

Do not submit an RPC connectivity test as a completed payment application.

## Submission package

Include:

- Public source.
- New-code disclosure.
- Architecture.
- Working demo or reproducible Docker setup.
- Real testnet transaction.
- Invoice-to-payment walkthrough.
- Security controls.
- Reproduction instructions.
- Required license notices.
- Clear technical documentation.

---

# 11. TRACK 3 — CORTENSOR HACKATHON #5

## Required outcome

Build a real model-backed shopping or procurement agent using OpenMinion.

**Mandatory:** Meaningful OpenMinion 0.1 Python SDK execution.

An echo-provider response does not qualify as a real model-backed agent run.

## Required workflow

1. Initialize the officially supported OpenMinion runtime.
2. Configure a real compatible model provider.
3. Register safe read-only catalog tools.
4. Accept a realistic shopping request.
5. Invoke the model.
6. Select tools according to the task.
7. Retrieve catalog results.
8. Validate structured outputs.
9. Recommend valid merchant-owned products.
10. Enforce policy and budget.
11. Produce a repeatable answer.
12. Record SDK diagnostics and test evidence.

Keep commercial price authority in the application.

## SDK feature exercise

Use relevant OpenMinion capabilities such as:

- Agent execution.
- Tools.
- Sessions.
- Permissions.
- Memory if genuinely useful.
- Tasks.
- Diagnostics.

Do not add memory, delegation or multiple agents solely to produce a more impressive feature list.

## Required tests

- Tool registration.
- Invalid SKU.
- Model timeout.
- Incorrect tool arguments.
- Unauthorized tool call.
- Prompt injection.
- Model response parsing.
- Session state.
- Budget validation.
- Provider failure.
- Deterministic catalog fallback.
- Real model-backed end-to-end scenario.

## Official submission expectations

Prepare:

- Public project repository.
- Documented SDK workflow.
- Working example.
- 1–5 minute video.
- Building Blocks Tested report.
- What We Learned report.
- Reproducible defects and feedback.
- Pull request to the official Hackathon #5 submission repository when announced.

Do not invent the PR destination.

Verify the official deadline before scheduling.

---

# 12. TRACK 4 — COINMARKETCAP ROUND 2

## Required outcome

Implement a functioning, genuinely useful crypto-market intelligence tool inside DealPilotAI.

**Track:** AI Agents and Automation.

## Required integration

1. Register for the correct November 2026 campaign.
2. Use the participant's authorized CoinMarketCap API key.
3. Verify supported API endpoints and plan entitlements.
4. Retrieve actual market data.
5. Validate timestamps and currency.
6. Apply precise Decimal-based data handling.
7. Cache within the API terms.
8. Handle rate limits.
9. Handle invalid symbols.
10. Handle stale quotes.
11. Support retry/backoff.
12. Display source attribution.
13. Feed verified information to the AI agent.
14. Explain exactly how the information improves the user workflow.

Suggested feature:

**DealPilot Market-Aware Commerce Advisor**

This could explain how external cryptocurrency-market data informs a buyer's asset-denominated budget or purchase comparison.

The API's market price is not automatically an executable settlement rate.

Do not modify authoritative merchant prices based on AI speculation.

## Required tests

- Missing key.
- Invalid key.
- Rate limiting.
- Provider outage.
- Invalid asset.
- Unsupported response schema.
- Missing price.
- Stale price.
- Unexpected currency.
- Caching behavior.
- Privacy and secret handling.
- Real authenticated API call.

## Official submission requirements

Prepare:

- Public GitHub repository.
- Functional demo or recording.
- One selected track.
- Exact API endpoints used.
- Evidence of a real API request and response.
- Product usefulness explanation.
- API feedback.
- Required X post with `#BuildwithCMC`.

The X post must link to the actual submission and demo, so finish it only after the corresponding public links exist.

Do not publish social content without operator approval.

---

# 13. TRACK 5 — TERMINAL 3

## Required outcome

Build a genuine trusted procurement agent using the actual Terminal 3 Developer Platform.

**Program:** Build+Scale Agent Micro Grant.

The current local permission-checking code is not a Terminal 3 integration.

## Required investigation

Verify the currently supported:

- Agent Developer Kit.
- Authentication.
- Agent identity.
- DID lifecycle.
- Member or organization permissions.
- Delegation.
- Sensitive-data access.
- Sandbox credits.
- SDK methods.
- Usage reporting.
- Real-adoption metrics.

Do not invent SDK calls.

## Functional workflow

1. Merchant configures a procurement policy.
2. A principal or agent authenticates through supported Terminal 3 infrastructure.
3. A real identity or DID is obtained.
4. An action is requested.
5. Terminal 3 evaluates its supported identity or delegation mechanism.
6. DealPilotAI evaluates its independent commercial policy.
7. Unauthorized access is denied.
8. Authorized read-only or bounded actions execute.
9. The decision and actual SDK evidence are recorded.
10. The merchant can inspect the audit trail.

Payments still require the appropriate commercial approval.

## Required tests

- No identity.
- Invalid session.
- Revoked permission.
- Expired delegation.
- Wrong organization.
- Unauthorized action.
- Allowed action.
- SDK unavailable.
- Duplicate request.
- Cross-tenant access attempt.
- Sensitive information redaction.
- Real SDK call.

## Adoption requirements

This grant emphasizes real use and adoption.

Measure only real, permissioned usage.

Where required, record:

- Actual unique DIDs.
- Real SDK credit consumption.
- Legitimate user sessions.
- Relevant engagement.
- Authenticated adoption evidence.

Never fabricate customers, DIDs, usage, impressions or account activity.

If SDK access is blocked, complete local policy and testing while maintaining an explicit external blocker.

A successful local allow/deny test is not enough to complete this track.

---

# 14. TRACK 6 — REACTIVE OMNI

## Required outcome

Build a real event-driven commerce automation system that uses Reactive Network.

**Preferred track:** Reactive Meets AI.

The existing source and in-memory simulation must be upgraded into genuine deployed behavior.

## Mandatory runtime behavior

1. Emit a genuine origin-chain event.
2. Observe the event through the supported Reactive architecture.
3. Execute a deployed reactive contract.
4. Trigger the destination callback.
5. Verify actual on-chain transaction evidence.
6. Correlate the transaction chain.
7. Integrate the AI model into the running workflow.
8. Produce a useful commerce-related result.
9. Record the complete event-to-callback lifecycle.

AI must participate in the functioning application, not merely in code generation.

A simulated loop is not sufficient.

## Technical research

Use the current Omni fork documentation.

Verify:

- Current Solidity compiler.
- Reactive contract interface.
- Event subscription.
- Callback API.
- Supported networks.
- Lasna configuration.
- Origin and destination chain requirements.
- Contract deployment tooling.
- Testnet token availability.
- Gas limits.
- Deployment evidence.

Existing older Reactive interfaces may be incompatible with the Omni fork.

Do not assume an old example compiles against the latest version.

## Suggested product

**DealPilot Reactive Commerce Watcher**

A commerce-related event triggers a Reactive callback that signals the application, after which the authorized AI workflow provides a bounded, auditable recommendation or operational response.

Keep unauthorized payments and fulfillment actions outside the automatic callback.

## Tests

- Correct origin event.
- Unsupported origin.
- Incorrect contract.
- Invalid callback sender.
- Duplicate callback.
- Reordered events.
- Contract revert.
- Callback failure.
- Gas exhaustion.
- AI timeout.
- AI output validation.
- Incorrect correlation.
- Event replay.
- Restart recovery.
- End-to-end transaction verification.

## Required evidence

Record:

- Origin-chain transaction hash.
- Reactive transaction hash where available.
- Destination callback transaction hash.
- Deployed contract addresses.
- Network IDs.
- Transaction timestamps.
- Correct application result.

Submission requires public code, deployment addresses, an actual full transaction loop and a demo video under three minutes.

Do not mark completion until this evidence exists.

---

# 15. TRACK 7 — BCH BLAZE

## Priority

The current published deadline is November 22, 2026, at 14:00 UTC.

Investigate this workstream immediately.

The repository states that participation was confirmed, but verify the actual registration and bounty eligibility.

## Required outcome

Create a functioning Bitcoin Cash commerce feature appropriate to an officially supported track or bounty.

The current chain observer is insufficient.

## Technical research

Verify the applicable current requirements and tools:

- BCH network or Chipnet.
- CashScript.
- Mainnet.cash.
- Libauth.
- Wallet-connect technologies actually supported.
- CashTokens where relevant.
- Event-specific sponsor requirements.
- Transaction verification.
- Allowed testnet or mainnet evidence.
- Merchant payment conventions.
- Required demo and submission process.

Do not infer that every BCH sponsor SDK is mandatory.

Choose the smallest legitimate, complete BCH commerce workflow.

## Suggested feature

**DealPilot BCH Merchant Checkout**

Workflow:

1. Shopper selects catalog products.
2. Server creates an immutable quote.
3. Application creates a supported BCH payment request.
4. User approves payment in a compatible wallet.
5. Application observes the genuine network transaction.
6. Server verifies recipient and amount.
7. Server applies a clear confirmation policy.
8. Invoice transitions to its correct state.
9. Merchant dashboard displays verified evidence.
10. Reconciliation survives process restart.

## Mandatory financial safeguards

- No private-key collection.
- No arbitrary wallet signing.
- No fabricated payment states.
- No blind trust in browser-submitted hashes.
- No duplicate fulfillment.
- No uncontrolled exchange-rate assumption.
- No irreversible mainnet transfers without explicit user approval.

## Tests

- Incorrect network.
- Wrong recipient.
- Wrong amount.
- Duplicate transaction.
- Unsupported asset.
- Fee calculation.
- Insufficient funds.
- Invalid wallet response.
- Unconfirmed transaction.
- Conflicting transaction.
- Network timeout.
- Restart recovery.
- Payment replay.

## Deadline handling

If a qualifying, tested implementation cannot be completed before the cutoff, explicitly report that rather than fabricating an entry.

Do not submit a read-only chain observer as a working checkout.

---

# 16. TRACK 8 — ALGOBHARAT / ALGORAND X402

## First resolve eligibility

The referenced regional sponsorship program is not necessarily a directly enterable event for builders.

Identify:

- Specific regional organizer.
- City or online event.
- Participation eligibility.
- Event dates.
- Actual x402 track requirements.
- Mandatory network.
- Supported facilitator.
- Required proof.
- Submission destination.

Do not confuse the closed Global x402 Challenge with an active regional participant event.

## Engineering objective

Subject to a legitimate qualifying use case, implement:

**DealPilot Algorand x402 Commerce Intelligence API**

## Required workflow

1. Client requests an intelligence endpoint.
2. Server constructs the officially specified x402 payment requirement.
3. Client receives the payment challenge.
4. Client uses the supported Algorand payment implementation.
5. The transaction is authorized.
6. The correct facilitator or verification mechanism validates payment.
7. Server verifies network, asset, amount and recipient.
8. The protected intelligence result is released.
9. Payment is correlated with the API request.
10. Replay is prevented.
11. The transaction and response can be audited.

Do not invent a custom HTTP header and call it x402.

Use the official, event-applicable protocol.

Verify TestNet versus MainNet requirements separately.

## Required tests

- No payment.
- Invalid payment.
- Wrong network.
- Wrong recipient.
- Wrong asset.
- Incorrect amount.
- Expired payment.
- Replayed proof.
- Timeout.
- Facilitator failure.
- Payment verified but response interrupted.
- Idempotent request replay.
- Genuine network payment where authorized.

## Eligibility policy

Even if the reusable Algorand x402 implementation works, do not label it an eligible competition submission without a verified qualifying event.

Keep both facts separate:

- Technical implementation status.
- Hackathon eligibility status.

---

# 17. FINISH EXISTING PAYPAL AND CORE COMMERCE

Do not let sponsor development leave DealPilotAI's existing payment system unfinished.

## PayPal release verification

Complete supported sandbox verification for:

1. OAuth.
2. Quote creation.
3. Order creation.
4. Buyer approval.
5. Completed capture.
6. Amount and currency verification.
7. Persistent receipt.
8. Full-process restart.
9. Genuine signed webhook.
10. Webhook replay.
11. Ambiguous network recovery.
12. Duplicate capture prevention.
13. Merchant inspection.

Human approval must come from a genuine authorized sandbox buyer.

Do not automate a buyer's consent through hidden credentials.

Do not claim a receipt exists when only the order was created.

## Commerce integrity

Preserve and expand:

- Server-owned catalog prices.
- Quote expiration.
- Product versioning.
- Decimal calculations.
- Checkout ownership.
- Idempotent order creation.
- Authorized state transitions.
- Durable receipt storage.
- Safe error disclosure.

## Inventory

Implement authoritative inventory reservations.

Require:

- Atomic stock reservations.
- Concurrent checkout protection.
- Reservation expiration.
- Stock release after safe reconciliation.
- Merchant stock adjustments.
- Audit history.
- Overselling prevention.
- Crash recovery.

Do not make reservations permanent merely because a buyer opens a checkout page.

## Fulfillment and refunds

Create a clear operational order lifecycle.

Add supported refund workflows where the payment provider permits them.

Keep payment state independent from fulfillment state.

Avoid automatic shipment claims.

---

# 18. BUILD THE BUSINESS-READY PLATFORM

This workstream must not compromise urgent hackathon delivery.

Implement as a sequence of validated, merchant-useful capabilities.

## Merchant authentication

Replace or supplement simplistic production dashboard-token access with a properly scoped authentication system.

Require:

- Secure login.
- Password hashing or supported identity provider.
- Session expiration.
- CSRF protection.
- Logout and revocation.
- Appropriate administrative permissions.
- Rate limiting.
- Security logging.
- Recovery procedures.

## Merchant organizations

Support:

- Merchant account.
- Organization identity.
- Tenant ownership.
- Role-based access.
- Product management.
- Inventory management.
- Order access.
- Payment configuration.
- Basic reporting.

Test cross-tenant isolation.

## Merchant storefront

Improve:

- Homepage.
- Product grid.
- Search.
- Filtering.
- Product details.
- AI shopping assistant.
- Shopping cart.
- Checkout.
- Payment status.
- Order confirmation.
- Support and recovery states.

## Frontend quality

Require:

- Mobile-first responsive layouts.
- Clear typography.
- Consistent components.
- Accessible labels.
- Keyboard navigation.
- Focus states.
- Loading and empty states.
- Useful errors.
- No misleading payment confirmations.
- No unsupported inventory claims.
- No hidden approval steps.

Preserve the existing Flask/Jinja implementation unless a framework migration has a strong technical and business justification.

## SaaS foundation

Design:

- Merchant onboarding.
- Usage limits.
- AI quota accounting.
- Integration configuration.
- Merchant settings.
- Tenant isolation.
- Audit logs.
- Operational analytics.
- Subscription and billing abstractions.

Do not initiate a production subscription-charge flow without a genuine payment-provider agreement and operator authorization.

## Product strategy

Create a credible plan for:

**DealPilotAI — Governed AI Commerce for Merchants and Autonomous Buyers.**

Include:

- Target customers.
- Problems solved.
- Competitive alternatives.
- MVP scope.
- Business model.
- Operating costs.
- Unit economics.
- Pricing hypothesis.
- Merchant pilot design.
- Customer support requirements.
- Privacy and regulatory considerations.

Do not invent market validation.

---

# 19. FINANCIAL SECURITY AND THREAT MODEL

Treat the commerce domain as high-risk software.

Audit:

- Authentication.
- Authorization.
- Tenant isolation.
- Prompt injection.
- Tool-use permissions.
- Request forgery.
- Cross-site scripting.
- CSRF.
- SSRF.
- Payment manipulation.
- Transaction replay.
- Webhook spoofing.
- Untrusted provider response handling.
- Wallet security.
- Private-key handling.
- Smart-contract access control.
- Idempotency collisions.
- Race conditions.
- Inventory overselling.
- Sensitive logging.
- Dependency vulnerabilities.
- Supply-chain risks.
- Configuration leakage.

## Required negative tests

Test that an attacker cannot:

1. Change a quoted price in the browser.
2. Purchase an unauthorized SKU.
3. Pay using the wrong asset.
4. Claim someone else's order.
5. Read another merchant's data.
6. Trigger a duplicate capture.
7. Reuse a payment proof.
8. Substitute another merchant's recipient address.
9. Forge a webhook.
10. Turn a failed payment into a paid receipt.
11. Override the agent's spending limit.
12. Execute malicious instructions hidden in product data.
13. Request secret values through the AI assistant.
14. Use a test-mode bypass in production.
15. Access privileged routes using an untrusted session.

## Historical credentials

The repository previously identified a historical database credential requiring revocation confirmation.

Investigate its status without printing or testing the credential.

Leave the security gate open until the operator confirms rotation or revocation.

---

# 20. DATABASE AND MIGRATION READINESS

Review SQLAlchemy models and current migration behavior.

Implement:

- Versioned database migrations.
- Migration validation.
- Rollback or safe recovery strategy.
- PostgreSQL compatibility.
- Unique constraints.
- Foreign-key integrity.
- Transaction boundaries.
- Idempotent ledger operations.
- Durable events and receipt references.
- Backup/restore procedures.

Test:

- Fresh database.
- Existing database.
- Repeated migration.
- Concurrent startup.
- Process interruption.
- Migration failure.
- Backup restore.
- Transaction retry.

Do not replace existing production data with demo catalog fixtures.

Do not silently fall back to in-memory payment storage when durable storage initialization fails.

Fail closed for financially consequential operations.

---

# 21. RELIABILITY AND OBSERVABILITY

Implement appropriate:

- Structured logs.
- Request correlation IDs.
- Trace IDs where supported.
- API latency metrics.
- Error rates.
- Provider timeout metrics.
- Reconciliation backlog monitoring.
- Health endpoints.
- Readiness endpoints.
- Durable retry workers.
- Exponential backoff.
- Bounded retries.
- Dead-letter or manual-review behavior.
- Database connection management.
- Secret redaction.

Use the simplest infrastructure compatible with actual requirements.

Do not add Kubernetes, multiple services or message brokers merely to increase perceived production maturity.

---

# 22. FULL TEST AUTOMATION

## Required test layers

### Static verification

- Compilation.
- Lint.
- Type checks where supported.
- Dependency consistency.
- Lockfile audit.
- Secret scanning.
- Configuration validation.

### Unit tests

- AI recommendation.
- Catalog validation.
- Financial calculations.
- Quotes.
- Inventory.
- Authorization.
- Payment transitions.
- Sponsor protocol parsers.
- Retry policy.
- Receipt validation.

### Contract tests

- Provider request schemas.
- Payment challenges.
- Signed requests.
- Correct response validation.
- Smart-contract event and callback ABI.

### Integration tests

- PostgreSQL.
- Flask routes.
- Auth/session.
- PayPal sandbox adapters.
- Telegraph.
- QDay.
- OpenMinion.
- CoinMarketCap.
- Terminal 3.
- Reactive.
- BCH.
- Algorand x402.

### Browser E2E

Use Playwright for:

- Product browsing.
- AI shopping.
- Cart and quote.
- Buyer approval states.
- Checkout success when externally verified.
- Payment failure.
- Order recovery.
- Merchant dashboard.
- Sponsor intelligence UI.
- Mobile viewport.
- Keyboard interaction.
- Security regressions.

## Coverage target

Aim for at least 85% coverage of security-critical and financial decision modules.

Track branch coverage where possible.

Do not regard 85% or 100% line coverage as proof that the payment system is production-safe.

## Live tests

Separate live provider tests from deterministic CI tests.

Live tests must:

- Require explicit environment configuration.
- Use permitted sandbox or testnet infrastructure.
- Enforce spending caps.
- Avoid unrestricted retries.
- Produce sanitized evidence.
- Fail clearly when prerequisites are missing.

Never use a script that silently sends irreversible funds.

---

# 23. CI/CD AND RELEASE PROCESS

Review `.github/workflows/ci.yml`.

Ensure `hackathon-mania` is included in the appropriate build and pull-request test triggers.

Create a reliable verification pipeline with:

1. Pinned dependencies.
2. Python build validation.
3. Ruff.
4. Dependency audit.
5. Secret scan.
6. Unit tests.
7. PostgreSQL tests.
8. Integration contract tests.
9. Playwright tests.
10. Coverage report.
11. Artifact upload.
12. Sponsor smoke-test readiness checks.
13. Release-candidate summary.

Do not place private keys or production credentials in publicly executable workflows.

## Release candidate

For every release candidate record:

```text
release_id
git_sha
branch
timestamp
python_version
dependency_lock_hash
database_migration_version
enabled_features
environment
tests_passed
tests_failed
tests_skipped
security_findings
integration_evidence
deployment_target
known_blockers
```

Never describe an earlier commit's CI success as proof that the present commit passes.

---

# 24. PRODUCTION READINESS GATES

Use separate readiness levels.

## Level 1 — Local development ready

Requirements:

- Reproducible setup.
- Functional offline mode.
- Passing basic tests.
- No committed secrets.
- Working development environment.

## Level 2 — Hackathon demo ready

Requirements:

- Actual mandatory sponsor feature.
- Genuine external evidence.
- Reproducible demo.
- Failure cases tested.
- Public documentation.
- Event requirements met.

## Level 3 — Merchant pilot ready

Requirements:

- Secure merchant authentication.
- Tenant isolation.
- Reliable persistent orders.
- Managed inventory.
- Operational monitoring.
- Backup and restore.
- Customer support procedures.
- Sandbox or approved payment mode.
- Clear service limitations.

## Level 4 — Live-money production ready

Requirements:

- Approved live payment-provider configuration.
- Applicable financial and regulatory review.
- Verified settlement and reconciliation.
- Refund/dispute procedures.
- Inventory integrity.
- Security assessment.
- Incident response.
- Monitoring and alerting.
- Access control.
- Tested recovery.
- Approved deployment.
- Explicit operator authorization.

Do not declare Level 4 based solely on testnet payments or successful sandbox checkout.

---

# 25. EVIDENCE AND STATUS TRACKING

Maintain a machine-readable acceptance registry.

Suggested file:

`docs/hackathon-mania/ACCEPTANCE_MATRIX.json`

Each acceptance criterion should contain:

```json
{
  "id": "TELEGRAPH-PAID-001",
  "integration": "telegraph",
  "requirement": "Real authorized intelligence purchase",
  "source_url": "https://hackathon.telegraphprotocol.com/rules",
  "status": "BLOCKED",
  "implementation_files": [],
  "test_files": [],
  "test_command": "",
  "observed_result": "",
  "evidence_paths": [],
  "verified_commit": "",
  "blocker": "No completed signed purchase",
  "next_action": "Obtain permitted testnet assets and execute approved live integration test"
}
```

Use only these status values:

```text
NOT_STARTED
IMPLEMENTING
IMPLEMENTED_UNVERIFIED
TESTED_MOCK
TESTED_LIVE
VERIFIED_COMPLETE
BLOCKED
INELIGIBLE
NOT_APPLICABLE
```

Do not equate `TESTED_MOCK` with `TESTED_LIVE`.

Only use `VERIFIED_COMPLETE` when every applicable requirement has evidence.

## Completion metrics

Report:

- Number of applicable criteria.
- Number verified.
- Number blocked.
- Number failed.
- Number excluded as ineligible.
- Percentage of applicable verified criteria.

Do not convert an excluded hackathon into an artificially completed submission.

A useful progress score must be supported by independently inspectable evidence.

---

# 26. PRIORITIZATION AND PARALLEL EXECUTION

Prioritize the next task using:

- Deadline urgency.
- Eligibility.
- Required sponsor integration.
- Current implementation maturity.
- External dependency risk.
- Expected engineering effort.
- Reusable improvements.
- Commercial value.

## Immediate priority

1. Revalidate BCH participation and technical feasibility because the deadline is imminent.
2. Finish Telegraph's genuine paid intelligence purchase.
3. Fix major existing financial or security failures.
4. Complete CoinMarketCap's authenticated real API integration.
5. Complete QDay's true testnet invoice payment.
6. Finish Cortensor's model-backed workflow.
7. Compile and deploy Reactive's required transaction loop.
8. Complete Terminal 3 SDK functionality and real-user evaluation.
9. Investigate and implement Algorand x402 under an eligible competition.
10. Continue commercial production-readiness milestones.

Adjust this order if new verified rules or blockers justify it.

## Parallel tasks

Parallelize independent work such as:

- Documentation research.
- Frontend accessibility.
- CoinMarketCap API integration.
- Cortensor SDK tests.
- QDay contract testing.
- Security review.

Coordinate all changes to:

- Payment state machines.
- Database schemas.
- Shared configuration.
- Merchant permissions.
- Inventory logic.
- Webhook processing.

Do not allow several agents to modify the same financially critical files concurrently without coordination.

---

# 27. HACKATHON SUBMISSION FACTORY

For every eligible, completed integration, create:

```text
docs/hackathon-mania/submissions/
  telegraph/
  qday/
  cortensor/
  coinmarketcap/
  terminal3/
  reactive/
  bch/
  algobharat/
```

Create only relevant working directories.

Each active submission should contain:

```text
RULES.md
ELIGIBILITY.md
TRACK_REQUIREMENTS.md
IMPLEMENTATION.md
ARCHITECTURE.md
NEW_WORK.md
TEST_REPORT.md
LIVE_EVIDENCE.md
SECURITY_NOTES.md
DEMO_SCRIPT.md
SUBMISSION_DRAFT.md
SUBMISSION_CHECKLIST.md
```

## Submission gate

An event may be marked `READY_TO_SUBMIT` only when:

- Eligibility is confirmed.
- Required development occurred in the allowed window.
- Core functionality works.
- Real sponsor evidence is available.
- The demonstration is reproducible.
- The repository is accessible to judges.
- Documentation matches current code.
- Required artifacts exist.
- All event-specific requirements have been checked.
- No blocking claim is unverified.

## Actual submission

Prepare the complete submission package and exact destination.

Complete permitted nonfinancial preparation and validation automatically.

Do not falsely claim submission to a website.

If the user must log in, star a repository, approve a public post, sign a transaction, submit a form or publish a video, provide a concise operator-action checklist.

After the operator confirms completion, store the genuine submission URL and confirmation.

---

# 28. REPRODUCIBLE SETUP AND FINAL DOCUMENTATION

Documentation is not an afterthought.

After implementation, build documentation from the actual tested commands.

## Required files

At minimum:

```text
README.md
docs/ARCHITECTURE.md
docs/SETUP.md
docs/CONFIGURATION.md
docs/ENVIRONMENTS.md
docs/TESTING.md
docs/DEPLOYMENT.md
docs/OPERATIONS.md
docs/SECURITY.md
docs/MERCHANT_GUIDE.md
docs/AGENT_GUIDE.md
docs/API_REFERENCE.md
docs/DATABASE_MIGRATIONS.md
docs/BACKUP_RESTORE.md
docs/PAYMENT_RECONCILIATION.md
docs/HACKATHON_SUBMISSIONS.md
docs/PRODUCTION_READINESS.md
```

Only create files that contain real, useful instructions.

## Setup requirements

Document a reproducible path for:

1. Clone repository.
2. Check out `hackathon-mania`.
3. Create Python environment.
4. Install pinned dependencies.
5. Configure `.env`.
6. Initialize database.
7. Start application.
8. Start optional background workers.
9. Verify health.
10. Open storefront.
11. Test AI recommendations.
12. Test the cart.
13. Test sandbox payment configuration.
14. Run sponsor integration tests.
15. Run full automated tests.
16. Run browser tests.
17. Generate verification evidence.
18. Build container or deployment artifact.
19. Start staging.
20. Verify release candidate.

## Required integration documentation

For each sponsor:

- Official documentation references.
- Compatible SDK version.
- Configuration variables.
- Supported network.
- Authentication.
- Wallet or account prerequisites.
- Funding instructions where permitted.
- Reproduction commands.
- Expected results.
- Failure examples.
- Receipt or response evidence.
- Known limitations.
- Submission steps.

Do not put real secrets or sensitive test-wallet material in public documents.

## Fresh-install reproduction

The release is not reproducible until the setup has been tested from a clean environment.

Run an independent clean install or containerized setup.

Correct every undocumented dependency revealed by that run.

---

# 29. FINAL SYSTEM VERIFICATION

Before the final engineering report:

1. Inspect Git status.
2. Confirm branch.
3. Verify no uncommitted required files remain.
4. Run full static verification.
5. Run the full test suite.
6. Run supported PostgreSQL integration tests.
7. Run browser E2E.
8. Run security scans.
9. Review secrets.
10. Verify live sponsor evidence.
11. Check migrations.
12. Test a fresh installation.
13. Test a restart.
14. Test a recovery scenario.
15. Confirm CI on the exact candidate commit.
16. Validate docs against the current code.
17. Review official hackathon requirements.
18. Confirm no simulated success is mislabeled.
19. Review deployment configuration.
20. Produce an independent final acceptance report.

If a requirement fails, return to the analysis/debug loop for that requirement.

Do not perform cosmetic edits to conceal a failing result.

Do not introduce a production shortcut simply because the deadline is close.

---

# 30. DURABLE PROGRESS FILES

Keep these synchronized:

```text
docs/hackathon-mania/STATUS.md
docs/hackathon-mania/DECISIONS.md
docs/hackathon-mania/ELIGIBILITY_MATRIX.md
docs/hackathon-mania/IMPLEMENTATION_LEDGER.md
docs/hackathon-mania/TEST_EVIDENCE.md
docs/hackathon-mania/ACCEPTANCE_MATRIX.json
docs/hackathon-mania/BLOCKERS.md
docs/hackathon-mania/RELEASE_CANDIDATE.md
docs/hackathon-mania/SUBMISSION_DASHBOARD.md
docs/hackathon-mania/PRODUCTION_GATES.md
```

Every significant checkpoint should include:

```text
Date/time:
Branch:
Commit:
Active requirement:
Implementation:
Files changed:
Tests:
Real integration evidence:
Security findings:
Remaining blocker:
Next executable task:
```

Update stale statuses and incorrect repository references.

Never write an unverified claim into the ledger.

---

# 31. STOP CONDITIONS AND EXTERNAL DEPENDENCIES

The engineering loop should continue through unblocked work.

It should not hang indefinitely or repeat failed operations without new evidence.

A task can be paused only when:

- Required human approval is missing.
- An authorized account or key is unavailable.
- A supported faucet requires operator interaction.
- The competition is ineligible or closed.
- The provider is unavailable and no safe workaround exists.
- A paid action is not authorized.
- Relevant tools or filesystem access are unavailable.
- Continuing would compromise security or existing user data.

Record the exact external dependency and its minimal resolution.

Then continue the next unblocked task.

Never mark a blocked item as complete simply to achieve 100%.

---

# 32. FINAL REQUIRED REPORT

Produce a final report containing the following sections.

## A. Repository state

```text
Repository:
Branch:
Final commit:
Working tree:
CI run:
Deployment:
```

## B. Eight-hackathon completion table

For every integration:

```text
Hackathon:
Chosen track:
Eligibility:
Official deadline:
Mandatory technology:
Code status:
Tests:
Real provider evidence:
Demo:
Submission package:
Submission status:
Blockers:
```

## C. Core commerce quality

Report:

- AI functionality.
- Catalog integrity.
- Quote integrity.
- PayPal status.
- Inventory.
- Authentication.
- Merchant operations.
- Frontend.
- Database.
- Monitoring.
- Security.

## D. Engineering tests

Include:

- Compilation.
- Lint.
- Type checks.
- Unit tests.
- Integration tests.
- Contract tests.
- E2E tests.
- Coverage.
- Security audits.
- Real provider test results.
- CI status.

Use exact command results.

## E. Business readiness

Report separate readiness for:

- Local development.
- Hackathon demos.
- Merchant pilot.
- Live-money production.

List the gates still blocking each level.

## F. Submission packages

Provide direct paths and actual links for every completed package.

Do not invent public demo URLs, video URLs or DoraHacks BUIDL identifiers.

## G. Production documentation

List the completed, verified setup and operations guides.

## H. Final blockers

Group blockers into:

- External account access.
- Human approvals.
- Wallet or testnet funding.
- Event eligibility.
- Unresolved engineering defects.
- Security review.
- Payment-operator requirements.
- Compliance and live deployment.

## I. Next executable actions

Rank remaining tasks by urgency, business value and technical risk.

---

# 33. FINAL EXECUTION COMMAND

You are now responsible for the implementation effort.

Do not respond with only an architecture diagram, research summary or proposed roadmap.

Begin executing the following sequence immediately:

```text
VERIFY GIT BRANCH
    ↓
PRESERVE CURRENT WORK
    ↓
LOAD STATUS AND EVIDENCE
    ↓
VERIFY ECC
    ↓
VERIFY OFFICIAL REQUIREMENTS
    ↓
RUN BASELINE TESTS
    ↓
IDENTIFY CRITICAL DEFECTS
    ↓
PRIORITIZE DEADLINE-CRITICAL WORK
    ↓
WRITE ACCEPTANCE TESTS
    ↓
IMPLEMENT
    ↓
BUILD
    ↓
RUN TESTS
    ↓
DEBUG
    ↓
FIX
    ↓
RETEST
    ↓
VERIFY REAL INTEGRATION
    ↓
INDEPENDENT REVIEW
    ↓
SAVE EVIDENCE
    ↓
UPDATE ACCEPTANCE MATRIX
    ↓
COMMIT CHECKPOINT
    ↓
CONTINUE NEXT TASK
```

Continue this cycle across all eight integrations and the core commerce platform.

Prioritize actual working sponsor requirements over large speculative refactors.

Do not stop simply because one task needs external credentials.

Do not confuse a compiled SDK example with a complete integration.

Do not confuse a mock payment with a verified transaction.

Do not confuse a green test suite with production financial authorization.

Do not confuse a ready submission package with an actually submitted entry.

Do not claim successful live-money production readiness without its release gates.

## Required first checkpoint

Before proceeding to large feature work, produce:

1. Exact current Git state.
2. ECC configuration state.
3. Current test results.
4. Revalidated eight-hackathon requirements matrix.
5. BCH deadline feasibility assessment.
6. Telegraph paid-path gap analysis.
7. QDay faucet correction.
8. Prioritized executable task queue.
9. Existing production release blockers.
10. First implemented and tested fix.

Then continue into working code and integration verification.

## Overall objective

Deliver the strongest possible verified implementation of every eligible selected hackathon requirement, while building DealPilotAI toward a secure, reproducible and commercially credible merchant platform.

**The only acceptable definition of complete is:**

**Implemented → Built → Tested → Debugged → Independently Reviewed → Verified with appropriate real evidence → Documented → Reproducible → Release-gated → Submission-ready.**

**START EXECUTION NOW ON `hackathon-mania`.**





LOOP: Continue DealPilotAI Hackathon Mania on the existing `hackathon-mania` branch.

Read `docs/hackathon-mania/STATUS.md`, `ACCEPTANCE_MATRIX.json`, `BLOCKERS.md`, `IMPLEMENTATION_LEDGER.md`, and the latest test evidence.

Verify Git status and the actual last checkpoint. Resume the highest-priority unblocked acceptance criterion.

Continue the Analyze → Plan → Implement → Build → Test → Debug → Fix → Verify → Review → Document loop.

Make actual code changes, run tests and fix failures. Do not repeat completed research unnecessarily. Do not mark mock results as live evidence. Preserve financial authorization controls, record each verified checkpoint, and continue until all achievable acceptance criteria are satisfied or the remaining work is precisely documented as externally blocked.
