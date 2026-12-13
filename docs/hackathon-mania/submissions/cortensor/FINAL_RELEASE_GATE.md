# Cortensor #5 release decision

**13 December 2026 UTC · local review candidate.** The judge video, written entry, reproduction guide and local SDK verification are complete. The recording demonstrates the November source. The corrected December source has passed the local SDK suites. It still needs its own real-provider run, a judge-accessible release, entrant participation checks and a verified submission destination.

| Requirement | Evidence and result | Release decision |
|---|---|---|
| Meaningful OpenMinion SDK integration | A real registered tool retrieves the sample catalog. Successful execution requires a matching tool trace, accepted SKU, known completion state and canonical quote. [Source](../../../../integrations/cortensor/advisor.py) | Implemented |
| Procurement outcome | Two independent model runs and a third filmed run selected a $12.50 reading lamp under a $20 budget. [Filmed run evidence](../../evidence/cortensor_recording_2026-11-27.json) | Live verified on the recorded version |
| Current source correctness | At `47a1f47012e5bbd7d89a390b6118a4f66eec1e9a`, a catalog change during inference invalidates the recommendation. Canceled or unrecognized explicit terminal reasons cannot qualify it. The loopback SDK emitted `model_final`. [Tests](../../../../tests/commerce/test_cortensor.py) | Tested locally |
| Current real-provider acceptance | The original public diagnostic categorized an unrecognized reason as `unknown`. The original raw reason cannot be recovered from the sanitized recording. A successful paid run at the current SHA needs a new authorization. | Owner action required |
| Reproducibility | Clean Python 3.13.5, 136 projected pins, and the maintained 3.14.9 environment each passed the 161-case verification. The 3.13 source copies for all seven changed files match the committed candidate. [Judge guide](JUDGE_GUIDE.md) | Tested locally |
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
  tests/security/test_cortensor_smoke_guard.py
```

Python 3.13.5 passed 161 in 40.84 seconds. Python 3.14.9 passed 161 in 40.52 seconds, with six resource warnings. The latter run measured 90% combined line/branch coverage across `ai/tools.py` and `integrations/cortensor/`. The fresh-install environment used the corrected source files over a clean tracked-files export. See the [release evidence](../../evidence/cortensor_release_2026-12-13.json) for fingerprints and verification scope.

## Final operator steps

1. Review the MP4 and approve one bounded Featherless run with the synthetic catalog if exact-current-source inference is desired for release. Record the actual resulting exit status, tool observation, SKU, quote and provider request count.
2. Confirm entrant participation and check for an existing event Build. Retrieve the official GitHub target and base branch from a signed-in organizer channel. Use the 18 December Pacific date for planning. [Organizer instructions](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5)
3. Approve the exact public repository candidate and video destination. Open both immutable links anonymously. Insert those links into the submission materials.
4. Review the signed-in form and any existing entry, authorize the final submission, and retain the real Build URL, PR URL where required, and confirmation. The organizer decides screening separately.
