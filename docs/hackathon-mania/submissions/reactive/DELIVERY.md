# Reactive PriceGuard delivery and completion steps

**Decision on 4 December 2026: NOT SUBMISSION READY.** Track: **Reactive Meets AI**.
The verified local runtime is `9fcea60`; subsequent documentation checkpoints do
not change that code. The local handoff archive's manifest identifies its exact
source commit and file hashes. It is a review package, not proof of execution or
an uploaded entry.

The [organizer's final checklist](https://blog.reactive.network/reactive-omni-buildathon-last-push-before-the-finish-line/)
confirms **5 December 2026, 20:00 UTC**. Public open-source code, deployed addresses,
full-loop transaction hashes and a video under three minutes are required. For
[Reactive Meets AI](https://blog.reactive.network/reactive-omni-buildathon-thirty-days-to-find-out-what-one-second-buys/),
the model must participate in the running workflow. On-chain evidence is checked
before scoring. A local UI or passing tests cannot replace it.

## What is ready and what remains

| Asset or gate | Current evidence | Decision |
|---|---|---|
| Flask code, private workspace, contracts and bounded worker | Local runtime, pinned compiler, PostgreSQL and browser tests | Locally implemented and tested |
| Regression and security record | 2,515 passes / 5 live opt-in skips; Reactive 592 overlapping passes, 90.22% selected line/branch coverage; named independent reviews | Local checks pass |
| Sign-in and service display | Operator reports authenticated workspace; disclosed source-kit evaluation catalog | Local manual check passes |
| Correct-network gas | Fresh read-only check on 4 December still finds native balance 0 on all three chains | Blocked |
| Deployed contracts and full transaction loop | No verified application deployment or origin/reactive/callback references | Missing |
| Actual AI result linked to that loop | No genuine qualifying run; no inference authorized by this handoff | Missing |
| Public exact candidate and CI | Candidate remains ahead of public branch; publication was deferred | Awaiting approval and execution |
| Video, public evidence and submission receipt | Script and draft exist; no genuine completed recording or form receipt | Missing |

The five skipped provider tests are not live integration successes. Local and
Reactive test counts overlap. Hosted staging and live-money production are
separate readiness decisions; neither is accepted by this package.

The earlier `reactive-20261204-3e020a4` review archive is immutable historical
preparation and does not contain the later main-app integration. Use the current
working branch/manifest for that code; do not mistake an earlier archive for a
newly verified public submission candidate. Existing user narration edits were
preserved, not silently included or committed by this integration.

## 1. Open the current local application

The already initialized profile is separate from the commercial application.
Use **http://127.0.0.1:5080/shopper/account**, then
**http://127.0.0.1:5080/workspace/reactive** with the same browser hostname.
The operator has already confirmed that sign-in works. Do not create another
account or reinitialize the database to repeat that check.

If the task-owned server needs restarting, follow the retained profile's
[serve instructions](../../REACTIVE_LOCAL_OPERATOR.md#local-profile-and-private-dashboard).
Stop only that server first. Use the canonical patched Python environment; keep
private configuration outside the repository. The source-kit service is an
evaluation reference with ordering and payment disabled, not a sales commitment.
Public AI is intentionally unavailable in this profile; genuine inference is
performed only by the separately approved worker.

## 2. Fund the approved test wallet

Public wallet: `0x8C885F09623149d94771F79a9bc3E316a8b5889C`.

| Network | Chain ID | Required native gas | Official instructions |
|---|---:|---|---|
| Base Sepolia | 84532 | Test ETH | [Base testnet faucets](https://docs.base.org/get-started/get-funds) |
| Lasna | 5318007 | lREACT | [Reactive faucet](https://dev.reactive.network/reactive-mainnet) |
| Unichain Sepolia | 1301 | Test ETH | [Unichain faucets](https://developers.uniswap.org/docs/unichain/tools/faucets) |

Start with free Base Sepolia test ETH. Aevum tQDAY/tUSD8 and test USDC do not pay
gas on these chains. Follow the official Lasna faucet instructions using only
testnet funds, with a separately reviewed wallet approval. This guide does not
authorize or execute that transfer. Share only public funding transaction
references or faucet errors, never secrets. Native funding amounts must be
reviewed against the actual deployment, service reserve and fee requirements;
the diagnostic proposal is not an approved funding target.

## 3. Rebuild and approve the exact deployment plan

Finish funding first. Sending from Base Sepolia to the Lasna faucet consumes a
nonce and changes predicted deployment addresses and constructor bindings.
Never use the retained `DRAFT_NOT_APPROVED-*` proposal as an actionable plan.

Use [offline planning and bounded inspection](../../REACTIVE_LOCAL_OPERATOR.md#reviewed-wallet-intents):

```sh
python scripts/plan_reactive.py --library "$PINNED_OMNI_CHECKOUT" \
  --node "$ABSOLUTE_NODE22_EXECUTABLE" --input "$REVIEWED_PLAN_INPUT_JSON" \
  --output "$NEW_PRIVATE_UNSIGNED_PLAN_JSON"

python scripts/inspect_reactive_plan.py --plan "$RETAINED_UNSIGNED_PLAN_JSON" \
  --plan-sha256 "$REVIEWED_PLAN_SHA256" --library "$PINNED_OMNI_CHECKOUT" \
  --node "$ABSOLUTE_NODE22_EXECUTABLE" --output "$NEW_PRIVATE_OBSERVATIONS_JSON"
```

These variables denote reviewed absolute paths, not supplied values. Install the
pinned Node dependencies and Omni checkout as described in the
[build guide](../../../../integrations/reactive/README.md). Neither command signs,
approves, broadcasts or grants inference. A `REVIEW_REQUIRED` observation still
requires authentic full L2 fee/aggregate allowance and system/proxy trust review.
The internal approval methods validate reports but do not independently establish
their provenance. Do not substitute unobserved `true` assertions.

Approve exact wallet, chains, compiler artifacts, constructors, nonces, each
transaction and aggregate limits. Use the private wallet journal and separately
confirm each reviewed step in the wallet. Refresh preflight and independently
verify every actual receipt before advancing. UNKNOWN or ambiguous sends must
be reconciled; never reset the journal or resend merely because a receipt is absent.

## 4. Run and verify the genuine chain-to-AI workflow

1. Complete verified origin, reactive and callback deployments, destination setup
   and service deposits through the reviewed six-step workflow.
2. Register the actual deployment policy/runtime pins and exact SKU binding;
   record deployment starting blocks. Issue the narrowly scoped, expiring
   catalog/provider/model grant only after explicit inference/cost approval.
3. Use the existing origin contract's reviewed `trip` call as described in
   [the manual signal guide](../../REACTIVE_LOCAL_OPERATOR.md#one-authorized-origin-signal).
   The USD9/12 example is an operator-authored evaluation signal, not market data.
4. Run the [approved foreground worker](../../REACTIVE_LOCAL_OPERATOR.md#foreground-inference).
   It must observe and correlate all three genuine transaction legs and retain
   one useful nonfallback catalog-grounded model result. Capture the run ID and
   exact provider/model provenance without any key or private session material.
5. Verify the actual references using the read-only command in
   [JUDGE_GUIDE.md](JUDGE_GUIDE.md#read-only-verification-without-private-accounts).
   Retain the policy, addresses, hashes, log indices, block hashes, timestamps and
   model evidence. Re-observe canonical state and exercise restart/replay without
   a duplicate model debit. Never fake an event, callback, receipt or model result.

The foreground worker requires a clean Git checkout for source provenance. A
source-only ZIP excludes `.git` and alone cannot satisfy that requirement.

## 5. Review and publish the qualifying assets

Prepare the following only from the actual completed run:

- Public repository URL and immutable exact candidate revision; approved source
  publication and candidate CI must be completed first.
- Actual origin, Lasna and destination deployed addresses, verified runtime pins
  and full-loop transaction references, with a sanitized policy for judge replay.
- Useful linked model result and restart/replay evidence, including known limits.
- Video under three minutes using [DEMO_SCRIPT.md](DEMO_SCRIPT.md); reveal no
  cookies, account tokens, database URLs, provider keys or wallet secrets.
- Updated [SUBMISSION_DRAFT.md](SUBMISSION_DRAFT.md), [prior-work disclosure](NEW_WORK.md),
  and [release checklist](SUBMISSION_CHECKLIST.md), matching that exact candidate.

The video must show the actual running system. A narration draft is not a video.
The public `ifdeal.tech` platform currently does not demonstrate this optional
Reactive loop and must not be presented as its deployed proof.

Confirm registration and the correct event form through the organizer's official
DoraHacks link. Review the final form, obtain submission authorization, submit
before the UTC cutoff and retain the genuine confirmation URL. Nothing in this
handoff publishes or submits on the operator's behalf.

## 6. Use the local review archive

The local artifact directory contains a source ZIP, a Git bundle of the unpushed
candidate commits, a manifest and SHA-256 checksums. It excludes ignored private
configuration, installed dependencies, databases, wallet journals and Git history
before the bundle's recorded public prerequisite. Other tracked project features
and frozen Flagsmith assets remain intact in the source snapshot.

For source inspection, extract the source ZIP and start at this file. For the
exact provenance-aware checkout, use a **new review clone**, not a dirty existing
worktree, and the absolute bundle path from the handoff:

```sh
git clone --branch hackathon-mania https://github.com/RafalW3bCraft/DealPilotAI.git DealPilotAI-review
cd DealPilotAI-review
git bundle verify "$ABSOLUTE_LOCAL_BUNDLE"
git fetch "$ABSOLUTE_LOCAL_BUNDLE" HEAD
git merge --ff-only FETCH_HEAD
git rev-parse HEAD
git status --short
```

Require the resulting commit to match `source_commit` in the handoff manifest and
the worktree to be clean. If the prerequisite is unavailable or fast-forward
fails, stop and inspect; do not reset/rebase/discard work. This imports local
review assets only. It does not push, deploy, activate payments or submit an entry.
After approved publication, judges can instead fetch the exact public revision.
