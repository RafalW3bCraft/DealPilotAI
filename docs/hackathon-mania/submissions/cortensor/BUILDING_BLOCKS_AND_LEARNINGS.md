# Building blocks tested and what we learned

## Local CPU findings on 15 December 2026

A tiny model exposed two distinct failure modes. With native tool calling, one run stopped at the 1,024-token limit without a tool callback. With OpenMinion’s text encoding, the model reached the tool but could still invent an identifier. Both attempts produced the same $12.50 catalog fallback that an unwary reviewer might mistake for success.

The local profile now requests a text tool-call envelope and asks the model to preserve case and punctuation when reading the nested catalog result. It can abstain. The model supplies the tool name, request, SKU, reason and status. The response bytes go straight to OpenMinion. The application still requires a genuine callback trace, exact SKU, typed completion and fresh catalog terms. Matching the requested model alias is a consistency check, independent of the local weight checksum.

**SDK feedback.** A structured tool-result field with separate typed data would spare small models a second JSON decoding step. A documented per-turn count of provider requests, including finalization, would help builders set inference budgets. These are reproducible integration observations, without an upstream defect or bonus claim. [CPU setup](JUDGE_GUIDE.md#local-cpu-compatibility-check) · [Execution evidence](../../evidence/cortensor_local_2026-12-15.json)

## Reproducible resource warning for SDK maintainers

**Setup.** On Linux, install the [judge profile](JUDGE_GUIDE.md) with CPython 3.14.9 and OpenMinion 0.1.22. Use the echo test to isolate lifecycle behavior from the model server. From the checkout root run

```sh
PYTHON_DOTENV_DISABLED=1 CORTENSOR_LIVE=1 python -X tracemalloc=4 -W always::ResourceWarning \
  -m pytest -q tests/integration/test_cortensor_live.py
```

**Expected.** The `with Agent(...)` block exits and the SDK closes its owned SQLite connections. The echo test remains a deterministic fallback check.

**Observed on 15 December.** One test passed. At garbage collection two `ResourceWarning: unclosed database` diagnostics appeared. Both allocation traces ended at `openminion/modules/storage/record_store.py:324`. One came from compression telemetry through `context/compress/service.py:81`, `storage/store.py:250` and `module_store.py:68`. The other passed through `brain/adapters/context/bridges/compress.py:22`, `context/compress/compaction.py:214` and `storage/checkpoint_store.py:247`. The larger 198-test run reported four warnings. Only the isolated pair was traced.

**Impact and suggested check.** Long-running callers need deterministic cleanup. Verify that runtime shutdown closes compression-owned telemetry and checkpoint stores, then repeat the test with resource warnings enabled. The judge CLI confines each run to a fresh child process and temporary SDK home. The application does not call private SDK methods or suppress the pytest warnings. No upstream report, acknowledgment, or benefit from a fix is claimed.

## Hosted findings on 27 November 2026

Source `87dddde`. No submission or upstream issue/PR sent.

| Building block | What ran | Evidence and limitation |
|---|---|---|
| Agent/model execution | Actual public `Agent.run` using OpenMinion 0.1.22 and Featherless Qwen | Two real sample runs passed; no Portal/Gemma4 claim |
| Tools | Decorated READ_ONLY/idempotent `lookup_catalog` | SDK-recorded execution required; text asserting a tool ran is insufficient |
| Permissions | Only the catalog tool is allowed, one tool call per run | No payment or administrative capability exposed; not a comprehensive SDK permission audit |
| Sessions | Fresh session identifier and temporary SDK home per run | Two separate runtimes worked; durable cross-session memory not exercised |
| Diagnostics | Typed completion/run-state checks, fixed format labels and response counts | Raw prompts, provider text, reasoning and credentials excluded from public evidence |
| Structured output | Strict application JSON/SKU/budget validation | SDK `output_type` API inspected but not used to recover prose; invalid results remain rejected |
| Memory/delegation/tasks/skills | Not used | Not added to inflate the feature list; no claim of testing them |

Useful findings:

1. `forced_tools` limits exposure; the installed SDK source does not make it a
   guarantee that the tool executes. The application must observe its own trusted
   trace. Our real failed attempts demonstrate why this matters.
2. The two-step agent-loop setting did not bound all planning/finalization HTTP
   calls. We added a separate six-request transport cap and one-completion/token
   limits. A clearer documented total-request budget would help integrators.
3. A completed run alone did not establish valid task output. Requiring the
   typed `final_answer` signal plus strict catalog JSON prevented false success.
4. The default profile's known `openminion: ` presentation prefix affected parsing.
   We remove only this exact SDK envelope; arbitrary prose and Markdown remain
   invalid. A documented raw structured-result path would reduce ambiguity.
5. Native-only fixtures passed, but real model behavior differed. The final
   supported hybrid tool configuration passed twice with text-encoded tool calls.
   Our local contract covers both encodings and missing-finalization rejection.
   This is observed compatibility, not proof that hybrid always fixes a model.
6. Diagnostics must not break the response they inspect. Independent review
   identified nested-JSON decoder recursion; bounded diagnostics and failure-path
   tests now preserve response forwarding and fail selection closed.

No finding above is claimed as an organizer-acknowledged upstream bug or bonus
fix. Do not claim a bonus without the required report, acknowledgment and genuine
substantive upstream PR.

## Documentation discovery finding — 12 December 2026

The [original official Hackathon #5 page](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5)
confirms18December2026 Pacific as the deadline day, while the
[v2 page](https://docs-v2.cortensor.network/ecosystem/hackathon-5/) still lists TBD.
Both leave the dedicated submission repository unannounced. The expected builder
journey is one canonical rules page with an exact cutoff/timezone and a working
submission destination. A canonical link/redirect, exact UTC cutoff and direct
repository URL would remove ambiguity for developers reproducing this workflow.

This is an observed documentation gap, not a model/SDK failure or an acknowledged
bonus bug. The DoraHacks browser challenge was respected; disabling human
verification is not proposed as a fix. No issue, organizer acknowledgment or
upstream fix PR is claimed.

References: [SDK configuration](https://www.openminion.com/docs/reference/config-model/),
[structured output](https://www.openminion.com/docs/examples/python/structured-output/),
[compatible providers](https://www.openminion.com/docs/examples/providers/compatible-providers/),
[Featherless tool calling](https://featherless.ai/docs/tool-calling),
[Qwen transport options](https://featherless.ai/docs/chat-template-kwargs).
