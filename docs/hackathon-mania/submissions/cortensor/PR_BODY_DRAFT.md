# DealPilotAI governed catalog advisor — offline PR draft

**13 December revision.** Use [the updated Build copy](SUBMISSION_FORM.md) for the product narrative, [the judge guide](JUDGE_GUIDE.md) for setup, [the current release decision](FINAL_RELEASE_GATE.md) for verification, and [the narrated film](assets/DealPilotAI-Cortensor.mp4) for media review. The local advisor source is `47a1f47012e5bbd7d89a390b6118a4f66eec1e9a`. The historical links below document the actual inference. Insert the approved public links before posting to another repository.

## Earlier draft and recorded-source references


**Draft only. No PR, public video upload or submission has been created.** The
deadline day is18December2026 Pacific per the original official rules. The exact
cutoff and dedicated Hackathon #5 PR repository remain unconfirmed.
This text must be reviewed and adapted to the organizer's actual template before
any separately authorized publication.

Current application baseline:
[fcb09dd7d0843fa261ea541e394a7d323f28869d](https://github.com/RafalW3bCraft/DealPilotAI/tree/fcb09dd7d0843fa261ea541e394a7d323f28869d),
whose [historical baseline requirements](https://github.com/RafalW3bCraft/DealPilotAI/blob/fcb09dd7d0843fa261ea541e394a7d323f28869d/requirements.txt)
predate the 12 December filelock4.3.0 security update. The current working
candidate uses the updated canonical manifest; its final published commit and
full-suite acceptance remain separate gates. Post-upgrade focused verification
passes121 Cortensor/profile cases.
Use the maintained setup in this package's README. The recorded model runs below
retain their original source/dependency provenance. Final package publication
commit remains to be recorded; see [current gates](CURRENT_CANDIDATE.md).

DealPilotAI uses OpenMinion 0.1.22 to retrieve a catalog through a read-only tool
and select a SKU. Application validation checks the model's JSON, tool execution,
catalog membership and budget; the server calculates the quote from catalog
prices. Model output has no payment, inventory-write or fulfillment authority.

Recorded application source:
[87dddde9f0818355182ecaa12f9cdcda48c42ebc](https://github.com/RafalW3bCraft/DealPilotAI/tree/87dddde9f0818355182ecaa12f9cdcda48c42ebc).
[Advisor](https://github.com/RafalW3bCraft/DealPilotAI/blob/87dddde9f0818355182ecaa12f9cdcda48c42ebc/integrations/cortensor/advisor.py),
[output validator](https://github.com/RafalW3bCraft/DealPilotAI/blob/87dddde9f0818355182ecaa12f9cdcda48c42ebc/integrations/cortensor/output.py),
[bounded real-run script](https://github.com/RafalW3bCraft/DealPilotAI/blob/87dddde9f0818355182ecaa12f9cdcda48c42ebc/scripts/cortensor_model_smoke.py),
[optional dependency pins](https://github.com/RafalW3bCraft/DealPilotAI/blob/87dddde9f0818355182ecaa12f9cdcda48c42ebc/requirements-cortensor.txt).

Two consecutive real Featherless `Qwen/Qwen3.8-27B` runs completed the same
isolated sample task in separate SDK runtimes. Each observed `lookup_catalog`,
returned valid SKU JSON with typed finalization, used three upstream requests,
and produced the server-owned `TEST-LAMP` quote of 12.50 USD. A third successful
run is preserved in the existing 110.8-second local video. The example catalog is
synthetic; no live merchant inventory, sale, payment or adoption is claimed.

Evidence and reproduction:

- [Pinned application setup and local-test instructions](README.md).
- [First real run](../../evidence/cortensor_hybrid_2026-11-27.json) and
  [separate-runtime repeat](../../evidence/cortensor_hybrid_repeat_2026-11-27.json).
- [Recorded third run/video provenance](../../evidence/cortensor_recording_2026-11-27.json).
  **Public video URL: not available; operator review/publication remains pending.**
- [Building blocks and actionable findings](BUILDING_BLOCKS_AND_LEARNINGS.md).
- [Historical artifact sizes and SHA-256 checksums](ARTIFACT_MANIFEST.json) and
  [current candidate fingerprints](CURRENT_CANDIDATE_MANIFEST.json).
- [Historical source-matched test/CI and fresh-install evidence](../../evidence/cortensor_checkpoint_2026-11-27.json).
  The 29 November packaging recheck did not rerun those tests or inference.
- Earlier failed attempts remain separate evidence; successful execution is
  required and deterministic fallback is never counted as model-backed success.

The SDK integration exercises tools, read-only permissions, isolated sessions,
model execution, completion checks and diagnostics. Memory, delegation and Portal/
Gemma4 were not exercised. A separate six-request transport limit and 1,024 output
tokens per request bound the demonstration; this is not a dollar spending cap or
a production reliability guarantee. Findings are reported as observed behavior,
without claiming an acknowledged upstream bug or bonus award.

Prior work and licenses: the commerce platform, catalog and quote calculation
pre-exist the integration. November 27 changes added strict output/completion
validation, SDK contract checks, bounded transport and compatible tool prompts.
OpenMinion is an Apache-2.0 dependency installed from the pinned package. Existing
platform code and all third-party dependencies must remain disclosed and licensed.

Before submission, confirm [official Hackathon #5 requirements](https://docs-v2.cortensor.network/ecosystem/hackathon-5/),
the [DoraHacks event](https://dorahacks.io/hackathon/2418/detail), exact eligibility/
cutoff and dedicated PR destination. Verify the required fork/clone/star of
[OpenMinion](https://github.com/OpenMinion/openminion), GitHub follows for
[OpenMinion](https://github.com/OpenMinion) / [Cortensor](https://github.com/cortensor)
and X follows for [OpenMinion](https://x.com/OpenMinion) / [Cortensor](https://x.com/cortensor).
Those participation actions and source/video publication require their own actual
completion; no claim is made that they have occurred.

These links are relative to the DealPilotAI package. Before copying this body to
another repository, replace local evidence/package links with reviewed immutable
public links after authorized publication. Do not copy an ignored local video path
as if it were a public URL. Retain the real submission URL/confirmation only after
the authorized submission exists.
