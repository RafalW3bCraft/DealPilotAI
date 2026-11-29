# Genuine local integration evidence

Observed 2026-11-29 UTC. Runtime source `72884d2`; operator-helper reporting fix
`376ba87`. This is actual Flagsmith SDK/API/PostgreSQL behavior with synthetic
browser traffic; it is neither a mocked provider result nor human adoption.

One local Development experiment is running: feature 1, keyed variation 1,
metric 1 and experiment 1. Control is the flag value; transparent_budget is the
keyed treatment with 50% allocation. Metric: occurrence of `cart_quote_created`.
Local Production has its connected warehouse but no activated experiment.

## Reconciled observations

| Cohort | Exposures | Successful persisted quotes |
|---|---:|---:|
| Main completed200 browser contexts |200|99|
| Two preserved interrupted diagnostic batches |4|2|
| Additional recorded walkthrough |1|1|
| Provider snapshot / durable ledger |205|102|

| Variant | Provider exposures | Quote conversions | Observed rate |
|---|---:|---:|---:|
|control|112|57|50.89%|
|transparent_budget|93|45|48.39%|

[Original aggregate result](evidence/flagsmith-results.json) was returned by the
official CLI's GET results request. As of `2026-11-29T08:47:33.692547Z`. One refresh was
requested after ingestion; subsequent checks used GET without repeated refresh.
The provider returned relative lift −4.92%, interval −31.47% to+21.62%, and
chance to win 35.81%. We do not declare a winner or generalize this to real users.

The main batch alone contains110 control/57 quotes and90 treatment/42 quotes.
Its quote behavior was selected before assignment with a documented SHA256 rule;
it does not model how real buyers react. Natural SDK assignment was preserved.

The first two batches failed because Chromium discarded a response body after
successful cart navigation. Their first completed contexts and errors remain in
the original JSON; the second contexts' already-issued events/quotes remain in
the ledger and provider totals. The runner now checks HTTP200 plus the persisted,
owner-scoped cart DOM. No events or histories were reset to improve the result.
A read-only diagnostic initially used nonexistent table `quotes`; inspecting the
schema identified `cart_quotes`. The corrected aggregate query returned102.

[Reconciliation](evidence/reconciliation.json) records both variant totals and
all102 persisted quotes. Warehouse inspection independently observed307 events.
A durable SUBMITTED claim by itself never proves ingestion; actual provider
aggregation corroborates this bounded snapshot. The report and video use that
snapshot, not manually substituted analysis.

## Commands and artifacts

- `scripts/run_flagsmith_evaluation.py --port 5058`: isolated127.0.0.1 app; no root
  dotenv, paid model call, wallet, payment or merchant production state.
- `scripts/flagsmith_traffic.py --sessions 200 --output <new-path>`: real browser
  render/exposure and quote requests; each browser context starts fresh.
- `scripts/flagsmith_experiment_admin.py refresh-results`: one explicit refresh;
  `read-results`: provider GET, actual response preserved privately and aggregate
  snapshot exported without environment keys or identity records.
- [Browser run](evidence/browser-traffic.json), diagnostic JSON, two screenshots,
  [PostgreSQL checks](evidence/postgresql.json), [report](RESULTS.html), and
  [actual recording](DEMO.mp4). See DEMO_SCRIPT.md for the walkthrough.

No simulated payment, human conversion, deployment, social post or form submission
is represented as actual evidence. Synthetic catalog text and deterministic
ranking are visible in the recording. The public merchant storefront is unchanged.

## Actual dashboard verification and provider observations

The authenticated local dashboard shows the running experiment, exact flag and
metric, 50/50 allocation and the same 112/93 exposure totals and50.9%/48.4% rates.
[evidence/dashboard-results.png](evidence/dashboard-results.png) is an actual
capture, not a reconstructed interface. Environment keys are redacted if shown.
No refresh, Compute now, edit or End Experiment button was pressed.

The dashboard labels Control the winner at about64% probability. This is preserved
in the screenshot. We do not interpret that label as reliable human conversion
improvement: the interval crosses zero and behavior is synthetic. No rollout was
performed. Its separate enrollment-over-time panel remains uncomputed under this
read-only capture; the primary metric's exposure totals and conversions are present.

During capture, `/api/v1/organisations/1/usage-data/?period=current_billing_period`
returned HTTP404. Installed upstream source explicitly raises NotFound with
“No billing periods found for this organisation.” Automation stopped, the operator
was informed and explicitly approved read-only resumption. No billing records or
provider code were modified. The experiment results endpoint remained successful.
An automation navigation wait also timed out after30seconds on networkidle;
waiting for the correct authenticated page content resolved it. An initial wait
for the environment sidebar before selecting an environment was corrected to
use the authenticated Account navigation. No retry changed provider conditions.
