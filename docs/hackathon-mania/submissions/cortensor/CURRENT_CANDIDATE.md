# Cortensor current candidate — 12 December 2026

**Historical checkpoint.** For the 15 December candidate, use the [release decision](FINAL_RELEASE_GATE.md), [narrated MP4](assets/DealPilotAI-Cortensor.mp4) and [judge guide](JUDGE_GUIDE.md). The account of the silent original and earlier source checks below describes its dated checkpoint.


Status: **local preparation; not submitted**. Verified runtime source
`79db183051d9e2c57423d97e44b29a4dce1e207c` is committed locally; no new public source is claimed. The application baseline is
`fcb09dd7d0843fa261ea541e394a7d323f28869d`; these package updates follow that
baseline. [Current setup](README.md#judge-reproduction--current-candidate) uses
canonical `requirements.txt`, with an optional `dev` + `cortensor` projection.
The current working candidate pins filelock4.3.0 after the 12 December dependency
audit; the public application baseline still contains the older dependency pin.
Use the reviewed working checkout until its final patched publication commit is
recorded. The previously completed 96-test run predates this dependency change;
root post-upgrade focused verification passes; full regression is recorded separately.
The deleted optional requirement files are available only at the explicitly
historical revision. The current advisor, output validator and bounded model
script match the recorded revision byte for byte.

## Preserved execution evidence

Two real Featherless/Qwen runs and the third recorded run remain unchanged.
The private 110.8-second WebM still matches SHA-256
`89260a4fe439633eebb38422ebbf9e1a830bd7f79abba9effd68b3b668f26b41`.
The video has no audio. Its duration is preserved recording metadata, not a
new measurement. No new provider call, recording, upload or submission occurred.
The example catalog is synthetic and the quote is not a live sale.

`ARTIFACT_MANIFEST.json` is retained as a historical snapshot. Three requirement
paths in it were subsequently removed by consolidation, and its README checksum
predates package updates. Do not interpret those differences as damaged historical
model/video evidence or overwrite the snapshot. The separate
[current manifest](CURRENT_CANDIDATE_MANIFEST.json) records current package,
canonical dependency and application fingerprints; its dedicated evidence file
records the local verification performed on this date.

## Official requirements and destination research

The [original official Hackathon #5 page](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5) now confirms
kickoff16October, build period16October–18December, and **submission deadline
18December2026, Pacific Time**. It delegates the exact cutoff to DoraHacks; no
23:59 or exact UTC time is independently established. The older v2 page still
shows TBD and must not override the confirmed deadline day. The dedicated PR
repository remains unannounced on both official pages.

The rules require meaningful OpenMinion0.1 SDK use, a useful repeatable workflow,
real-model execution, public source/setup, a1–5minute demo, building-block findings
and actionable feedback. Portal/Gemma4 are optional; fork/clone/star and follows
are listed participation steps. Bug-fix bonus requires organizer acknowledgment
and an in-scope substantive fix PR; a report alone does not qualify.

[DoraHacks 2418](https://dorahacks.io/hackathon/2418/detail) was inaccessible to
the web reader. The ECC browser connector could not find Chrome; an installed
Chromium fallback then reached HTTP405, titled ‘Let's confirm you are human’.
No challenge was bypassed. The official technical page loaded HTTP200 in the same
anonymous browser and still showed deadline/dedicated repository TBD. Aggregators and mirrored social posts suggest December 18/19,
but do not independently establish the controlling exact UTC cutoff. The prior
operator-supplied 19 December 07:59 UTC remains unverified.

GitHub read tools now establish an important lead:
[community-projects PR 143](https://github.com/cortensor/community-projects/pull/143)
and many other open PRs explicitly label themselves Hackathon #5 submissions.
PR 143 has no comments and no maintainer acceptance. The
[repository README](https://github.com/cortensor/community-projects/blob/main/README.md)
describes a general community hub and contribution structure, without designating
it as the dedicated Hackathon #5 destination. Treat it as a candidate to confirm
with the organizer, not as a verified controlling destination. No DealPilotAI PR
or DoraHacks submission receipt has been established by this research.

## Remaining submission gates

- Confirm the exact controlling deadline, team eligibility, official PR repository
  and whether a DoraHacks Build is also required.
- Review the preserved private footage and publish an accessible demo when authorized.
- Verify the listed fork/star/follow participation steps for the actual entrant. Public
  read-only checks for connected account `RafalW3bCraft` did not confirm the
  OpenMinion star or GitHub follows; fork search was inconclusive and X/clone
  were not checked. This is not proof of whole-team ineligibility. No public
  account action was performed.
- Review source/licenses, prior-work disclosure and final candidate; record its
  immutable package commit and convert PR-body relative links to public links.
- Complete the actual submission and retain its real receipt/URL only after it exists.

These are submission gates. No fresh paid inference is needed to preserve or
package the existing successful execution evidence.

## Dependency security maintenance

The 12 December audit reported 30 advisories for the previous filelock4.2.5 pin.
The canonical candidate now uses the minimum common fixed version, **4.3.0**;
[the primary advisory](https://github.com/advisories/GHSA-v72p-9mx4-gh3c) and
[release notes](https://github.com/tox-dev/filelock/releases/tag/4.3.0) support
the fix. Its verified PyPI wheel is MIT, requires Python3.11+ and has no runtime
dependencies. The installed canonical dependent CacheControl0.14.4 permits it
(`filelock>=3.8.0` for its file-cache extra); no direct tracked application
filelock imports were found.

In a separate temporary Python3.14 environment, filelock4.3.0 passed reentrant
locking, cross-process contention/release and CacheControl file-cache set/get/delete
checks. A scoped filelock4.3.0 audit returned no known vulnerabilities. The root's
post-patch canonical audit JSON was separately inspected: all160 dependencies
have no reported vulnerabilities, including filelock4.3.0. Root post-upgrade verification passes121 cases: the96 Cortensor cases plus25
dependency-profile/security cases. All160 canonical installed pins match under
PEP440 and pipcheck passes. The independent package review itself did not mutate
existing environments; root subsequently upgraded the isolated verification
environments with the integrity-verified wheel. Full-suite acceptance is separate.

## Local verification performed

The documented five-file focused test command passed **96 tests** in 33.41 seconds
in the existing Python 3.14.9 verification environment, with OpenMinion 0.1.22 and
HTML cleaner 0.4.7. `pip check` passed, and all 136 pins from the `dev` + `cortensor`
projection matched installed versions under PEP 440. This verifies the focused
workflow with local doubles before the later filelock change; the
136-pin comparison predates that change too. It is not a fresh installation, a new
real-model run, full-suite acceptance or second-machine reproduction.

Final common-source regression: **2,585 passed /7 skipped /0 failed** on
Python3.14.9. The two skipped native compiler cases also pass separately with
verified library3ade0dcf and Node22.23.5; five live opt-in cases remain unexecuted.
These runs do not replace the preserved real model evidence or submission gates.
