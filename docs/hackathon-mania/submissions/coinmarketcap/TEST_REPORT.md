# Test report

The planned shopper journey starts with an explicit BTC, ETH, SOL, or BCH budget and ends with catalog-priced suggestions. Tests exercise the assistant as a service and through both Flask routes. [Acceptance plan](PLAN.md)

## RED to GREEN

| Acceptance | RED | GREEN |
| --- | --- | --- |
| Prompt, reference-only search, merchant grounding, and failure behavior | `337e476` produced 11 expected failures from missing service injection, absent prompt data, and absent degradation notices. The staging refusal passed. | `0013678` passed all 12 cases plus 47 prior advisor tests. |
| Catalog-only model input | `ff08b59` produced five expected failures because the unresolved asset amount still reached the model. | `5c404cb` passed all 12 cases. The unresolved asset amount and market block stay out of degraded model input. |
| Storefront integration | Additional HTTP coverage verifies current wiring after GREEN. | `ca31729` passed the new storefront case. Two requests reused a single CMC response, and the over-budget SKU was excluded. |

The service tests model HTTP 429, stale data, missing credentials, disabled CMC, malformed amounts, and a malicious cart amount. They also exercise non-USD candidate exclusion and exact merchant pricing. The demo-shop HTTP tests show successful catalog-only responses during CMC failures, together with cache reuse by the merchant reference panel.

## Focused regression

On Python 3.13.5 with canonical dependencies, all **139 tests passed**. The focused run exercised **110 of 112 changed executable lines (98.21%)** in the six runtime files by intersecting coverage with the candidate diff.

```bash
PYTHON_DOTENV_DISABLED=1 python -m pytest -q \
  --cov=ai --cov=integrations/coinmarketcap --cov=web --cov-report=term-missing \
  tests/commerce/test_coinmarketcap.py tests/commerce/test_cmc_transport.py \
  tests/commerce/test_cmc_transport_security.py tests/commerce/test_market_references.py \
  tests/commerce/test_market_panel.py tests/commerce/test_ai_agent.py \
  tests/commerce/test_ai_cmc.py tests/commerce/test_platform_routes.py
```

## Browser rehearsal

Chromium exercised the loopback demo routes with the sanitized quote replay and a recording model. With CMC enabled, the panel and shop shared one market read, the shop showed CoinMarketCap provenance, and USD 18.50 per item and USD 37.00 for two items rendered in the browser. With CMC disabled, the same form showed the skipped-budget notice, retained catalog prices, and performed zero market reads.

## Broad regression

The clean checkout at `ca31729` passed **2,526 tests**, including **94 browser tests**, with 7 skips and 44 warnings in 52m 42s. Line coverage over the selected modules was **87% rounded**. Five skips cover opt-in live sponsor checks and two cover the optional pinned Node and Reactive library compiler setup. The run used a disposable PostgreSQL 17.12 instance and Playwright Chromium.

```bash
PYTHON_DOTENV_DISABLED=1 python -m pytest --cov=ai --cov=integrations/coinmarketcap \
  --cov=web --cov-report=term-missing --tb=short -q
```

The genuine HTTP 200 CMC smoke is recorded separately. [Evidence](LIVE_EVIDENCE.md) · [Verification summary](VERIFICATION.md)
