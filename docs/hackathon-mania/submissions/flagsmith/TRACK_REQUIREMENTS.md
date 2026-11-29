# Track 01 mapping

- Hypothesis: transparency helps recommendation-to-quote progression.
- Flag:`dealpilot_recommendation_experience`.
- Control:`control`; keyed treatment:`transparent_budget`; planned allocation50/50.
- Metric:`occurrence` / direction`up` / event`cart_quote_created`, case-sensitive.
- SDK:official Python6.3.0. Self-host API`/api/v1/`; built-in warehouse events`/api/`.
- Exposure: only a known enrolled response rendered in a visible document after
  two animation frames; not a claim of viewport attention or reading.
- Conversion: server-persisted successful quote, after eligible exposure; one per
  pseudonymous actor/experiment within its10-minute eligibility window.
- Results: actual Flagsmith computation plus ledger/browser reconciliation;
  traffic is explicitly synthetic and scenario selection independent of variant.
- No payment, human preference, commercial uplift or automatic winner rollout claim.

See LIVE_EVIDENCE.md, RESULTS.html and SUBMISSION_CHECKLIST.md for actual gates.
