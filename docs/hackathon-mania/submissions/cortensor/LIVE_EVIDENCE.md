# Recorded model executions

| Execution | Provider and source | Outcome |
|---|---|---|
| 27 November | [First](../../evidence/cortensor_hybrid_2026-11-27.json) and [repeat](../../evidence/cortensor_hybrid_repeat_2026-11-27.json) on Featherless with Qwen, advisor `87dddde` | Three requests each. Observed catalog callback and $12.50 quote. |
| 27 November film | [Captured session](../../evidence/cortensor_recording_2026-11-27.json) at recording checkout `00dd90d` | Same task and outcome. The [narrated cut](assets/DealPilotAI-Cortensor.mp4) preserves that run. |
| 15 December | [Two CPU runs](../../evidence/cortensor_local_2026-12-15.json) at `0576ef0`, including a clean source export | Qwen3 0.6B through OpenMinion 0.1.22. Both used three local requests, returned the observed SKU and completed successfully. No hosted inference was used in December. |

Each run used an isolated sample catalog. Separate [controlled tests](TEST_REPORT.md) exercise malformed replies, SDK contracts and rejection paths. No hosted Portal usage, product sales or production data are claimed.
