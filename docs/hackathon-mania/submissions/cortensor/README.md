# DealPilotAI OpenMinion catalog advisor

## Current-code audit note — 4 December 2026

The real-run evidence and pinned application revision below remain historical and
unchanged. Later dependency consolidation replaced the optional requirement files
in the current branch with canonical `requirements.txt`; the current canonical
environment also includes the reviewed HTML-cleaner0.4.7 security patch. Do not
treat an older recorded dependency set as the current recommended release.
For current source, install canonical requirements and use the existing SDK tests;
current local regression does not constitute another real inference run. The
historical checkout commands below are only for reproducing that recorded source.

Official technical documentation still lists the deadline and submission repository
as TBD on4December. The operator-supplied DoraHacks cutoff needs controlling-page
confirmation. Review/publish the actual local video and exact current candidate,
confirm the PR destination and event access, and resolve the final reproduction
gates before marking the entry ready. No video or PR was published by this audit.

Status: **real sample workflow verified; submission preparation incomplete**.
Application source: [`87dddde9f0818355182ecaa12f9cdcda48c42ebc`](https://github.com/RafalW3bCraft/DealPilotAI/tree/87dddde9f0818355182ecaa12f9cdcda48c42ebc),
2026-11-27. The application, smoke script and optional dependency file are unchanged
between that revision and the packaging baseline `62a099f5f41834b11a7e26bdd7b5ba7b56cd3017`.

The agent retrieves an approved catalog through an actual OpenMinion 0.1.22
read-only tool, chooses an exact SKU, and returns a server-calculated quote.
Two consecutive real Featherless/Qwen runs passed in new isolated SDK runtimes,
using three upstream requests each. The example catalog is synthetic; it is
neither a merchant's inventory nor a sale. The public storefront is not the
OpenMinion demonstration and currently has no published merchant inventory.

## Judge reproduction

Use a new checkout pinned to the recorded application revision and an isolated
Python 3.13 environment. Install core dependencies before the constrained optional
SDK dependencies. The recorded fresh environment used Python 3.13.5; the packaging
recheck below did not reinstall packages or repeat model inference.

```bash
git clone --no-checkout https://github.com/RafalW3bCraft/DealPilotAI.git DealPilotAI-cortensor-review
git -C DealPilotAI-cortensor-review checkout --detach 87dddde9f0818355182ecaa12f9cdcda48c42ebc
cd DealPilotAI-cortensor-review
python3.13 -m venv .venv
. .venv/bin/activate
PYTHON_DOTENV_DISABLED=1 python -m pip install -r requirements-dev.txt
PYTHON_DOTENV_DISABLED=1 python -m pip install -r requirements-cortensor.txt
PYTHON_DOTENV_DISABLED=1 python -m pytest tests/commerce/test_cortensor.py tests/commerce/test_cortensor_output.py tests/security/test_cortensor_diagnostics.py tests/security/test_cortensor_smoke_guard.py tests/integration/test_cortensor_sdk_contract.py -q
```

Those automated provider responses are local doubles. For a real model run, put
an authorized `FEATHERLESS_API_KEY` and accessible `AI_MODEL` in an ignored local
`.env`. The recorded model was `Qwen/Qwen3.8-27B`. Set a provider-side allowance
before explicitly running this quota-consuming command:

```bash
python scripts/cortensor_model_smoke.py --live --env-file .env
```

Expected successful summary: `verified:true`, `model_backed:true`,
`catalog_tool_observed:true`, `selected_sku:TEST-LAMP`, `quote_total:12.50`,
`output_format:json-object`, SDK `completed` / `final_answer`, exit code zero.
Provider behavior can vary; a failed summary must remain failed. The script
does not retry the whole workflow automatically or write production products.

The temporary runtime receives a loopback-only credential. The real provider key
stays in the parent transport, which permits only the configured model and fixed
Featherless endpoint, at most six upstream requests and 1,024 output tokens per
request. Multiple completions and token-limit aliases cannot amplify that bound.
This is a request/token bound, not a dollar spending guarantee.

## Architecture and authority

`ProcurementAdvisor → CatalogTools → OpenMinion Agent → lookup_catalog → strict
SKU/tool-trace validation → CatalogTools.calculate_quote`.

Only registered read-only catalog lookup is exposed. SDK sessions are isolated
and closed. JSON must contain exactly SKU and reason; catalog membership, observed
tool provenance, budget, prices and quote totals remain deterministic. Missing
typed completion, invented SKUs, extra price fields, duplicate fields, absent
tool evidence and malformed/deep JSON are rejected. A deterministic fallback is
explicitly `model_backed:false` and cannot pass the real-run verifier. No wallet,
capture or fulfillment tool is exposed.

## Evidence and scope

- [First successful real run](../../evidence/cortensor_hybrid_2026-11-27.json).
- [Independent-runtime reproduction](../../evidence/cortensor_hybrid_repeat_2026-11-27.json).
- [Earlier failed explicit-task run](../../evidence/cortensor_explicit_task_2026-11-27.json).
- [Runtime history and limitations](../../CORTENSOR_RUNTIME.md).
- [Building blocks and findings](BUILDING_BLOCKS_AND_LEARNINGS.md).
- [Video and submission checklist](DEMO_AND_SUBMISSION.md).
- [Offline PR body](PR_BODY_DRAFT.md), with unresolved destination/publication fields.
- [Artifact checksums](ARTIFACT_MANIFEST.json) and [29 November packaging recheck](../../evidence/cortensor_submission_recheck_2026-11-29.json).

The pinned application checkout predates these evidence/package documents. Use
this package for the retained evidence and its manifest; do not expect these newer
documents or the ignored video to appear in the application revision's checkout.

A third real run was recorded in a 110.8-second local review video; see
[recording provenance](../../evidence/cortensor_recording_2026-11-27.json). No
Portal/Gemma4 access, Cortensor-chain transaction, public merchant deployment,
customer adoption, video upload or actual submission is claimed. A fresh local virtual environment installed the pinned core/development and
optional dependencies, passed pipcheck and all96 focused checks (including actual
SDK with local HTTP doubles). The two real-model runs used the earlier pinned
environment; no second-machine or hosted-runtime proof is implied. Full tests/CI are tracked
in the central [test evidence](../../TEST_EVIDENCE.md).

## Rules and prior work

[Organizer requirements](https://docs-v2.cortensor.network/ecosystem/hackathon-5/)
were rechecked on 2026-11-29. They require a useful SDK workflow, real model demo,
findings and a dedicated-repository PR, with a 1–5 minute video. That page still
lists dates and the submission repository as TBD. The user-supplied DoraHacks
cutoff converts to 2026-12-19 07:59 UTC; confirm the controlling destination and
cutoff before submitting. No guessed PR destination is used.
The [official overview](https://docs-v2.cortensor.network/ecosystem/hackathons-and-contributors/)
also leaves dates to be announced. [DoraHacks 2418](https://dorahacks.io/hackathon/2418/detail)
returned 405 and the linked official X announcement returned 403 to research
tooling. Public GitHub searches did not establish a dedicated Hackathon #5
repository. These access limits do not prove that no destination exists.

Participation steps in the official page remain unverified for this team: fork,
clone and star [OpenMinion](https://github.com/OpenMinion/openminion); follow
[OpenMinion](https://github.com/OpenMinion) and [Cortensor](https://github.com/cortensor)
on GitHub and their [OpenMinion X](https://x.com/OpenMinion) / [Cortensor X](https://x.com/cortensor)
accounts. No such account action was performed by this packaging recheck.

DealPilotAI's catalog, Flask application, checkout and deterministic quote logic
pre-exist this integration. Initial isolated OpenMinion work is visible at
`cd1e579` (2026-11-16); recovered history at `6bd15c6` does not independently prove
every earlier file's creation time. November 27 work at `849b1aa`, `16a894f`,
`47bb512` and `87dddde` added strict output/completion handling, actual SDK contract
tests, bounded verification transport, diagnostics and compatible tool prompts.
Disclose the existing platform and all dependencies; do not present it as newly
written for this event. OpenMinion is an Apache-2.0 dependency installed from the
pinned package, not copied into this repository.

## Official destination recheck — 30 November

[Official Hackathon5 documentation](https://docs-v2.cortensor.network/ecosystem/hackathon-5/)
still describes a dedicated PR destination to be announced and TBD timing. The
linked official X announcement returned403 and DoraHacks detail returned405 in
this check. The supplied19 December07:59UTC cutoff remains user-provided, not an
independently established controlling deadline. The general community-projects
hub is not verified as the dedicated destination. Preserve existing model/video
artifacts; obtain the official PR repository and actual cutoff before submission.
No new model request, PR or public video was created by this recheck.
