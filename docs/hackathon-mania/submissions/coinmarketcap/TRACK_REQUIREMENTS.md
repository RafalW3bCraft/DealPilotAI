# Track requirements

**AI Agents and Automation.** The organizer describes this track in terms of live market data reaching an LLM. Here the reference helps translate the shopper’s asset budget into a USD catalog shortlist, and the validated source record reaches the model in a dedicated system-prompt block. [Official track descriptions](https://coinmarketcap.com/api/resources/api-hackathon-2026-11/#what-you-can-build)

| Review point | Evidence |
| --- | --- |
| Working use case | A shopper names a product and a BTC, ETH, SOL, or BCH budget. The tool supplies candidates priced in USD. |
| CMC use | A stable-ID request returns exact USD price and `last_updated`. The adapter uses the shared cache and labels the model input `reference_only=true` and `checkout_rate=false`. |
| Commercial integrity | The validator checks candidates, current catalog price, currency, availability and stock. Proposed cart entries contain SKU and quantity. |
| Presentation | The reference panel and shopping assistant can run on loopback. The applicant supplies the demo URL and X post. |

See the [sanitized live CMC capture](LIVE_EVIDENCE.md), [replay](JUDGE_GUIDE.md), and [operator gates](SUBMISSION_CHECKLIST.md).
