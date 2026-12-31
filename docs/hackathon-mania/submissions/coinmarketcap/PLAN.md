# CoinMarketCap Round 2 plan

**Product decision.** Build for shoppers who think in crypto budgets and buy from USD-priced merchant catalogs. Let a shopper describe a product and an asset budget once, then judge success by whether a live reference changes the candidate set sent to the model while merchant prices stay exact. Choose AI Agents and Automation. Data and Visualisation remains the fallback if the tested workflow misses the cutoff.

**RED.** Add service and Flask tests in `tests/commerce/` before production edits.

- AC1. An enabled advisor with a fresh quote for an explicitly requested supported asset budget sends the model an attributed, timestamped, untrusted USD reference. Disabled or unrelated requests make no CMC call.
- AC2. A bounded Decimal budget filters USD catalog candidates. Grounding limits recommendations to those candidates, rejects extra cart money fields, and prices cart quantities from the catalog.
- AC3. Missing credentials, stale quotes, and throttling yield catalog-only HTTP results with a shopper notice. Both shopping routes share the reference panel's cache. Staging still refuses the flag.

**GREEN.** Inject the app-scoped `MarketService` into `ai/agent.py` from `web/commerce_routes.py` and `web/platform.py`. Keep provider data allowlisted, cap request volume through existing controls, and preserve checkout authority.

**VERIFY.** Re-run RED targets, compile, lint, run focused and broad tests with coverage, scan for secrets, and review the diff. Capture a sanitized bounded live smoke or repeatable replay and record distinct evidence for each.

**Handoff.** Document the pre-round client, new workflow, rules, API feedback, judge demo, and submission drafts. Operator owns campaign confirmation, originality ruling, public source approval, recording, X post, and DoraHacks submission by 9 December 2026 at 23:59 UTC.
