# Current blockers — 2026-11-28 UTC

## Engineering still required

- QDay now has an internal PostgreSQL journal with shared policy epochs,
  immutable reservations/observations, unique business-reference and transaction
  slots. 42 actual DB cases pass independently. It is not wired to canonical
  platform order/quote/inventory/wallet authority, settlement or legacy cross-rail
  consumption. Hosted cutover/grants/recovery, buyer UI and genuine payments
  remain. Existing SQLite adapters retain their limits. Never promote an
  observation or legacy transfer to paid.
- Telegraph escrow mapping and independently trustworthy paid receipt; deployed
  Reactive origin/event/callback plus real AI; Terminal3 actual SDK; event-specific
  Algorand x402 remain incomplete code plus external access/authorization.
- Core refunds/disputes/shipping, authoritative negative-outcome inventory release,
  hosted backup restore, cleanup scheduling and operational/privacy/abuse procedures.

## Operator / external dependencies

- Catalog is empty. Supply authentic authorized offerings through `/workspace`
  and owner approval; the three approved Creators API credentials remain absent
  for the separate referral lane. Scraped offers are not merchant inventory.
- QDay token implementation review and explicit testnet deployment/payment
  authorization; no payment contract address, wallet signature or genuine transfer.
- Sponsor account/eligibility/originality and submission destinations, genuine
  transaction/runtime evidence, video approval/publication and submission actions.
  BCH deadline passed; no late acceptance. No entry is ready to submit.
- Historical database credential rotation/revocation confirmation.

## Resolved / limited staging only

Public accounts and platform routes are enabled. Real hosted sign-in/owner/logout
passed on 75b1eb7; current 00036 preserves that account implementation and configuration.
Current application 39cb235 passes exact-source CI and runs at ifdeal.tech; no new
password-login repetition is claimed. Runtime readiness200 is not catalog,
settlement or business readiness. Reviewed QDay prototype and inactive PostgreSQL journal code are deployed, along
with merchant guidance and mobile fixes. The hosted journal schema is absent;
payment controls remain off. Old Reactive optional test-tool
vulnerabilities are repaired in fe39fed (included in the current source-only image). Both current local package audits report 0.

See [current status](STATUS.md), [protocol gates](QDAY_INVOICE_PROTOCOL.md),
[release](RELEASE_CANDIDATE.md) and [evidence](evidence/qday_dispatch_2026-11-27.json).
The following snapshots preserve historical diagnostics; statements about disabled
accounts, older deployments or unimplemented prototype files are superseded above.

Historical diagnostics are preserved in [the prior blocker snapshot](../archive/2026-11-27/BLOCKERS_BEFORE_QDAY_PROTOCOL.md).
