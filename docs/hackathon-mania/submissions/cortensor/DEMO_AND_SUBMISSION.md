# Cortensor demo and submission preparation

Status: draft, not submitted. Do not substitute the public storefront for the
working CLI example or imply that its sample SKU is live merchant inventory.

## Honest 2–3 minute video outline

1. Explain the problem: a shopping agent may recommend, but merchant catalog data
   owns products, prices and budgets. Disclose the pre-existing commerce platform.
2. Show the small sample catalog and read-only `lookup_catalog` in the source.
   Identify OpenMinion 0.1.22 and the real compatible Featherless model.
3. Run the documented opt-in command with credentials already configured off
   screen. Show the actual result and exit status. Never display `.env`, tokens,
   wallet secrets or private SDK reasoning. If it fails, show that honestly.
4. Point out the observed tool, exact SKU, completed finalization and server-owned
   12.50 USD quote. Explain that no payment or production catalog write occurs.
5. Show a focused negative test and the preserved earlier failed evidence.
   Summarize the tool-format and request-budget findings and remaining limits.

## Submission draft

**Project:** DealPilotAI governed catalog advisor.

**Useful workflow:** A bounded shopping request triggers an actual OpenMinion
catalog lookup and model selection; deterministic validation and quoting retain
commercial authority. The working example deliberately uses a sample catalog,
not fabricated live inventory. A real model completed it twice in isolated SDK
runtimes. Read-only permissions, completion checks and a separate HTTP request cap
make failures visible and prevent model output from authorizing a purchase.

**Public source:** https://github.com/RafalW3bCraft/DealPilotAI/tree/hackathon-mania

**Implementation, setup and evidence:** this directory's README and linked JSON
evidence. **Video:** not yet recorded/uploaded. **Submission destination:** not
yet confirmed; the official technical page still lists its PR repository as TBD.

## Gate checklist

- [x] Actual SDK tool execution and real model output recorded.
- [x] Two successful isolated runs, with earlier failures retained.
- [x] Read-only authority, strict output/quote checks and bounded transport.
- [x] Both tool encodings and missing completion tested with local doubles.
- [x] Building-block findings and prior-code/dependency disclosure drafted.
- [x] Fresh pinned local environment installed;96 focused checks passed.
- [ ] Record and publish a genuine 1–5 minute working video with operator approval.
- [ ] Confirm controlling deadline, event eligibility and official PR destination.
- [ ] Operator verifies required fork/star/follow participation steps.
- [ ] Attach final source revision, full checks and reproduction results.
- [ ] Review public source/licenses and submit the actual PR only when authorized.
- [ ] Store the genuine submission URL/confirmation after it exists.

This package is not `READY_TO_SUBMIT`; no video, social action, upstream issue,
PR submission, adoption or prize is claimed.
