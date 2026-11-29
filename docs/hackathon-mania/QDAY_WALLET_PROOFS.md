# QDay wallet-control preparation — inactive

`integrations/aevum/wallet_proofs.py` verifies an externally owned wallet's
ERC-191 signature over a server-generated ERC-4361 message. It does not log a
user in, authorize a payment, send a transaction, settle an invoice or expose an
HTTP route. Contract and delegated wallets are rejected; ERC-1271 is not implemented.

The nonce/request ID, HTTPS domain, chain 44005, verified platform actor,
server-session hash, canonical order reference and immutable terms digest bind
each challenge. Actor/session/order details are represented by a resource digest
rather than embedded in the signed text. Messages explicitly state that signing
does not authorize payment. Challenges and accepted proofs expire after five
minutes, including the exact expiry boundary. Verification consumes the nonce
once under a PostgreSQL row lock; a race has one winner. Revocation, logout/session
rotation, changed terms, wrong key/domain/network, malformed and noncanonical
signatures fail closed. The server retains the signature for offline revalidation;
it never accepts or stores a private key. Treat retained signatures as sensitive
authentication evidence; do not log or publish them.

The code check is a read-only observation at verification time, not an ongoing
account-classification or settlement guarantee. The injected chain client must
use trusted endpoints and bounded timeouts. Provider failures cannot consume the
challenge. Session revocation and authorization must be checked independently on
every protected operation; a hash supplied by a browser is not session authority.

## Canonical goods-quote wrapper

`commerce/quote_wallet_proofs.py` derives the reference and terms from the actual
buyer-owned, unexpired, held PostgreSQL quote. It checks approved store, active
physical product, product version/price/currency, exact hold identity/quantity and
absence of a competing PayPal order. It rechecks after the RPC call. Merchant or
platform-owner roles cannot bind a wallet on behalf of the buyer. Scope changes,
cancellation, suspension, conversion to another order or expiration invalidate use.

This wrapper **does not turn a quote into a financial order**. Its transaction
locks are released before cryptographic verification. Its result must never be
used as dispatch authorization: an atomic order/rail/stock transition and explicit
buyer consent remain required. USD catalog prices are not automatically tUSD8
settlement prices. No exchange rate is inferred here.

## Reproduce safely

Install core pins first, then the isolated optional verifier pins:

```bash
python -m pip install -r requirements-dev.txt -r requirements-qday.txt
python -m pip check
python -m pip_audit -r requirements-qday.txt
PYTHON_DOTENV_DISABLED=1 python -m pytest \
  tests/integration/test_aevum_wallet_proofs_postgres.py \
  tests/integration/test_quote_wallet_proofs_postgres.py -q
```

`TEST_POSTGRES_URL` must point to an expendable local PostgreSQL database named
`dealpilot_test`. Tests create/drop only their generated schemas. They use real
local signatures and PostgreSQL but synthetic accounts/catalog/RPC data; they
are not a genuine wallet or sponsor transaction. The dedicated CI job installs
the optional package and executes these tests rather than silently skipping them.

`migrations/012_aevum_wallet_proofs.sql` is independent wallet-proof schema version
1, not platform migration 12. `migrate_wallet_proofs(engine)` is an explicit
internal migration for a selected PostgreSQL engine. Runtime construction only
verifies schema; there is no startup creation, SQLite fallback or hosted migration.
The public image does not install this optional SDK or enable a wallet endpoint.
Review migration/runtime grants, retention and recovery before hosted activation.

## Next financial boundary

Implement a server-owned QDay order that atomically consumes the quote/stock
claim across payment rails, selects the merchant-approved token amount/recipient,
binds this verified wallet as payer and persists consent before returning a plan.
Then connect the existing journal and implement durable reconciliation/reorg
review, single-authority legacy cutover and fulfillment eligibility. Existing
unpaid holds must never expire after a potentially dispatched payment.

Official references: [ERC-4361](https://eips.ethereum.org/EIPS/eip-4361),
[eth-account 0.14](https://eth-account.readthedocs.io/en/stable/eth_account.html),
[QDay setup and challenge](https://qday.io/builder-challenge).
