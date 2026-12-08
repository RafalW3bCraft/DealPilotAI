# Cortensor / OpenMinion runtime checkpoint

## Current verified workflow — 2026-11-27

Source `87dddde`: two consecutive real OpenMinion 0.1.22 / Featherless
Qwen/Qwen3.8-27B runs passed in new temporary SDK runtimes. Each used three
upstream requests, executed the read-only catalog tool, produced strict SKU JSON
and completed/final_answer, and returned the authoritative 12.50 USD quote.
The catalog is an isolated sample; no production product, payment or adoption
is implied. Native-only conditions failed earlier; their evidence is retained.

The final verifier uses the SDK's supported hybrid tool protocol, explicit
lookup/output instructions and documented Qwen non-thinking transport setting.
Strict JSON, actual tool provenance and completion checks remain mandatory.
Diagnostic output contains fixed labels/counts only, with depth/size bounds.
The transport caps six calls, 1,024 output tokens per call and one completion;
overriding token aliases cannot amplify that allowance. It is not a dollar cap.

Local focused checks passed 94 before the final hybrid fixture expansion; all 4
actual-SDK encoding/finalization cases then passed independently. Independent
review also passed 13 depth/diagnostic edge checks. Final full checks are recorded
in TEST_EVIDENCE.md. The public deployment is still `85fa789`, without an enabled
OpenMinion hosted workflow.

- [Real pass](evidence/cortensor_hybrid_2026-11-27.json) and
  [new-runtime reproduction](evidence/cortensor_hybrid_repeat_2026-11-27.json).
- [Failed transport-only attempt](evidence/cortensor_transport_2026-11-27.json) and
  [failed explicit-task attempt](evidence/cortensor_explicit_task_2026-11-27.json).
- [Submission preparation](submissions/cortensor/README.md), including building
  blocks, findings, prior work and honest demo instructions. Fresh installation and 96 focused checks passed. The actual local video is recorded; operator publication and controlling event
  destination/eligibility remain gates. The official technical page rechecked November 27 still lists timeline/destination as TBD.

## Historical failed checkpoints (superseded by the scoped real passes above)


Latest source `16a894f`: the adapter now requires completed SDK run state and typed
final_answer status, emits only whitelisted diagnostics, and instructs the model
to use the SDK finalization trailer. Strict SKU/price/tool provenance checks remain.
75 local pinned 0.1.22 checks passed independently, including actual SDK against a
local HTTP double. Missing/blocked/incomplete finalization is rejected.

One changed real Featherless attempt made4 requests under the six-request cap:
SDK completed/final_answer, but the144-character final response was non-JSON.
verified=false/model_backed=false. This narrows the remaining formatting problem;
it does not complete the workflow. [New failed evidence](evidence/cortensor_finalization_2026-11-27.json)
is separate from the earlier three failures below. No unchanged repeat was made.
Next: sanitized shape diagnostics or a documented structured-output path, with
local negative tests before another authorized provider attempt.

2026-11-27. Source `849b1aa`, OpenMinion 0.1.22, optional dependencies pinned in
`requirements-cortensor.txt` at that historical revision. Current installs use
canonical `requirements.txt` and its `cortensor` profile. SDK and official requirements references:

- https://docs-v2.cortensor.network/ecosystem/hackathon-5/
- https://www.openminion.com/docs/getting-started/quickstart-programmatic/
- https://www.openminion.com/docs/examples/providers/compatible-providers/
- https://github.com/QwenLM/Qwen3/blob/main/docs/source/inference/transformers.md

## Implemented and verified locally

The procurement advisor performs read-only catalog lookup, rejects malformed
requests/budgets, validates the selected SKU against actual tool results and
computes prices deterministically. Its OpenMinion tool explicitly declares
READ_ONLY/idempotent behavior. The SDK runtime closes after each isolated turn.

An actual SDK test against a local HTTP provider double exposed a default
`openminion: ` envelope. The adapter removes only that known prefix. Downstream
strict JSON, duplicate-field and catalog checks remain unchanged. Custom SDK
profile names are not normalized. The same test showed five provider calls
despite a two-step loop setting: planning/finalization calls are additional.
The real-run script therefore has a separate loopback transport guard, capped
at six upstream requests and 1024 output tokens per request. It is a local
verification utility, not a public inference proxy or a dollar spending cap.
Only a temporary loopback credential enters the SDK child runtime.

62 focused tests passed, including the actual optional SDK with a local provider
double and guard rejection cases. Core and optional dependency vulnerability
audits reported no known vulnerabilities. Local HTTP doubles are not live
model evidence.

## Actual model attempts: failed acceptance

Three bounded real SDK attempts used the authorized Featherless model with a
synthetic local lamp catalog. The catalog tool ran, but strict final selection
validation failed. The latest attempt on `849b1aa` recorded four upstream
requests under the six-request guard and returned a 190-character non-JSON
output. The evidence preserves `verified=false` and `model_backed=false`.
No production inventory or payments were created.

The Qwen non-thinking prompt did not resolve the SDK's final output contract.
The known SDK prefix repair passes the local contract fixture but does not
fully resolve the real path. Do not label these runs as completed recommendations
or repeat provider calls until a diagnostic condition changes. Next: capture
sanitized SDK finalization state/format and reproduce its wrapping in the local
provider fixture; preserve the strict merchant catalog boundary.

## Reproduction

Install all pinned profiles in an isolated Python 3.13 or 3.14 environment:

```bash
python -m pip install -r requirements.txt
python -m pytest tests/commerce/test_cortensor.py tests/commerce/test_cortensor_output.py tests/integration/test_cortensor_sdk_contract.py tests/security/test_cortensor_smoke_guard.py -q
```

Only after resolving the format failure, explicitly opt into the real check:

```bash
python scripts/cortensor_model_smoke.py --live --env-file .env
```

Set `FEATHERLESS_API_KEY` and the accessible `AI_MODEL` privately. The command
consumes provider quota. It creates only temporary synthetic catalog/runtime
data and never sends wallet transactions. Its exit code is nonzero on failed
acceptance. The recorded real result is in
`evidence/cortensor_model_2026-11-27.json`.

## Submission gates

This is an OpenMinion procurement-agent project, not a claim of Portal/Gemma4
access. Official technical rules allow another compatible model provider.
The official technical page still lists deadline and PR destination as TBD;
the operator-supplied DoraHacks deadline must be reconciled before submission.
A successful repeatable model-backed workflow, public-source/new-work disclosure,
building-block findings, actionable feedback and a genuine 1–5 minute video
remain required. No submission or social action was performed.

## Optional CI contract coverage

A separate Python 3.13 CI job installs canonical `requirements.txt` and asserts
OpenMinion 0.1.22 is installed before testing, preventing
a missing optional import from silently skipping this contract. The exact
SDK/output/guard command passed 62 tests locally; core and optional audits report
no known vulnerabilities. The job has no provider credentials and uses a local
HTTP double. Its actual GitHub execution remains pending and does not replace
the failed real-model final selection evidence above.
