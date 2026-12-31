# DoraHacks Build copy

**Project name**

DealPilotAI Procurement Advisor

**One-line description**

A shopping agent that must show which catalog tool result supports its recommendation before a merchant-priced quote can be returned.

**Problem and product**

A fluent recommendation can still name a nonexistent product or promise an incorrect price. DealPilotAI tests a practical buying question: can an agent find a reading lamp within a $20 budget and return a price the merchant can reproduce?

**How it works**

The OpenMinion 0.1.22 Python SDK runs a model-backed session with one read-only catalog tool. DealPilotAI validates the returned SKU, the tool execution, the structured answer, and the budget. The commerce application calculates the quote. The agent has no payment or inventory-write tool.

**What we demonstrated**

In an isolated sample catalog, two recorded Featherless/Qwen runs and a third filmed run selected TEST-LAMP for $12.50 USD. Each successful recorded run used three provider requests. The video shows the actual third run and its result. The repository includes earlier failed attempts, the test suite and a reproduction guide. The catalog is synthetic. These runs demonstrate agent behavior and do not represent sales or customer adoption.

The revised release also runs with a local Qwen3 0.6B model on a CPU. OpenMinion executed the actual lookup, the model selected the sample lamp and the application returned the same quote in three requests. We include the exact model file checksum, server settings, command and failure examples so a judge can rerun it without a paid account.

**What we learned**

An enabled tool does not establish that the model called it. We instrumented the registered tool and required a matching result. A limit on agent steps also left room for additional model calls during planning and finalization. An independent HTTP request limit let us bound a complete run. We documented both tool-call encodings, observed finalization behavior, and the inputs that failed validation.

**Prior work**

The Flask application, merchant catalog and quote engine existed before the event. The submission focuses on the OpenMinion integration, grounded selection, controlled verification and developer feedback. Portal and Gemma4 were optional and were not used for the recorded example.

## Link fields for the entrant

Use the immutable, authorized public candidate URL and public demo URL once available. Verify anonymous access to both before saving. The local [judge guide](JUDGE_GUIDE.md), [video](assets/DealPilotAI-Cortensor.mp4), [rules](RULES_AND_REQUIREMENTS.md) and [PR draft](PR_BODY_DRAFT.md) identify the corresponding materials. Check the signed-in event form for additional fields and an existing Build before submission.
