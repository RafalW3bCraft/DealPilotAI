# Security notes

- `CMC_API_KEY` is read server-side and sent in the authenticated CMC header. The transport uses HTTPS and disables redirects. The evidence records a bounded allowlist of quote fields and contains neither headers nor raw response bodies.
- Assets resolve through the BTC, ETH, SOL and BCH stable-ID allowlist. The service validates the exact asset, USD currency, a finite positive Decimal price and an aware, fresh timestamp. The transport bounds response size to 64 KiB and nesting depth to 32.
- The model receives a small JSON projection in an untrusted block. External response text, account data, shopper identity and credentials are absent from that block. The CMC request carries only asset ID and USD conversion parameters.
- Decimal conversion supplies only a USD search cap for individual catalog items. The server checks model SKUs against the screened snapshot, rechecks the catalog, and computes proposed cart totals from the catalog. Strict cart schemas reject extra amount fields.
- Missing or stale quotes and quota failures degrade to catalog-only advice. Existing HTTP CSRF, storefront limits, model-call limits and MarketService backoff bound the integration.
- CMC defaults to off. The staging entrypoint refuses `ENABLE_CMC=true`. Existing payment controls apply independently. Run the demo on loopback with payment features off.

Review the [verification report](VERIFICATION.md) and [evidence boundaries](LIVE_EVIDENCE.md).
