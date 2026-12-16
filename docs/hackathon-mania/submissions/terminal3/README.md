# Terminal 3 — submission preparation, not ready

The [15 December local acceptance report](LOCAL_ACCEPTANCE.md) covers quote consent, durable credit reservations, interrupted requests, PostgreSQL concurrency tests, SDK checks and the remaining attestation and grant requirements.

A shopper wants to check a purchase against a private spending limit. The component returns only a decision for a specific quote. The merchant does not need the shopper’s underlying budget. A local withdrawal prevents the application from releasing a late decision. The ledger retains the reserved credits until a verified lookup resolves an uncertain call.

**Grant fit.** The entrant's DoraHacks text gives 24 December 2026 at 15:59 UTC. Confirm the signed-in [program page](https://dorahacks.io/hackathon/t3-build-scale-grant/detail) before scheduling submission. Traction accounts for 80% and visibility for 20% in that text. There is no measured external adoption to report. See [pilot design](PILOT_AND_ADOPTION.md), [working form copy](SUBMISSION_FORM.md) and the [unsent provider request](PROVIDER_SUPPORT_DRAFT.md).


Selected project: trusted procurement assistant. The local Python policy and
new [official SDK inspector](../../TERMINAL3_SDK_READS.md) implement independent
commercial restrictions and actual stateless identity/delegation methods. The
SDK tests use synthetic HTTP. Separately, real full SDK Testnet admin sessions
created and verified one organization and one private agent/card; see
[onboarding evidence](../../evidence/terminal3_provisioning_2026-11-28.json).
No useful protected commerce workflow, agent credit transfer/delegation or
adoption is claimed. Metered onboarding is not traction. [Evidence](../../evidence/terminal3_sdk_reads_2026-11-28.json).

New local implementation: the [protected procurement component and buyer-held
quote preparation](../../TERMINAL3_PROTECTED_PROCUREMENT.md) build and pass native,
PostgreSQL and SDK tests. Its fixed-quote boolean avoids disclosing a private
budget. The default inspector now requires official TLS attestation and a
persisted signed-manifest floor. The public endpoint returned HTTP 400 on 15 December, so no
protected runtime or adoption is claimed. Rust entry/WIT reuse is Apache-2.0
and source-pinned; the new procurement logic is separately disclosed in its NOTICE.

Before submission:

- Verify current program access/deadline and source/reuse requirements.
- Org/agent identities now exist; establish the actual data subject and explicit owner-approved delegation for a reviewed useful workflow.
- Bind the merchant principal and reviewed protected-data contract; verify
  ownership/attestation, revocation, tenant isolation and durable runtime recovery.
- Connect the dispatcher to an attested provider adapter that verifies the identity, consent, scoped authority and receipt. Run the permitted workflow and retain sanitized SDK
  evidence. Discovery alone is insufficient.
- Recruit permissioned real users and report genuine DIDs/credit use/analytics;
  never generate artificial activity for the traction score.
- Record a working demo, publish accessible source/setup, review privacy and
  prepare actual form links. Review the [social draft](SOCIAL_DRAFT.md) before
  publishing; it is not a completed visibility requirement or public post.

No submission, video or social post has been published by this checkpoint.

## Review materials

[Judge walkthrough](JUDGE_GUIDE.md) · [Authority](IDENTITY_AND_DELEGATION.md) · [Component release](COMPONENT_DEPLOYMENT.md) · [Operations](OPERATIONS_GUIDE.md) · [Recording plan](DEMO_SCRIPT.md) · [Release gate](FINAL_RELEASE_GATE.md)

[Program and suitability](PROGRAM_REQUIREMENTS.md) · [Private data](PRIVATE_DATA_FLOW.md) · [Security review](SECURITY_REVIEW.md) · [Tests and evidence](LOCAL_ACCEPTANCE.md) · [Adoption and visibility](PILOT_AND_ADOPTION.md)
