# Verified Merchant Invoices — 2–4 minute recording script

Use [NARRATION.txt](assets/NARRATION.txt) verbatim for the current local-evidence edition.
Target approximately three minutes at a clear conversational pace. Timings below
are editing estimates until generated ElevenLabs audio is measured.

| Approximate time | Visual | Narrative purpose |
|---|---|---|
| 0:00–0:25 | Title and local storefront | Merchant invoices need verifiable order-to-payment correlation |
| 0:25–0:50 | Sample terms and quote | Labeled sample merchant/stock; USD 9.99 differs from agreed 1 tUSD8 |
| 0:50–1:25 | Wallet-control page and invoice | Stock hold, session-bound proof and explicit terms/consent |
| 1:25–2:05 | Diagram and unsigned instruction controls | Separate allowance/pay approvals; independent receipt checks |
| 2:05–2:35 | Merchant order inspection | Atomic settlement design; payment and fulfillment separate |
| 2:35–3:15 | Evidence/scope card and closing title | Actual local verification versus pending genuine Aevum execution |

## Capture rules

- Keep local/synthetic wallet, identity and RPC labels visible throughout.
- The prepared DP-PLANT-008 terms are a draft, not an executed invoice. Test
  fixture screenshots may use a different SKU/amount; their captions identify it.
- An architecture diagram or title card is editorial artwork, never transaction evidence.
- Any local PAID fixture would be synthetic-chain evidence, not an Aevum receipt.
- This pass includes no deployment, allowance, wallet payment or checkout activation.
- Do not show passwords, keys, cookies, verification links or private logs.
- Offline assistant ranking is deterministic, not a genuine model-backed run.
- Never splice unrelated explorer hashes or remove qualifications to imply settlement.

## Later live-run edit — requires separate authorization

After actual deployment, activation and payment verification, record the real
quote → consent → allowance → pay → reconciliation → merchant inspection flow.
Correlate real invoice/contract/transaction evidence, required confirmations,
repeat reconciliation without another payment, and restart recovery. Only then
replace the current scope paragraph and regenerate narration with verified facts.

See [asset captions](assets/README.md), [test report](TEST_REPORT.md) and
[release checklist](SUBMISSION_CHECKLIST.md).
