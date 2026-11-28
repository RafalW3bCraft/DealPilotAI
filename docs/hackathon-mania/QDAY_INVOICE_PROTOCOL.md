# QDay invoice protocol — experimental, not activated

Track: Invoice Payments. Official requirements checked on 2026-11-27 at
[QDay's challenge page](https://qday.io/builder-challenge): settlement must run on
Aevum Testnet, chain 44005, using the published six-decimal tUSD8. Submission
deadline is December 11, 08:00 UTC. This prototype is new event-period work;
the existing commerce application is a disclosed dependency.

## Implemented boundary

The earlier direct-transfer observer remains unchanged: a matching ERC-20 transfer
does not identify an invoice, so it remains `requires_review`. Historical evidence
and replay guards are preserved. No existing claim becomes paid through this work.

The new original `QDayInvoicePayments.sol` sends an exact token amount directly
from the calling buyer to the merchant after a separate wallet approval. It has
no administrator, upgrade mechanism, arbitrary token/target, custody or withdrawal
function. Deployment and payment are restricted to chain 44005. OpenZeppelin
SafeERC20 handles false, reverting, malformed and absent return values; a
ReentrancyGuard and exact payer-debit/recipient-credit checks reject callback
reentry and fee-bearing or dishonest token movement. The commitment is consumed
before the token call; a failure reverts both consumption and token changes.

The immutable terms are encoded using the
[Solidity ABI](https://docs.soliditylang.org/en/v0.8.39/abi-spec.html):

```text
domain = SHA256(UTF8("DealPilotAI/QDay/invoice/v1"))
nonce = SHA256(UTF8("DealPilotAI/QDay/invoice-id/v1\0")
               || SHA256(UTF8(invoice.id)) || uint256(invoice.created_at))
commitment = SHA256(abi.encode(domain, chain, router, token, nonce,
                              payer, merchant, amount_atomic, expires_at))
```

Amounts use integers; wallet plans serialize the atomic amount as a string.
`payment_plan` rejects already associated transactions, historical paid claims,
review states and invoices outside the current time window. It supplies exact
approval/payment calldata, never signs or broadcasts. A nonce is not consent.
Only a verified principal may retrieve the authoritative invoice; browser-supplied
invoice objects must never be passed through as authority.

`verify_router_payment` checks the RPC chain, mined receipt and transaction,
exact sender/target/value/calldata, canonical block/time/index, confirmation floor,
router and token runtime SHA256 at the receipt block and at latest, and exactly
one correlated token transfer and invoice event with valid log provenance/order.
It rechecks the canonical block after observation. All provider errors remain
unverified. The result is **`verified_observation`, `settlement_journaled: false`**.
It does not update invoice status, reserve funds or authorize fulfillment.

## Reproduce the local checks

Use Node 22 and the repository Python environment. No account, private key,
public RPC, funded wallet or deployment is needed:

```bash
npm --prefix integrations/aevum ci --ignore-scripts
npm --prefix integrations/aevum audit --audit-level=low
QDAY_TEST_PYTHON="$(command -v python)" npm --prefix integrations/aevum test
PYTHON_DOTENV_DISABLED=1 python -m pytest \
  tests/commerce/test_aevum_invoice_protocol.py \
  tests/commerce/test_aevum_bound_invoices.py \
  tests/commerce/test_aevum_shared_replay.py \
  tests/commerce/test_aevum_router_dispatch.py -q
```

The test compiles Solidity 0.8.39 for Shanghai with optimizer enabled/runs 200,
uses a fresh local EDR chain, installs an explicitly synthetic token fixture,
compares Python/Solidity commitments and calldata, executes local transfers, and
checks the resulting receipt with the Python verifier. It tests wrong-chain and
missing-token deployment, allowance, invalid recipients/amounts/expiry, false/
reverting/malformed/no-return/fee-bearing token behavior, reentry and replay.
Random local accounts are discarded; no operator keys are read or printed.

Generated ABI/bytecode/compiler settings and runtime hash are written to ignored
`integrations/aevum/artifacts/QDayInvoicePayments.json`. These are reproducible
build artifacts, **not deployed contract addresses or genuine Aevum receipts**.
EDR's native test API is pinned at 0.26.0; review the adapter when upgrading it.
The CI job repeats clean installation, audit and local contract checks and retains
the compiler output separately from Python test evidence.

Dependencies are pinned in the optional local test lock: OpenZeppelin Contracts
5.6.1 (MIT), ethers 6.17.0 (MIT), EDR 0.26.0 (MIT) and solc-js 0.8.39 (MIT).
No OpenZeppelin source was copied; its original notices remain in the installed
package. The `tmp` 0.2.7 patch override addresses the compiler wrapper's vulnerable
dependency. Earlier Ganache/Hardhat tool experiments failed audit and were removed;
the final clean lock audits with zero known vulnerabilities at this checkpoint.

## Internal dispatch reservation — implemented, not activated

`integrations/aevum/router_dispatch.py` adds a separate version1 reservation
boundary. Initialize both invoice stores in one authoritative SQLite file, then
use `RouterDispatchReservations(bound_store).reserve(invoice_id, actor_id, policy)`.
The actor and policy must come from trusted server authentication/configuration;
this internal method does not authenticate a user or obtain financial consent.

The method reads persisted invoice terms under `BEGIN IMMEDIATE`, rejects
nonpending/review/historical/expired invoices, and records the exact canonical
plan and complete router policy before returning calldata. Concurrent identical
requests reuse one plan; changed router, code pins, confirmation requirement or
actor cannot replace it. Unknown schema, missing guards, malformed identity
history and corrupt retained records fail closed. Persistent SQL guards prevent
same-ID alternate bound/legacy writes, deletion and SQLite replacement. An early
bound-adapter check avoids unnecessary RPC; triggers close its final write race.

Expiry does not release the reservation: a released plan may already have been
signed or sent. `inspect` revalidates immutable retained terms and returns only
reservation metadata, including after expiry. It never supplies payment calldata
or labels a payment settled. No release, receipt journal or fulfillment occurs.
No hosted migration or public route calls this code.

The policy must meet the current store instance's confirmation floor on every
reserve, including retries after restart. **This is not a shared policy epoch**:
a stale process with older settings can still return its original permitted plan.
Uniform authoritative configuration or a persistent policy-version mechanism is
required before activation. Distinct invoice IDs/business orders and independent
SQLite files are not coordinated. This prototype uses local SQLite, not the
platform PostgreSQL schema. [Cloud Run local files do not persist when an instance stops](https://docs.cloud.google.com/run/docs/container-contract#file_system): migrate the
authoritative journal to durable storage and verify recovery before any hosted
payment activation. Raw `payment_plan` remains a pure helper, so a
future public route must not expose it while bypassing reservation.

## PostgreSQL journal — implemented internally, not activated

The new [independent PostgreSQL journal](QDAY_POSTGRES_JOURNAL.md) provides a
shared policy epoch, unique canonical business-reference slot, immutable plan
reservation and retained receipt observations. It passes isolated database,
concurrency and process-exit tests with synthetic chain responses. This repairs
those limitations inside one PostgreSQL journal; it does not migrate or unify
legacy SQLite history, resolve platform ownership or grant settlement authority.
No public route or hosted schema uses it yet.

## Activation gates — still unfinished

1. Obtain and review the real tUSD8 implementation/source and whether it can
   upgrade. Runtime code hashes alone cannot attest a proxy's implementation or
   storage changes. The read-only observed hash is not an independently reviewed
   code pin. Do not automatically trust a hash returned by the node being checked.
2. Review the contract independently, approve a testnet deployment, record exact
   build/creation receipt/address and confirm published runtime code. No payment
   contract address is currently configured or invented.
3. Connect the PostgreSQL policy/reservation/observation journal to authoritative
   server order identity, a complete settlement workflow and cross-store/rail
   transaction consumption. Perform a reviewed durable hosted cutover rather
   than running independent SQLite/PostgreSQL authorities. The local SQLite
   adapter remains per-process-policy scoped; no journal currently records
   signing/broadcast or authorizes settlement. Never rewrite old review states.
4. Bind actor/merchant/quote and payer wallet ownership, trusted RPC and router
   version server-side. Resolve ambiguous dispatch before offering a fresh plan.
5. Build buyer-visible network/account/amount/expiry review. Handle rejected
   approvals, existing nonzero allowances, exact-amount approval, pending receipts,
   safe retries, interruption and restart. The public site intentionally has no
   wallet payment control until these gates pass.
6. Perform explicitly approved Aevum testnet payments and reorganization/recovery
   checks, retain genuine correlated evidence, then finish the judge workflow.

The final network observation confirmed chain 44005, token code present and
`decimals() == 6`; it is connectivity/metadata evidence only. A trusted RPC remains
a trust boundary; this is not a cryptographic proof of consensus. No sponsor
settlement or QDay submission readiness is claimed.

See [current status](STATUS.md), [acceptance registry](ACCEPTANCE_MATRIX.json),
[ERC-20](https://eips.ethereum.org/EIPS/eip-20) and
[OpenZeppelin SafeERC20](https://docs.openzeppelin.com/contracts/5.x/api/token/erc20).
