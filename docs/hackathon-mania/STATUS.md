# Hackathon Mania status

Updated 2026-11-27 UTC. Canonical checkout `/home/watcher/work/DealPilotAI`,
branch `hackathon-mania`. The operator's untracked task notes remain untouched.

## Current hosted checkpoint

https://ifdeal.tech runs application **bbc2d97**, revision
**dealpilotai-staging-00030-wix**, at 100% traffic. The source-only image passed
local isolated-PostgreSQL and no-traffic checks before promotion. HTTPS, health,
readiness, public navigation, 320px layout and anonymous protected-route denial
pass. The review tag is removed; runtime configuration, secrets, schema 9,
concurrency 4, service/revision max 1 and financial switches are unchanged.
Rollback: account-compatible revision **00027-zuq**. See
[release record](RELEASE_CANDIDATE.md) and [evidence](evidence/qday_protocol_2026-11-27.json).

Real operator sign-in, session restore, owner access and logout passed on
75b1eb7/revision 00024; the account implementation is unchanged in this checkpoint.
Fresh password sign-in was not repeated on 00030. Limited shopper/platform,
merchant applications, community and private support routes remain enabled.
Legacy merchant password login, new merchant checkout, tenant sandbox payments,
affiliate fetching and sponsor financial operations remain disabled.

## Implemented and verified this checkpoint

- Original invoice-aware QDay contract, exact-amount payment planning and strict
  read-only receipt verification. Local Python/Solidity agreement and EVM receipt,
  replay, token-failure and authorization checks pass. Output is only
  `verified_observation`, with `settlement_journaled: false`; existing claims stay
  in review. No public contract deployment or funded payment occurred.
- Merchant onboarding/store cards, correct product/service form requirements,
  service availability/stock handling and mobile CSV wrapping. Store approval
  remains mandatory; no fictional goods or services were inserted.
- Public Aevum test-wallet/network guidance with clear inactive-payment states.
  Public demo-session wording corrected without removing sandbox safeguards.
- Reactive optional test tools migrated from vulnerable Ganache dependencies to
  pinned EDR; shared isolated test helper and a dedicated pinned-Omni CI job.
  Both optional local package audits report zero known vulnerabilities.

Application source a446bbb: **1,136 passed / 5 skipped / 38 warnings**, 333.78s,
Python 3.13.5, **86.86% line coverage**, real disposable PostgreSQL and Chromium.
bbc2d97 changes only the local EVM clock. Its exact-source
[CI46049627079](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46049627079)
passed: Python 3.14 core **1,132 passed/9 skipped**, optional SDK **94 passed**,
QDay EVM/audits/secret scan passed. New test-tools source fe39fed is covered by
[CI46050707784](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46050707784);
its result is recorded in TEST_EVIDENCE once complete. No project-wide type or
branch-coverage claim. Independent scoped review repaired plan guards and mobile
CSV overflow; no remaining material finding in the reviewed scope.

Genuine Aevum read-only RPC confirmed chain 44005, token code present and 6 decimals.
This does not verify settlement or independently attest the token implementation.
The merchant catalog remains empty; the assistant returns an honest 409 rather
than inventing products or spending inference quota. Approved Creators API
credentials remain missing; an affiliate feed cannot substitute for merchant stock.

## Remaining gates and executable queue

1. QDay: implement a versioned authoritative router invoice/dispatch/evidence
   journal, single-workflow reservation, cross-store consumption, actor/wallet
   ownership and restart reconciliation. Then independently review the buyer
   wallet flow. Contract deployment/payment still need explicit authorization.
2. Merchant operator: sign in, apply at `/workspace`, enter authentic products or
   services/CSV, then approve the store at `/owner`. Select PRIMARY_STORE_SLUG
   after publication. No scraping-based stock seeding is permitted.
3. Complete Telegraph paid/account/receipt verification, deployed Reactive loop
   with runtime AI, T3 actual SDK and Algorand event-specific x402. Obtain genuine
   authorized evidence. CMC originality/access and Cortensor publication/official
   submission destination remain gates; BCH's build period ended.
4. Refund/dispute/shipping, safe ambiguous-outcome inventory release, hosted
   restore, cleanup/monitoring, privacy/abuse/support operations and historical
   credential revocation remain production work.

No competition is marked ready to submit and no production readiness is claimed.
Not all remaining work is external: the missing financial workflows above still
require code. Guest cutover deadline remains 2026-11-28T17:29:59Z; retain its journal.

[Acceptance registry](ACCEPTANCE_MATRIX.json) · [Blockers](BLOCKERS.md) ·
[Test evidence](TEST_EVIDENCE.md) · [Submission dashboard](SUBMISSION_DASHBOARD.md).

[Prior status and historical checkpoints](../archive/2026-11-27/STATUS_BEFORE_QDAY_PROTOCOL.md).
