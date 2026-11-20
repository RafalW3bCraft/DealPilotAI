# CoinMarketCap Round 2 working package

**Status: blocked; do not submit.** Registration is user-confirmed. [Official rules](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/) target December 9, 23:59 UTC. Campaign-specific API eligibility, required social post and browser demo remain unresolved. Existing DealPilot work predates the round; disclose existing CMC code and separately identify newly added stable-ID validation, cache, freshness and panel work.

Architecture: merchant reference panel → server-side CMC API using a local key → exact stable asset ID and timestamp validation → bounded cache/backoff. Reference prices are never checkout conversion rates. The feature remains disabled by default.

Observed 2026-11-20: an authenticated BTC request returned asset ID 1, a current USD reference and `last_updated=2026-11-20T16:13:04.000Z`. This confirms API access to that response, not campaign eligibility or customer adoption. No key or response body is included here.

Draft demonstration: show the disabled/missing-key state; configure authorized test access locally; fetch BTC and another supported asset; show source and freshness; observe cache reuse and safe rate-limit behavior; demonstrate checkout amounts remain catalog-controlled. Record the exact release commit and browser results.

Draft social post, not published: “Exploring merchant market references in DealPilotAI with CoinMarketCap data. Catalog prices remain authoritative; market references show source and freshness. #BuildwithCMC”

Checklist: [x] authenticated BTC response [ ] campaign key eligibility [ ] clean browser workflow [ ] rate-limit and failure demo [ ] disclosure [ ] demo recording [ ] required social post [ ] submission. No external publication has occurred.
