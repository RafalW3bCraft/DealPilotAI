# QDay Invoice Payments — submission checklist

Proposed title: **DealPilotAI — Verified Merchant Invoices**
Track: Invoice Payments
Deadline: **11 December 2026, 08:00 UTC** (reverified open on 10 December 2026)

Status legend: `[ ]` open · `[~]` prepared locally · `[x]` verified complete
**Do not mark SUBMISSION READY or SUBMITTED without genuine confirmation.**

## Eligibility and registration

- [x] Operator reports the submission page opens (10 December); no receipt claimed
- [ ] Participant/team eligibility and registration details reviewed
- [~] Official rules and Invoice Payments track rechecked
- [~] Event-period protocol/goods/wallet work identified vs disclosed pre-existing app
- [ ] Public source publication approved (current operator decision: keep local until changed)

## Sample scenario and token terms (TestNet only)

- [x] Sample physical-schema scenario selected: in-repo SKU `DP-PLANT-008` (see OFFERING_TERMS.md)
- [x] Generated sample organization identifier recorded (actual tenant mapping pending): Cedar Lane Desk Co. (TESTNET DEMO MERCHANT)
- [x] Exact integer tUSD8 test price: 1 tUSD8 / 1000000 atomic (test tokens only)
- [x] Simulated fulfillment terms documented; no physical stock/delivery claim
- [ ] Actual candidate organization/product/version and policy mappings validated
- [x] Distinct merchant recipient **public** address confirmed: `0xacA92E438df0B2401fF60dA7E4337B687a2435DA` (≠ buyer; must ≠ router)

## Contract deployment

- [~] Unsigned reproducible plan: [QDAY_AEVUM_DEPLOYMENT_PLAN.md](../../QDAY_AEVUM_DEPLOYMENT_PLAN.md)
- [~] Exact MetaMask steps: [METAMASK_DEPLOY.md](METAMASK_DEPLOY.md)
- [~] Local runtime pin `d3bcfebeeb9925c263cb4b24da742513113bc0caa10e3cfe84c92599a5efa864`
- [~] Observed tUSD8 runtime SHA256 `631d41fff4e5478a8f19ecdbbb60bd8bf3ed344ba21c85a1f1ee539cfcb8b3b8`
- [~] Bounded create fee estimate ≈ 0.00076 tQDAY at 1 gwei (ceiling 0.05 tQDAY)
- [ ] Operator explicitly approves wallet deploy/spend
- [ ] Router deployed on Aevum 44005; address, create tx, block recorded
- [ ] Independent `eth_getCode` / runtime SHA256 verification
- [ ] Independent tUSD8 runtime SHA256 at receipt + latest

## Application / operations

- [~] Goods adapter, wallet UI, journal, migrations implemented locally (default off)
- [ ] Checkout manifest filled from approved terms + verified pins
- [ ] Migrations / restricted roles / restore procedure reviewed for candidate
- [ ] Exact local or hosted candidate reviewed before activation
- [x] This pass does not change public checkout flags; activation remains separately gated

## Genuine payment evidence (later)

- [ ] Buyer wallet consent + allowance + pay on Aevum
- [ ] Independent server reconciliation / receipt correlation
- [ ] Stock debit exactly once; restart/replay safe
- [ ] Merchant fulfillment recorded truthfully
- [~] Negative cases locally tested: wrong chain/token/recipient/amount, unauthorized, concurrent
- [ ] Actual activated-candidate negative/recovery acceptance

## Package and form

- [~] Draft package: [README.md](README.md), [DEMO_SCRIPT.md](DEMO_SCRIPT.md)
- [ ] Working demo / Docker / interface URL after activation
- [x] Judge docs, architecture, new-work disclosure and current-candidate form draft prepared
- [~] Labeled local-test screenshots and authored visual cards; see assets/README.md
- [ ] ElevenLabs narration audio (connected plugin tools must be exposed; no API fallback)
- [ ] Final video assembled/reviewed against actual evidence and uploaded with approval
- [ ] DoraHacks form completed only after gates pass
- [ ] Representative available for 15 December Demo Day if selected

## Explicit non-claims at this checkpoint

No router address on Aevum, no public checkout, no genuine tUSD8 invoice payment,
no SUBMISSION READY, no SUBMITTED.
