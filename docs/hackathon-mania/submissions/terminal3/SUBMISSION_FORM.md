# Build+Scale grant working draft

**Release status:** Awaiting a genuine protected invocation and permissioned usage evidence. The text below describes the current scope so an entrant can review it before preparing a final application.

**Project**

DealPilotAI Private Procurement Agent

**Problem**

A buyer may have permission to spend up to a confidential limit. Asking a shopping model to compare that limit with a supplier's quote would give the model more information than it needs. Procurement staff need an answer tied to one quote, one authorized agent and an expiration time.

**What we built**

DealPilotAI prepares a commitment to a merchant-priced quote that belongs to the buyer. Its local consent record binds the quote and expiration to a specific private agent. The buyer can withdraw consent. Our local dispatcher reserves a maximum credit amount before a check and reconciles interrupted checks through read-only receipt lookup. We tested dispatch with a synthetic provider on PostgreSQL. A Rust/WASI component implements a confidential budget comparison and returns an eligibility decision for that quote. The model has no operation for reading the raw limit, changing the quote, or paying the merchant.

**What the demonstration shows**

A buyer reviews a $12.50 quote and can withdraw consent. In two separate local runs, the compiled component accepts the quote at the spending limit and declines it when the budget falls one cent short. A retry reuses the previous answer. Removal of permission blocks the next call. Both quotes stay unpaid. The recording labels the test environment and shows where network verification stopped.

**Terminal 3 integration**

We provisioned a developer identity, organization and private agent. We integrated the official SDK and verified the component's declared capabilities locally. As of 16 December our public HTTPS attestation check returned HTTP 400 and the separate SDK probe failed to establish attested transport. We require successful attestation, a verified website-to-DID binding, reviewed ACLs and a narrowly scoped delegation before any remote private-budget check. [Technical evidence](LIVE_EVIDENCE.md)

**Potential users**

Independent retailers and small procurement teams that want to use an assistant while limiting access to confidential purchasing rules. We plan to invite a consenting team to evaluate one fixed-quote check after the sandbox release gates pass. [Pilot and adoption measurement](PILOT_AND_ADOPTION.md)

**Before submitting**

Replace this progress summary with the final reviewable evidence once it exists. Supply the verified component version, redacted audit references, a demonstration of allowed and denied invocation, an accessible source revision and video, and sponsor-reconciled adoption and visibility figures. Record the signed-in Build URL and confirmation only after actual submission.

**Commercial case**

A small procurement team can screen supplier quotes against a purchasing rule without disclosing its negotiating ceiling to each supplier. Our pilot would measure how often buyers return, whether a comparison changes their decision and the service cost per completed check. A merchant workspace subscription with bounded checks is a hypothesis to test. We have no verified external usage or revenue figures to publish.

**Reviewer materials**

The [narrated local video](assets/DealPilotAI-Terminal3.mp4) and [local walkthrough](JUDGE_GUIDE.md) are available for technical review. The public source URL must resolve to the reviewed commit. Verify that the video can be watched while signed out and that any supplied application URL actually serves the protected workflow. Do not use the staging homepage as evidence of protected execution.
