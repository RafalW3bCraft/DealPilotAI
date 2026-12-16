# DealPilotAI · Private Procurement Agent

**16 December 2026 · Public demonstration · Protected Testnet execution pending**

[Watch the narrated video](https://cdn.jsdelivr.net/gh/RafalW3bCraft/DealPilotAI@ba1d8010b2a6383a9249b3e68f3225d510c39c9d/docs/hackathon-mania/submissions/terminal3/assets/DealPilotAI-Terminal3.mp4) · [Judge guide](JUDGE_GUIDE.md) · [Source at `90bc8cf`](https://github.com/RafalW3bCraft/DealPilotAI/tree/90bc8cfafd98503fd7d7be3b147d2f251e683460) · [Grant copy](SUBMISSION_FORM.md)

[![One supplier quote of $12.50, with the buyer’s spending limit hidden](assets/DealPilotAI-Terminal3-cover.jpg)](https://cdn.jsdelivr.net/gh/RafalW3bCraft/DealPilotAI@ba1d8010b2a6383a9249b3e68f3225d510c39c9d/docs/hackathon-mania/submissions/terminal3/assets/DealPilotAI-Terminal3.mp4)

A buyer wants to know whether a supplier quote fits a confidential budget. Sharing the budget with the shopping model would expose a purchasing limit. DealPilotAI instead fixes the merchant, price, quantity and hold expiry before the buyer reviews the comparison. The private component returns one eligibility decision tied to that quote. It cannot adjust a price or pay a supplier.

## Watch the 91-second demonstration

[One-page review brief](assets/DealPilotAI-Terminal3-review.pdf) · [Download the film](assets/DealPilotAI-Terminal3.mp4) · [English captions](assets/DealPilotAI-Terminal3.en.vtt) · [ElevenLabs voice track](assets/DealPilotAI-Terminal3-narration.mp3) · [Transcript](DEMO_SCRIPT.md)

At 0:15, a buyer reviews one held quote and withdraws permission. At 0:33, the film moves from browser footage to the results of separate local tests. The compiled component accepts a $12.50 quote at the limit and rejects the same price when the limit is one cent lower. After withdrawal, the application withholds the decision. Neither comparison created an order.

The [run record](../../evidence/terminal3_local_workflow_2026-12-16.json) distinguishes the compiled component from its synthetic host. The last public SDK check failed before authentication. No protected Testnet result or participant metrics are available.

## Original browser recording

[Watch the local consent preview](assets/local-consent.mp4) · [English captions](assets/local-consent.en.vtt) · [Desktop](assets/consent-desktop.png) · [Mobile](assets/consent-mobile.png)

The recording uses a test account and catalog in a real browser with Flask and disposable PostgreSQL. The buyer reviews one held quote, opts in, reloads the page and withdraws consent. No Terminal 3 comparison runs in this recording. The website feature is off by default.

## Review the evidence

| Layer | What reviewers can verify |
|---|---|
| Buyer and merchant | [Judge guide](JUDGE_GUIDE.md), [architecture](ARCHITECTURE.md), [authority](IDENTITY_AND_DELEGATION.md) and [data map](PRIVATE_DATA_FLOW.md) |
| Reproduction | [Test report](TEST_REPORT.md), [earlier acceptance record](LOCAL_ACCEPTANCE.md), [component review](COMPONENT_DEPLOYMENT.md), [security review](SECURITY_REVIEW.md) and [recovery instructions](OPERATIONS_GUIDE.md) |
| Provider | [Live observations](LIVE_EVIDENCE.md) cover actual provisioning, a signed manifest and an unsuccessful TLS attestation. [Support request](PROVIDER_SUPPORT_DRAFT.md) is unsent. |
| Grant | [Requirements](PROGRAM_REQUIREMENTS.md), [suitability](SUITABILITY_AUDIT.md), [pilot](PILOT_AND_ADOPTION.md), [adoption](ADOPTION_REPORT.md), [reconciliation](MEASUREMENT.md), [visibility](VISIBILITY_PLAN.md) and [social draft](SOCIAL_DRAFT.md) |
| Submission | [Form draft](SUBMISSION_FORM.md), [protected walkthrough plan](DEMO_SCRIPT.md) and [release decision](FINAL_RELEASE_GATE.md) |

A hosted private comparison still requires attested transport, authenticated owner linkage, reviewed permissions, a deployed component and verifiable cost recovery. The [public release check](../../evidence/terminal3_public_release_2026-12-16.json) covers anonymous access. The operator reports submission on 16 December. The [YouTube demo](https://www.youtube.com/watch?v=cdweoJ5uLMU) played signed out and the [X announcement](https://x.com/ArtHQ369/status/2133167758171054542) linked to it. The exact submission receipt, protected execution and external adoption remain unverified.
