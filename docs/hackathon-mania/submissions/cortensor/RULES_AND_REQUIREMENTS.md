# Cortensor Hackathon #5 rules and entry checks

Checked 15 December 2026 UTC. The organizer confirms **18 December 2026 at 11:59 PM UTC−8**, equivalent to **19 December at 07:59 UTC**. The final reminder links to DoraHacks event 2418 and accepts PyClaw or OpenMinion. The GitBook also calls for a PR, with the target still unspecified. [Final reminder](https://x.com/cortensor/status/2132728014001881289) · [14 December announcement](https://x.com/cortensor/status/2132418291910213693) · [Organizer rules](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5) · [DoraHacks event 2418](https://dorahacks.io/hackathon/2418/detail)

## SDK and judging

Keep the candidate pinned to `openminion==0.1.22`. The rules specify the OpenMinion 0.1 Python SDK and link its upstream repository. The organizer’s 11 December screening update refers to PyClaw and OpenMinion, examines custom functionality and real-model execution, and identifies screened projects by their DoraHacks Build links. X’s public embed service confirmed the author, date and post identity. The full text was available in a public mirror. No version-migration requirement was found in the round-specific rules. Describe the runtime as OpenMinion 0.1.22 and name the actual inference provider separately. [Organizer screening update](https://x.com/cortensor/status/2131277879938105730) · [Full-text mirror](https://www.teapawt.org/cortensor/status/2131277879938105730) · [Upstream repository](https://github.com/openminion/openminion) · [Pinned SDK release](https://pypi.org/project/openminion/0.1.22/)

| Judging criterion | Weight | Where to inspect this entry |
|---|---:|---|
| Working functionality and useful outcome | 25% | [Procurement workflow and judge reproduction](README.md) |
| Meaningful SDK usage | 20% | [Runtime, tool and permission findings](BUILDING_BLOCKS_AND_LEARNINGS.md) |
| Reproducibility and demo quality | 20% | [Candidate integrity evidence](FINAL_RELEASE_GATE.md) |
| Findings and actionable feedback | 25% | [Observed limitations and proposed improvements](BUILDING_BLOCKS_AND_LEARNINGS.md) |
| Relevance to builder workflows | 10% | [Working example and submission narrative](PR_BODY_DRAFT.md) |

Core deliverables include public source, setup and run instructions, a repeatable example, a 1–5 minute real-model demonstration, and a report of tested building blocks and lessons. Portal and Gemma4 are optional. Bug-fix bonus consideration requires an acknowledged, in-scope issue and a substantive fix PR. [Official evaluation and participation requirements](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5)

## Participation and submission

| Check | Evidence through 15 December | Required before release |
|---|---|---|
| Registration and existing entry | On 15 December Playwright Chromium again reached the portal's human-verification page (HTTP 405). The shared Chrome connector reported a missing Chrome executable. Public project-name search did not identify a matching Cortensor Build. | A signed-in entrant must check their existing Builds for this event and reuse any matching entry. [Event portal](https://dorahacks.io/hackathon/2418/detail) |
| GitHub and X participation | On 13 December the entrant login `RafalW3bCraft` was absent from both pages of public direct OpenMinion forks (126 entries) and its public stars did not include OpenMinion. GitHub follow checks for both organizers returned 404. X follows, local clone history and other team members remain unverified. | Verify the entrant’s fork, clone, star and GitHub/X follows against the rules. Public account changes require approval. [Participation instructions](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5) |
| DoraHacks Build | The organizer links actual screened entries by their Build IDs. Its 11 December announcement points to event 2418. | Prepare the event Build and record its actual URL after publication. [Final-week announcement](https://x.com/cortensor/status/2131329969674682648) |
| GitHub submission PR | Both organizer rule pages direct entrants to a dedicated PR repository but omit its URL. Searches found no public DealPilotAI PR in Cortensor or PR from the entrant in `community-projects`. Other builders opened round-labelled PRs there; its README describes a general community hub. | Obtain the round-specific owner/repository and base branch from an organizer announcement or the signed-in portal. Prepare both channels until the organizer clarifies their relationship. [GitBook](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5) · [v2 rules](https://docs-v2.cortensor.network/ecosystem/hackathon-5/) · [Community repository](https://github.com/cortensor/community-projects) · [Official Discord](https://discord.gg/cortensor) |

The local evidence establishes SDK execution. A judge-accessible video, public source at the reviewed revision, completed participation checks and confirmed submission destination remain release gates. Record any resulting Build and PR URLs only after the entrant approves publication.
