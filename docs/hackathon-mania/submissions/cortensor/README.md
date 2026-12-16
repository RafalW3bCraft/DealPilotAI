# DealPilotAI Procurement Advisor

A buyer asks for a reading lamp under $20. OpenMinion runs the model, exposes one read-only catalog tool, and returns a selection. DealPilotAI verifies the observed lookup, product identity, budget and current merchant terms before quoting. In the recorded model run, the advisor selected `TEST-LAMP` for **$12.50 USD**.

**[Watch the narrated 2:09 demonstration](assets/DealPilotAI-Cortensor.mp4)** · [Read the captions](assets/captions.en.vtt) · [Run the judge example](JUDGE_GUIDE.md)

## What the film demonstrates

The original 27 November CLI session ran OpenMinion 0.1.22 with Featherless and `Qwen/Qwen3.8-27B`. The catalog is a synthetic fixture. Three provider requests produced an observed catalog lookup, a structured recommendation and a server-calculated quote. Two earlier successful runs and earlier failed attempts are also preserved. The 13 December edit adds English narration, selectable captions and a reproduction card. [Recording provenance](../../evidence/cortensor_recording_2026-11-27.json) · [13 December media verification](../../evidence/cortensor_release_2026-12-13.json)

**Current model verification.** On 15 December, the same task ran twice on a local CPU with OpenMinion 0.1.22 and Qwen3 0.6B Q8_0. The second run used a separate Git export and a fresh SDK home. In each run the SDK invoked the registered lookup and the model returned the catalog SKU and a typed final answer in three local requests. DealPilotAI quoted $12.50 USD. Judges can reproduce this path without a hosted API key. [Local evidence](../../evidence/cortensor_local_2026-12-15.json)

## Judge reproduction — current candidate

Use Python 3.13 or 3.14. The [judge guide](JUDGE_GUIDE.md) contains the clean-install commands, five focused test modules, expected results, the optional real-provider command and a source tour. The current application revision is `0576ef09b0a9addbf5281a5425efd33b43e2fc48`. It revalidates the selected catalog terms after inference and rejects contradictory or unrecognized SDK completion. The [release gate](FINAL_RELEASE_GATE.md) distinguishes current-source tests from the filmed November run.

| Review task | Material |
|---|---|
| Inspect SDK use and developer feedback | [Building blocks and findings](BUILDING_BLOCKS_AND_LEARNINGS.md) |
| Verify artifacts and prior execution | [Current checksums](CURRENT_CANDIDATE_MANIFEST.json) · [November checksums](ARTIFACT_MANIFEST.json) |
| Check entrant steps and SDK eligibility | [Rules and participation](RULES_AND_REQUIREMENTS.md) |
| Prepare the two submission channels | [DoraHacks Build copy](SUBMISSION_FORM.md) · [GitHub PR draft](PR_BODY_DRAFT.md) |
| Review historical checkpoints | [12 December status](CURRENT_CANDIDATE.md) · [November demo notes](DEMO_AND_SUBMISSION.md) |

## Review by topic

[Working example](WORKING_EXAMPLE.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY_REVIEW.md) · [Verification scope](TEST_REPORT.md) · [Real runs](LIVE_EVIDENCE.md) · [Video cues](DEMO_SCRIPT.md)

The [judging table](RULES_AND_REQUIREMENTS.md#sdk-and-judging) maps the criteria to evidence. The [builder report](BUILDING_BLOCKS_AND_LEARNINGS.md) combines building blocks and lessons. The [PR draft](PR_BODY_DRAFT.md) is the submission text for the organizer’s eventual GitHub destination.

## Prior work and licensing

DealPilotAI's Flask application, catalog and deterministic quote calculation predate this entry. The November work integrated OpenMinion, added bounded transport and tested tool execution, finalization and failure behavior. The December release adds catalog revalidation and a narrated reproduction package. DealPilotAI is MIT-licensed. OpenMinion is installed as an Apache-2.0 dependency. The real-model demonstration uses an isolated sample catalog and makes no claim of merchant adoption or financial settlement.
