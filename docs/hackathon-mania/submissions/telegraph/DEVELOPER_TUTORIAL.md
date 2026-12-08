# Inspect a supported Telegraph intent without spending

This tutorial exercises actual public discovery with DealPilotAI's bounded client.
It does **not** perform intelligence inference, authorize payment or complete an
Apps & Agents mission. It is a draft educational artifact, not a published post.

Use the repository's [pinned Python setup](../../../../README.md). No API key, wallet,
private key or `.env` loading is needed for these GETs:

```sh
PYTHON_DOTENV_DISABLED=1 python - <<'PY'
from integrations.telegraph.client import RequestsTransport, TelegraphClient

client = TelegraphClient(
    'https://devnode.telegraphprotocol.com', RequestsTransport(), timeout=15,
)
schema = client.require_published_intent('SHIP_RATE_ETA_GENERAL')
print('Intent:', schema['intent_name'])
print('Served miners:', schema['miner_count'])
print('Request fields:', [field['name'] for field in schema['request']['params']])
print('Response fields:', [field['name'] for field in schema['response']['fields']])
PY
```

At the recorded check, the intent was active/canonical and advertised origin,
destination and parcel weight inputs, with carrier/rate/currency/transit/ETA output.
Availability and schemas can change. A timeout or validation failure is a failed
preflight; do not replace it with a saved success response.

The client checks exact name, canonical catalog membership, positive provider
count, active lifecycle and non-ambiguous field declarations. It rejects redirects,
oversized bodies, duplicate keys and non-finite numbers, preserving decimal values.
Its elapsed streaming check rejects late responses between reads; it is not a hard
wall-clock cancellation guarantee. Discovery is separate from request/output
validation, buyer authority and independent settlement verification.

A useful buying workflow could compare a merchant's delivery terms against a
purchased shipping estimate. The estimate remains advisory: it cannot overwrite
merchant prices/stock or authorize a purchase. Source690d814 now implements scoped
shipping request/reservation/dispatch boundaries; a useful paid result and receipt
are **not implemented** by this discovery example. The isolated fictional cable scenario in
[EVALUATION_INPUT.json](EVALUATION_INPUT.json) is never published as real inventory.

Before spending, require working account access, the provider's supported capped
transport, immutable authorized input, trusted evidence verification, durable
unknown-outcome handling and a concrete operator-approved test. Never mark a job
ID, self-reported cost, HTTP402 or a signed-but-unverified result as paid success.

For offline request preparation (no key, grant, network request or payment):

```sh
PYTHON_DOTENV_DISABLED=1 python - <<'PY'
import json
from integrations.telegraph.anjoman_chat import prepare_shipping_request

request = prepare_shipping_request('Berlin, DE', 'Paris, FR', '0.2', '0.03')
print(json.dumps(request, indent=2))
PY
```

The output selects the actual `SHIP_RATE_ETA_GENERAL`, explicit escrow and a0.03
USDC per-message ceiling. It does not authorize a charge. Locations are restricted
untrusted place labels; only coarse public data should be supplied. Weight is a
positive decimal string, at most100000kg and six decimal places. Actual dispatch
requires an explicitly shipping-scoped grant and the configured credential matching
that grant. Old price grants cannot reserve shipping; uncertain jobs retain holds.
See [the implementation contract](IMPLEMENTATION.md) and [remaining gate](FINAL_RELEASE_GATE.md).

[Official intent schemas](https://anjoman.ai/docs/using/intent-schema) ·
[API-key rail](https://anjoman.ai/docs/using/api-keys) ·
[Wallet escrow](https://anjoman.ai/docs/using/escrow-inference) ·
[Actual current observations](../../evidence/telegraph_schema_preflight_2026-11-29.json) ·
[Engineering and release gates](../../TELEGRAPH_EXECUTION_PLAN_2026-11-29.md).
