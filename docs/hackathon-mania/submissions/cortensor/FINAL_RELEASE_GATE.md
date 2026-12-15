# Cortensor #5 release decision

**15 December 2026 UTC · local review candidate.** The current source passed a real CPU model run with the OpenMinion Python SDK. The narrated film preserves the earlier hosted execution. Public links and entrant checks are outstanding. No entry has been submitted from this workspace. The [organizer reminder](https://x.com/cortensor/status/2132728014001881289) sets the cutoff at **19 December 2026, 07:59 UTC**.

| Requirement | Evidence and result | Release decision |
|---|---|---|
| Meaningful OpenMinion SDK integration | A real registered tool retrieves the sample catalog. Successful execution requires a matching tool trace, accepted SKU, known completion state and canonical quote. [Source](../../../../integrations/cortensor/advisor.py) | Implemented |
| Procurement outcome | Two independent model runs and a third filmed run selected a $12.50 reading lamp under a $20 budget. [Filmed run evidence](../../evidence/cortensor_recording_2026-11-27.json) | Live verified on the recorded version |
| Current code | `0576ef09b0a9addbf5281a5425efd33b43e2fc48` requires an observed lookup, valid completion, an in-budget SKU and unchanged terms. Changed price, unavailable item or version drift withhold the quote. [Tests](../../../../tests/commerce/test_cortensor.py) | Tested locally |
| Current inference | Qwen3 0.6B Q8_0 on CPU via llama.cpp and OpenMinion 0.1.22. Two runs, one in a separate source export, each returned three responses matching the configured alias. The model supplied the SKU, and the application quoted $12.50. [Sanitized execution and model checksums](../../evidence/cortensor_local_2026-12-15.json) | Real local model verified. The hosted model was last exercised on the filmed revision. |
| Reproduction | [Judge instructions](JUDGE_GUIDE.md) include the exact CPU server command, isolated run and hosted alternative. The model server and weights must be obtained separately. | Local verification |
| Findings and feedback | The repository documents hybrid tool encoding, evidence for actual tool calls, completion checks, request limits and failed attempts. [Builder report](BUILDING_BLOCKS_AND_LEARNINGS.md) | Ready for review |
| Video | Narrated 129-second MP4 with selectable English captions, full decode and Chromium playback/seek verification. [Watch locally](assets/DealPilotAI-Cortensor.mp4) · [Captions](assets/captions.en.vtt) | Media ready locally |
| Participation | Organizer lists fork, clone, star and GitHub/X follows. The available account checks and anonymous portal could not establish completed entrant participation or an existing event Build. [Rules audit](RULES_AND_REQUIREMENTS.md) | Owner action required |
| Public source, video and destination | Exact new source and video need approved publication and anonymous link verification. The organizer screens DoraHacks Builds. The published PR instructions do not name a dedicated repository. [Form copy](SUBMISSION_FORM.md) · [PR copy](PR_BODY_DRAFT.md) | Blocked |
| Submission | No confirmation or Build/PR URL has been verified. Check the entrant's signed-in dashboard before creating an entry. | Open |

## Reproduce the technical verification

In the environment from the judge guide, the following command includes the loopback SDK contracts and the isolated echo check. The echo fixture provides SDK coverage only.

```sh
PYTHON_DOTENV_DISABLED=1 CORTENSOR_LIVE=1 python -m pytest -q \
  tests/commerce/test_ai_agent.py tests/commerce/test_cortensor.py \
  tests/commerce/test_cortensor_output.py tests/integration/test_cortensor_live.py \
  tests/integration/test_cortensor_sdk_contract.py tests/security/test_cortensor_diagnostics.py \
  tests/security/test_cortensor_smoke_guard.py tests/security/test_cortensor_package.py
```

A clean source export on Python 3.13.5 passed all 198 cases in 33.98 seconds. After independent review added the required CPU-record check, Python 3.14.9 passed 199 cases in 48.08 seconds. Coverage across `ai/tools.py` and `integrations/cortensor/` was 89.97% combined lines and branches with a threshold of 85%. Pytest reported six warnings on the final focused run, including unclosed SQLite connections. [Isolated reproduction and upstream feedback](BUILDING_BLOCKS_AND_LEARNINGS.md#reproducible-resource-warning-for-sdk-maintainers) trace two warnings to SDK-owned compression stores. The CPU inference is a separate execution outside pytest. Older verification results remain in the [13 December record](../../evidence/cortensor_release_2026-12-13.json).

## Final operator steps

1. Confirm the entrant’s registration, fork, clone, star and follows. Check [DoraHacks event 2418](https://dorahacks.io/hackathon/2418/detail) for an existing Build. The public portal returned a human-verification page. Use the signed-in portal or an official announcement to resolve the still-unlisted PR repository and base branch. [Participation and destinations](RULES_AND_REQUIREMENTS.md)
2. Approve publication of the reviewed source and narrated video. Verify both immutable links anonymously, then insert them into the [Build copy](SUBMISSION_FORM.md) and [PR draft](PR_BODY_DRAFT.md).
3. Approve the final entry after reviewing the signed-in form. Retain its Build URL, any required PR URL and the actual confirmation. Do not create a duplicate Build.
