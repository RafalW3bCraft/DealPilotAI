# Judge guide

**Start with the new workflow.** The 9 December live browser capture records an authentic BTC/USD response, a real Featherless model completion, and the grounded recommendation. The narrated demo replays the result using the local fictional catalog. [Demo](assets/DEMO.mp4) · [Sanitized live record](../../evidence/cmc_live_browser_2026-12-09.json)

**Replay with no credentials.** From a dependency-installed checkout, run the deterministic regression. The test supplies a USD 50,000 BTC reference. `0.0004 BTC` screens to a USD 20.00 item limit. A USD 19.99 mouse enters the prompt, while a USD 20.01 item and EUR item are excluded. Two units produce the separate catalog-based cart total of USD 39.98.

```bash
PYTHON_DOTENV_DISABLED=1 python -m pytest tests/commerce/test_ai_cmc.py -q
```

**Inspect the implementation.** Read the quote-to-search code, then the advisor prompt and grounding. The storefront uses the same app-level cache as the demo shop and merchant reference panel. [Adapter](../../../../ai/market_context.py) · [Advisor](../../../../ai/agent.py) · [Endpoint and cache](../../../../integrations/coinmarketcap/market.py)

**Watch the operator recording** when its URL is added to the entry. For local browser steps and a live run with authorized credentials, see the [demo script](DEMO_SCRIPT.md).
