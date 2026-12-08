# DealPilotAI merchant market references

**Round 2 candidate · Data and Visualisation.** The merchant can look up a current USD reference for a supported asset and inspect how much of the overall crypto market Bitcoin represents. The application shows source timestamps for both views. Merchant catalog prices are independent of both measures.

## What was built for Round 2

The commerce application and the original asset quote client predate the event. During the event the project added stable-ID selection, freshness validation, request sharing and the merchant panel. The December 8 candidate adds a separate CoinMarketCap global-metrics integration, a market-share gauge and a reproducible two-endpoint evidence command. Select **Data and Visualisation** on the submission form. The merchant reference panel does not call a language model.

| Merchant action | CMC Pro endpoint | Fields used |
| --- | --- | --- |
| Select BTC, ETH, SOL or BCH | `GET /v3/cryptocurrency/quotes/latest?id=<CMC ID>&convert=USD` | Asset identity, USD price and quote update time |
| Open Bitcoin market share | `GET /v1/global-metrics/quotes/latest` | BTC dominance and global metrics update time |

The second request is opt-in. Both reads share provider throttling and individually cache fresh results. Missing, stale or malformed data displays an unavailable state. API feedback from development: stable IDs resolve ticker ambiguity, while the asset quotes and global metrics endpoints require different response parsers. Normalizing their timestamps lets the panel apply the same freshness rule to both.

## Reproduce and record

Use Python 3.13 in a fresh checkout and install `requirements.txt`. From the repository root, run:

```bash
python -m scripts.cmc_evidence --live
```

This reads the campaign account's `CMC_API_KEY` from the environment or a hidden terminal prompt. To use your ignored local file, add `--env-file .env`. It requests at most two read-only API responses and prints only the approved public fields. Keep the dated JSON with the exact candidate commit. A failed run exits nonzero. A previous asset quote is preserved below.

For the browser demo, start a fresh local shell with only the campaign key available to the application. Use a temporary database and local demo profile. The command binds the application to loopback. Do not publish the local demo profile as a server.

```bash
read -rs -p 'CMC campaign key: ' CMC_API_KEY; echo
export CMC_API_KEY
demo_dir=$(mktemp -d)
PYTHON_DOTENV_DISABLED=1 ENABLE_CMC=true DEMO_MODE=true DATABASE_URL='' \
  COMMERCE_DATABASE_URL="sqlite:///$demo_dir/review.db" python scripts/run_web.py --port 5050
```

Open `http://127.0.0.1:5050/merchant/market-references`. Record the BTC quote, asset ID and source time. Open **View Bitcoin’s share of the crypto market**, show the percentage, attribution and timestamp, and explain why catalog prices stay independent. End the recording before returning to the shell. Clear the key with `unset CMC_API_KEY` when finished.

**Submission gates.** The operator confirmed campaign access on December 8. Attach the fresh two-endpoint output and browser demo, disclose pre-event work, and review eligibility under the organizer’s originality rules. After approval, publish the video and required X post with the real demo and DoraHacks links and enter the post URL on the form. Save the submission receipt. Deadline is December 9 at 23:59 UTC.

[Official Round 2 rules](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/)

## Historical asset-quote evidence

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

## 30 November hardened application verification

Exact application source4d943dc made one real authenticatedHTTP200BTC/USD request;
MarketService validated it and reused cache on the second read. The production
transport now enforces64KiB and depth32, bounded Decimal/status representation,
response closure and safe malformed429 handling. [Sanitized capture](../../evidence/cmc_reference_2026-11-30.json).
The hardened source is hosted in00044 with CMC disabled.90 scoped tests and all7
exact-source CI jobs pass; [release limits](../../HOSTED_RELEASE_2026-11-30.md).
No data-to-model agent, eligibility, paid settlement or submission claim is added.
