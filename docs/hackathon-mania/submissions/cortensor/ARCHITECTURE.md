# Where the quote comes from

1. [ProcurementAdvisor](../../../../integrations/cortensor/advisor.py) parses the spending limit with Decimal and asks [CatalogTools](../../../../ai/tools.py) for at most four eligible rows. An empty result ends the turn before inference.
2. OpenMinion starts a fresh session. The only registered tool returns the approved snapshot and records a server-side trace. A tool argument cannot change the snapshot. The isolated command uses a synthetic lamp, with no payment or account tools.
3. The model proposes an identifier and a reason. The SDK must finish the turn with an accepted termination and typed final answer. The [output validator](../../../../integrations/cortensor/output.py) rejects extra JSON fields, repeated fields, unknown identifiers and a missing or inconsistent lookup.
4. The application rereads the product before calculating the quote. Changed terms invalidate the recommendation. A provider error may leave a deterministic result visible, labeled with `model_backed=false`. The verification command then exits unsuccessfully.

The [local and hosted commands](JUDGE_GUIDE.md) use the same application checks. A loopback guard applies a separate six-request limit because SDK planning and answer finalization can call the model outside the two main steps. The hosted mode uses hybrid calls. The CPU demonstration uses the SDK text protocol and a decoding grammar. [Evidence by runtime](LIVE_EVIDENCE.md)
