# Scoped security and release review

ECC verification-loop, security-review and production-audit guidance is applied
to packaging. This is a scoped review, not whole-platform security certification.

Controls represented: server-owned quotes and tenant authorization; verified
session/CSRF; wallet proof separate from consent/transaction approval; exact
chain/token/amount/recipient/expiry; runtime/receipt/block checks; replay protection;
atomic receipt/stock; uncertainty retention; separate fulfillment permissions;
default-off checkout and no server-held signing in this flow.

## Evidence hygiene

Label synthetic-chain/identity screenshots clearly. Do not publish test signing
keys, passwords, cookies, Firebase email links, private config or full network
captures. Wallet addresses are public review inputs. Label build SHA256 pins
distinctly from actual transaction hashes.

The draft manifest is intentionally not activatable. A generated sample
organization UUID does not prove an existing approved database organization.
Sample merchant/catalog text does not establish a registered company or real stock.

## Activation still requires

Real deployment/runtime verification, actual organization/product/version and
merchant terms, token/policy review, candidate backup/restore/migrations/restricted
roles, explicit activation approval, genuine wallet payment/receipt/restart proof,
monitoring and compatible recovery. Public checkout stays off. No real-money,
refund/dispute or physical fulfillment capability is certified by local tests.

See [exact executed checks](TEST_REPORT.md) and [remaining gates](SUBMISSION_CHECKLIST.md).
