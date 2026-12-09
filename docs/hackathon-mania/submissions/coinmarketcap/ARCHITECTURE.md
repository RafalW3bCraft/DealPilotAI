# Architecture

```mermaid
flowchart TD
    Shop[Shop assistant or merchant storefront] --> Advisor[AIShoppingService]
    Panel[Merchant market reference panel] --> Cache[App-local CMC MarketService]
    Advisor -->|Supported asset budget| Cache
    Cache -->|GET quote by stable asset ID| CMC[CoinMarketCap Pro API]
    Cache -->|Validated reference| Advisor
    Advisor -->|USD search cap| Search[Read-only catalog search]
    Search -->|Merchant candidates| Prompt[Catalog and market reference prompt]
    Advisor -->|Reference block| Prompt
    Prompt --> Model[Configured model]
    Model -->|Structured suggestions| Ground[Server grounding]
    Catalog[Current merchant catalog] --> Ground
    Ground --> Result[Catalog prices and proposed quantities]
```

The shared cache is process-local with a 60-second TTL capped by source age, a five-minute freshness window, and per-symbol in-flight deduplication. Provider error handling follows the existing backoff. The payment lanes take their amounts from commerce records and have no dependency on the market reference service. [Market service](../../../../integrations/coinmarketcap/market.py) · [Flask wiring](../../../../web/market_references.py)
