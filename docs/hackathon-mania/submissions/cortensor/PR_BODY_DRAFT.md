# DealPilotAI Procurement Advisor

A buyer needs a reading lamp under $20. Our agent uses the OpenMinion 0.1.22 Python SDK to retrieve a catalog through a read-only tool and select a SKU. The commerce application validates the recommendation and calculates the quote.

**Working example.** In the filmed run, Featherless hosted the Qwen model, OpenMinion executed the lookup, and DealPilotAI quoted the sample lamp at $12.50 USD. The run finished in three provider requests. The repository preserves two other successful runs and earlier failed attempts. The synthetic catalog lets another developer reproduce the task without access to customer or wallet data.

**Current model verification.** On 15 December, the same task ran twice on a local CPU with OpenMinion 0.1.22 and Qwen3 0.6B Q8_0. The second run used a separate Git export and a fresh SDK home. In each run the SDK invoked the registered lookup and the model returned the catalog SKU and a typed final answer in three local requests. DealPilotAI quoted $12.50 USD. Judges can reproduce this path without a hosted API key. [Local evidence](../../evidence/cortensor_local_2026-12-15.json)

**What we tested.** Sessions, custom tool registration, tool permissions, model execution, typed finalization, diagnostics and both tool-call encodings. Our source checks the exact SKU against the observed tool result. The December revision also withholds advice when catalog terms change during inference.

**What we learned.** Exposing a tool does not establish that the model used it. Counting agent steps alone also missed provider calls used for planning or finalization. Observing our own tool, imposing a transport-level cap, and checking structured output let us distinguish a successful run from a valid-looking fallback.

**Prior work.** The merchant catalog, commerce application and quote engine existed before the event. The SDK integration, its controls, tests and builder findings are the contribution described here. The recorded execution used an external compatible model. Portal and Gemma4 were not used.

## Attachments for the final PR

When publishing, link each item below to its approved and anonymously verified public location. The links here are for local review inside DealPilotAI.

- [Project and setup](README.md) · [Judge reproduction](JUDGE_GUIDE.md)
- [Narrated video](assets/DealPilotAI-Cortensor.mp4) · [Captions](assets/captions.en.vtt)
- [Recorded execution](../../evidence/cortensor_recording_2026-11-27.json) · [Current CPU run](../../evidence/cortensor_local_2026-12-15.json)
- [Building Blocks Tested and What We Learned](BUILDING_BLOCKS_AND_LEARNINGS.md)

The current advisor source is `0576ef09b0a9addbf5281a5425efd33b43e2fc48`. The filmed run predates that revision. Use the organizer's actual PR template and destination after confirmation. [Submission gates](FINAL_RELEASE_GATE.md)
