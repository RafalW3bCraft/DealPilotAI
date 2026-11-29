# Amazon affiliate offers

This is a separate referral feed at `/offers`, not merchant-owned inventory.
Visitors leave for Amazon to purchase. DealPilot does not create a cart, hold
stock, promise fulfillment or take payment for these listings. Affiliate content
does not populate `/api/catalog` or make an empty merchant catalog ready.

## Current verified state

The Creators API adapter, independent cache migration 010, expiring display,
durable worker lease and bounded topic selection are implemented. Deterministic
HTTP contracts and real local PostgreSQL/Chromium tests pass. One bounded real
Featherless topic selection succeeded; see
[hardened topic evidence](hackathon-mania/evidence/affiliate_topic_2026-11-27.json).
No authenticated Amazon response or actual product publication is evidenced.
The public feed and worker remain disabled pending approved API access.

## Obtain access before configuring credentials

1. Use the Amazon Associates account for the intended marketplace. Verify that
   `ifdeal.tech` and the intended application/use are approved under that account.
2. Open Associates Central → Tools → Creators API. Register an application, then
   create credentials. Amazon controls access eligibility; an affiliate tag alone
   is not API access. Follow the current [onboarding guide](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/onboarding).
3. Save the credential ID, credential secret and version in the ignored `.env`
   or the worker's secret store. Never send these through chat, browser forms,
   frontend bundles, command arguments, Git or `.env.example`.
4. Select the actual marketplace and its assigned partner tag. Check regional
   API approval and site/mobile-use obligations before activation. Do not fall
   back to HTML scraping if API access is restricted.

Worker configuration:

```dotenv
ENABLE_EXTERNAL_AFFILIATE=true
ENABLE_AMAZON_CREATORS=true
DISABLE_UNVERIFIED_AMAZON_SCRAPING=true
AMAZON_AFFILIATE_ID=<your marketplace partner tag>
AMAZON_CREATORS_CREDENTIAL_ID=<private credential ID>
AMAZON_CREATORS_CREDENTIAL_SECRET=<private credential secret>
AMAZON_CREATORS_VERSION=<assigned version 3.1, 3.2 or 3.3>
AMAZON_CREATORS_MARKETPLACE=www.amazon.com
AMAZON_OFFER_TOPICS=["desk lighting","home office accessories"]
FEATHERLESS_API_KEY=<private key>
AI_MODEL=<your supported model>
COMMERCE_DATABASE_URL=<explicit durable target database>
```

The public web process needs only the two feature gates, read access to the
cache and its explicit database connection. Do not copy Creators/AI credentials
into its frontend or create a public refresh endpoint. Web activation fails
closed when migration 010 is absent or its checksum differs.

## Reproduction and scheduling

Select the intended environment explicitly. Migration010 is additive and
independent of platform migrations 003–009. It creates no merchant products and
fetches nothing. Use the documented pinned Python environment:

```bash
python scripts/refresh_affiliate_offers.py migrate --env-file .env
python scripts/refresh_affiliate_offers.py once --env-file .env
python scripts/refresh_affiliate_offers.py loop --env-file .env
```

`once` is suitable for an operator-approved scheduled job. `loop` runs in the
foreground on a continuously running worker, checks due work every minute and
prunes expired cache rows. It is not installed or running automatically. Do not
put an in-process loop in a request-only Cloud Run web service: request lifecycle,
CPU allocation and restarts do not guarantee scheduled execution. A hosted
worker/job and monitoring still need provisioning/configuration before claiming
automatic hosted refresh. None were created in this checkpoint.

Only one database lease wins a refresh; the next successful or failed refresh
is due five hours later. A crash allows lease recovery after 120 seconds, while
fencing prevents an obsolete worker from replacing a newer result. Inference
reserves one of five shared calls per 24 hours before the request, with no refund
for a crash or lost response. Each model call has a 15 second timeout,256 output
token limit and zero SDK retries. This is a request/token bound, not a guaranteed
currency-denominated spending cap; set an account-level provider spending limit.

AI sees only operator-owned topic strings, chooses exactly one allowlisted topic
and cannot set URLs, prices, expiry or availability. Amazon product content and
customer data are not sent to the external model. Invalid AI output stops the
refresh. Qwen3 uses the existing documented thinking-disable adaptation.

## Trust and expiry

- Only documented Creators OAuth endpoints and `searchItems` are called. The
  client identifies `Agent/DealPilotAI`, caches the bearer token, bounds response
  size and time, rejects redirects and does not log response bodies/secrets.
- Published records must have a matching ASIN/path, exact configured marketplace
  and partner tag, valid exact currency/Decimal precision and one available,
  MAP-unrestricted listing. Subscription-only, unknown, Prime-only and early
  access prices are excluded. Unsupported/missing facts never become claims.
- Freshness ends at the earlier of provider deal end and five hours from the
  response. Expired offers disappear on every server read and from an open page
  on the next one-second check or visibility event. An upstream outage does not
  extend their lifetime. A successful empty response clears the old snapshot.
- HTML is escaped, links are marked sponsored, no raw images are cached, and
  required affiliate, price/time and Amazon text-content disclosures are visible.
  Product information is not a merchant price or an executable settlement quote.
- Run/monitor cleanup while the feed is enabled. Hidden expired data still needs
  physical pruning, including after a worker outage; disable/purge retained
  content rather than keeping an indefinite product archive or backup history.

## Tests and official sources

```bash
python -m pytest -q tests/test_amazon_creators.py tests/commerce/test_affiliate_offers.py tests/test_affiliate_refresh.py tests/test_affiliate_offer_routes.py tests/integration/test_affiliate_offers_postgres.py tests/e2e/test_affiliate_offers_ui.py
```

PostgreSQL tests require the explicitly expendable `dealpilot_test` database and
create/drop only generated private schemas. API/model results in this command
use doubles; only the separately recorded topic probe used real inference.

Verified official documentation on 2026-11-27:
[OAuth/HTTP](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/get-started/using-curl),
[SearchItems](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/api-reference/operations/search-items),
[OffersV2](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/api-reference/resources/offersV2),
[PA-API deprecation](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/paapiv5-deprecation),
[program policies](https://affiliate-program.amazon.com/help/operating/policies).
These engineering controls do not establish Amazon approval or legal compliance.
