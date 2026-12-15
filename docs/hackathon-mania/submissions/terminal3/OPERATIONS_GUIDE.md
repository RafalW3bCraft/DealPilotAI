# Restricted operator runbook

Keep hosted dispatch off. Apply consent migration 018 and dispatch migrations 019–020 only in an approved environment. The explicit functions and test commands are in [local acceptance](LOCAL_ACCEPTANCE.md). Back up the schema and verify restoration before a hosted change. Stop callers if migration checksums or the prior state constraint differ.

| State | Operator action |
|---|---|
| `unsubmitted` | The original claimant observed expiry before calling the adapter. The journal has zero cost, no decision and no receipt. Require a fresh quote and consent to start over. |
| `uncertain` | The maximum credit hold remains. Block new requests under this agent. Inspect by request ID using authenticated read-only lookup. Never run the chargeable method again to discover its result. |
| `withheld` | Do not display a decision. Check current authority and withdrawal, expiry and quote history. A verified charge may exist without an accessible decision. |
| `completed` | Confirm the binding is current before use. Treat the boolean only as a procurement constraint. No order or payment follows automatically. |

Monitor count and age of unresolved requests per agent. Escalate a missing or mismatched receipt using the opaque request ID through an authorized channel. Never forward private policy data, credentials or session identifiers. On rollback disable dispatch and preserve both journals, constraints and audit events. A process crash before a send cannot be distinguished from an interrupted send by age alone.
