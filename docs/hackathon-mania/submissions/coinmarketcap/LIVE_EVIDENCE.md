# Live API evidence and feedback

## Live browser and model

On 9 December a loopback browser loaded the market panel and submitted `Desk organizer under 0.00051613 BTC` through the normal shopping assistant. One authenticated CMC request returned HTTP 200. The advisor reused the quote, sent the attributed reference to Featherless, and received a completion from `Qwen/Qwen3.8-27B`. The browser endpoint returned HTTP 200 with the merchant catalog prices of USD 18.50 and USD 12.99 and a USD 31.49 proposed cart. The video replays those verified outputs. [Sanitized browser and model capture](../../evidence/cmc_live_browser_2026-12-09.json) · [Narrated demo](assets/DEMO.mp4)

## Earlier 9 December smoke with a recording model

**Endpoint** — `GET https://pro-api.coinmarketcap.com/v3/cryptocurrency/quotes/latest` with `id=1&convert=USD`. [CMC API reference](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency)

One authenticated call returned HTTP 200 and a fresh BTC/USD quote with a source timestamp of `2026-12-09T07:57:05Z`. The same `MarketService` instance served the advisor from its cache. The captured prompt held the exact reference price string, normalized timestamp, source attribution and purpose flags.

The live reference screened demo catalog candidates to approximately USD 30 per item. The recording provider proposed two desk organizer trays at an invented BTC price, and the advisor returned the merchant’s USD 18.50 unit price, SKU and quantity, and a USD 37.00 proposed cart total. External inference, payment execution and campaign eligibility are outside this capture. [Sanitized JSON](../../evidence/cmc_advisor_2026-12-09.json) · [Signal path](IMPLEMENTATION.md)

Earlier real requests established the provider service and transport on the reference-panel path. The 29 November capture preserves prior connection-reset failures, and the 30 November capture includes the bounded transport and cached read. [29 November](../../evidence/cmc_reference_2026-11-29.json) · [30 November](../../evidence/cmc_reference_2026-11-30.json)

The subsequent Chromium rehearsal reused the sanitized quote in a local replay and exercised both the enabled and disabled browser states. [Browser results](TEST_REPORT.md#browser-rehearsal)

## API feedback

- Stable IDs avoided ambiguous tickers, and exact prices with quote timestamps made it possible to screen shopping candidates and give the shopper provenance.
- `status.error_code` may be serialized differently across endpoints. The adapter normalizes bounded decimal strings and accepts integers. Publishing consistent types across schemas and examples would simplify clients. [CMC status-code guidance](https://coinmarketcap.com/api/resources/how-to-handle-coinmarketcap-api-errors-and-rate-limit--responses/)
- HTTP 429 can signal minute, daily, monthly or IP limits. The adapter backs off and stops probing when daily or monthly credits are exhausted. Consistent `Retry-After` or reset metadata would help clients restart safely. Throttling was exercised with a controlled response in tests. [CMC rate-limit reference](https://coinmarketcap.com/api/documentation/guides/errors-and-rate-limits/)
- The v3 endpoint returns far more than the price and timestamp this advisor needs. A documented field projection with predictable response size and nesting would reduce memory and parsing work for bounded agents. The existing client applies 64 KiB and depth-32 limits. [CMC quote schema](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency)
