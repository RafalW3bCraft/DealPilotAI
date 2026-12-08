# Implemented shipping request boundary

## PostgreSQL persistence checkpoint —54e06f8

A new explicit PostgreSQL backend reuses the existing grant/dispatch policy and
passes58 focused checks (96.70% selected lines+branches), independently reviewed
with17 adapter and10 actual PostgreSQL checks. [Store, role, migration and recovery
contract](../../TELEGRAPH_POSTGRES_STORE.md). Read contexts cannot write; all policy
writes share the same lock; restricted login and schema checks fail closed.

This supersedes the local-file-only implementation limitation below for isolated
backend testing. Hosted wiring/canonical legacy-hold cutover, restricted roles,
actual restore/monitoring acceptance and receipt verification remain unpassed.
Full new-source regression passes1,913/5 opt-in live skips/38warnings,88.74% lines.
[Exact evidence](../../evidence/telegraph_postgres_2026-11-29.json).
No public route or paid execution is enabled.
The earlier shipping-only source/results below remain historical evidence.

Source: `690d814`, branch `hackathon-mania`. This local increment makes no network
request by default and does not establish paid consumption or submission readiness.

## Source contract

| File | Behavior |
|---|---|
| `integrations/telegraph/anjoman_chat.py` | Fixed-message `SHIP_RATE_ETA_GENERAL`, typed origin/destination/weight, explicit escrow, positive spend at most0.05USDC. Place labels reject URL delimiters/control separators; labels remain untrusted. |
| `integrations/telegraph/escrow_ledger.py` | Explicit grant intent, default old price-only scope, canonical outgoing request persistence and exact dispatch comparison, shared transaction guards. |
| `integrations/telegraph/anjoman_transport.py` | Shipping wrapper shares one injected POST boundary with existing price requests. No default HTTP callable; both success/job ID and unknown response remain review states. |
| `tests/commerce/test_anjoman_shipping.py` |61 synthetic cases for input, scope, changed route/weight/cap, ownership/key, shared budget races, revocation/expiry, cancellation, migration/restart and ambiguous dispatch. |

The request/response field names were checked against the actual public shipping
schema v3. This is a stricter positive-weight subset; no alternate endpoint or
invented sponsor field is introduced. [Official schema](https://devnode.telegraphprotocol.com/engine/v1/intents/SHIP_RATE_ETA_GENERAL) ·
[Account request documentation](https://anjoman.ai/docs/using/api-keys).

## Authorization and recovery

`authorize(..., intent='SHIP_RATE_ETA_GENERAL')` is an internal primitive, to be
called only after trusted explicit consent. It is not a browser route or proof of
consent. Current discovery, account/network/payer verification and concrete
operator approval remain activation requirements. Calling the legacy authorization
API without `intent` leaves it scoped to `CRYPTO_PRICE_USD`.

`reserve_shipping` builds and stores canonical outgoing JSON and its digest under
the existing actor, merchant, workflow, account and idempotency key. Dispatch
rebuilds the same request and verifies it against persisted JSON/digest, amount,
intent and the actual transport credential before changing state or calling HTTP.
New shipping attempts require saved payload; migrated legacy price attempts may
retain NULL payload and their original digest. No old price payload is rewritten.

Both scopes share the existing0.05-USDC aggregate outstanding hold limit within
one canonical ledger file. Multiple copies are not a distributed budget; deployment
must use one ledger. Revoked/expired/unresolved holds remain counted. Dispatching
is committed before HTTP. Only an undispatched reservation can be canceled and
released; timeout, HTTP error, job persistence failure or a202 response cannot
authorize a resend or release funds. A job ID is recorded as `review`, never paid.
The file-backed experimental ledger is suitable for these local recovery tests;
Cloud Run's [instance filesystem](https://docs.cloud.google.com/run/docs/container-contract#file_system)
does not supply the required durable shared store.
Hosted activation needs a reviewed persistent-store integration and recovery test.
Rollback to older code that ignores grant intent has not been certified; preserve
all holds and evidence, and review version compatibility before any rollout.

## Reproduce locally

Use the repository's pinned Python environment, then:

```sh
PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/commerce/test_anjoman_shipping.py
PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/commerce/test_anjoman_*.py tests/commerce/test_telegraph_*.py
```

The first selection has61 passing tests; the broader selection317. Actual provider
boundaries in these tests are doubles, not live purchases. The tutorial also shows
offline preparation without creating a grant or loading a secret.

## Still required

The chat API documents narrative `answer` and `sources`, not a guaranteed typed
shipping-result envelope. Do not fabricate a parser contract or charge a customer
from extracted prose. Complete supported result/evidence capture and validation,
meaningful advisory output, receipt verification and explicitly authorized bounded
execution. Authentic merchant sales additionally require approved merchant-owned
offerings and terms. The fictional evaluation cable remains isolated and unsalable.

[Security review](SECURITY_REVIEW.md) · [Release gate](FINAL_RELEASE_GATE.md).
