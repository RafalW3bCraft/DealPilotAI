# Judge reproduction guide

Start with README.md in this directory. This entry tests recommendation
presentation, with the server's successful quote creation as its conversion.
Live financial settlement is deliberately outside the experiment.

1. Inspect NEW_WORK.md: existing commerce code is reused; new experimentation
   work is identified by the frozen runtime source and Git history.
2. Inspect RESULTS.html and evidence/flagsmith-results.json. The provider's
   running snapshot contains 112 control identities / 57 quote conversions and
   93 treatment identities / 45 conversions. These are synthetic sessions.
3. Read LIVE_EVIDENCE.md for the main 200-session batch, four retained diagnostic
   identities, one walkthrough, and exact reconciliation with 102 persisted quotes.
4. Watch DEMO_NARRATED.mp4, the English-narrated presentation with timed captions.
   DEMO.mp4 preserves the earlier silent edit. Captions disclose actual captures
   and synthetic evaluation. No payment or human adoption is claimed.
   The budget is informational, not payment authority.
5. For an independent run, create a fresh isolated stack with the README commands.
   Bootstrap your own credentials; the operator's private credentials are excluded.
   Preserve existing instances and volumes. Freeze experiment and identity settings.
6. Open the local shop, ask for `desk lamp` with budget `30.00`, select a product,
   and review its persisted quote. Fresh contexts receive natural SDK assignment;
   do not force either variant to obtain a more favorable result.
7. Run the bounded browser runner into a new file, wait for ingestion, request
   one results refresh, then read the provider output. Compare provider totals
   with the durable application ledger. Do not reuse the included totals as yours.
8. Test failure/duplicate/ownership behavior with TEST_REPORT.md's commands.
   Disabling experimentation preserves the control presentation and quote flow.

The hypothesis is inconclusive in this synthetic run. The useful outcome is a
measurable, reproducible experimentation pipeline that preserves commerce
invariants. A human trial with agreed privacy, quota and operating controls would
be needed before making a product-rollout decision. No winning rollout was made.
