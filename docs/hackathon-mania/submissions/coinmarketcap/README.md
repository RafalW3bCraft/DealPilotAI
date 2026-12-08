# CoinMarketCap Round 2 working package

**Status: blocked; do not submit.** Registration is user-confirmed. [Official rules](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/) target December 9, 23:59 UTC. Campaign-specific API eligibility, required social post and browser demo remain unresolved. Existing DealPilot work predates the round; disclose existing CMC code and separately identify newly added stable-ID validation, cache, freshness and panel work.

Architecture: merchant reference panel → server-side CMC API using a local key → exact stable asset ID and timestamp validation → bounded cache/backoff. Reference prices are never checkout conversion rates. The feature remains disabled by default.

Observed 2026-11-20: an authenticated BTC request returned asset ID 1, a current USD reference and `last_updated=2026-11-20T16:13:04.000Z`. This confirms API access to that response, not campaign eligibility or customer adoption. No key or response body is included here.

Rechecked 29 November on source `c9117cc`: one bounded authenticated standard-library
request to `/v3/cryptocurrency/quotes/latest?id=1&convert=USD` returned HTTP 200 and
a fresh BTC/USD reference. The unchanged `MarketService` validated stable asset
identity, Decimal price, currency and timestamp; a second read reused its cache.
Two earlier requests-based attempts failed before HTTP with connection resets;
they remain failures. The successful diagnostic used the application's opener
and User-Agent with a 64 KiB response bound, 20-second socket timeout and no retries
or redirects. No key, raw authenticated headers, checkout change or actual model
inference is claimed. [Current sanitized evidence](../../evidence/cmc_reference_2026-11-29.json).

**Track audit:** the present CMC route is a read-only market-reference panel in
`web/market_references.py`; it does not pass this quote into the shopping model.
The proposed **AI Agents and Automation** track therefore still needs a meaningful
live-data-to-model workflow. **Data and Visualisation** more closely describes
the current feature, subject to the same eligibility and presentation gates.
Neither track is marked submission-ready. The official rules were rechecked on
29 November; the new-integration originality condition remains unresolved.

Draft demonstration: show the disabled/missing-key state; configure authorized test access locally; fetch BTC and another supported asset; show source and freshness; observe cache reuse and safe rate-limit behavior; demonstrate checkout amounts remain catalog-controlled. Record the exact release commit and browser results.

Draft social post, not published: “Exploring merchant market references in DealPilotAI with CoinMarketCap data. Catalog prices remain authoritative; market references show source and freshness. #BuildwithCMC”

Checklist: [x] authenticated BTC response [ ] campaign key eligibility [ ] clean browser workflow [ ] rate-limit and failure demo [ ] disclosure [ ] demo recording [ ] required social post [ ] submission. No external publication has occurred.

## 30 November hardened application verification

Exact application source4d943dc made one real authenticatedHTTP200BTC/USD request;
MarketService validated it and reused cache on the second read. The production
transport now enforces64KiB and depth32, bounded Decimal/status representation,
response closure and safe malformed429 handling. [Sanitized capture](../../evidence/cmc_reference_2026-11-30.json).
The hardened source is hosted in00044 with CMC disabled.90 scoped tests and all7
exact-source CI jobs pass; [release limits](../../HOSTED_RELEASE_2026-11-30.md).
No data-to-model agent, eligibility, paid settlement or submission claim is added.
