# Building blocks tested and what we learned

2026-11-27; source `87dddde`; no submission or upstream issue/PR sent.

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
