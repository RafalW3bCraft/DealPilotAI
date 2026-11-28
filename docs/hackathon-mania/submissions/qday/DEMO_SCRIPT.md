# Invoice Payments walkthrough — awaiting genuine run

This is a recording/reproduction plan, not evidence that these actions occurred.
There is currently no deployed QDay checkout URL or genuine invoice transaction.
Use only a reviewed candidate after the [activation gates](../../QDAY_WALLET_CHECKOUT.md)
pass. Do not record synthetic provider responses as a real wallet payment.

## Prepare

- Confirm event registration, allowed new work, public source and license notices.
- Obtain an approved merchant's authentic goods, distinct public recipient and
  expressly approved test-token price/terms. Test tokens are not real-money revenue.
- Review/deploy the original router on Aevum Testnet, record its actual address
  and runtime pins, and finish the hosted migration/role/restore/cutover plan.
- Use separate verified buyer and merchant sessions. The buyer uses its own
  funded regular wallet; never include a key, seed, login cookie or email action
  link in a recording. No server-held wallet is needed.
- Record the exact source commit, image/revision, public origin and configuration
  fingerprints. The current local test wallet/RPC doubles are not this setup.

## Record one useful flow

1. Explain the product: a merchant-owned quote becomes a verifiable test-token
   invoice while the buyer retains payment authority. The pre-existing Flask,
   identity, catalog and AI application are disclosed dependencies; show the
   event-period QDay additions separately.
2. Open the merchant storefront, select actual published goods and review the
   quote. Show server-owned USD catalog price, quantity, version and expiry.
3. Approve the temporary inventory hold, then open its QDay checkout link.
   Explain that the separately approved tUSD8 amount is not a market conversion.
4. Connect the dedicated wallet on chain44005. Show the readable control
   challenge and approve it. Explain that signing it did not send tokens or
   authorize payment.
5. Review the immutable invoice's payer, merchant, asset, router, exact atomic
   amount/decimals, epoch and deadline. Explicitly consent to obtain instructions.
6. Separately approve exact allowance and pay through the wallet prompts. Show
   the resulting actual transaction hashes. The application should still say
   pending/unverified until authoritative reconciliation succeeds.
7. Reconcile after required confirmations. Correlate the actual router event,
   token transfer, canonical receipt/block and invoice commitment; preserve the
   sanitized server evidence. Show one stock debit. Repeat verification to show
   idempotency without sending another payment.
8. Open `/qday/orders` as the authorized merchant. Show the separate manual
   fulfillment state and audit note. Record only fulfillment actually performed;
   do not claim shipment/delivery merely because a test invoice is paid.
9. Show a safe failure: wrong network or declined wallet prompt. No success
   should appear. Explain uncertain-payment stock retention and manual review,
   rather than deliberately creating an irreversible conflicting payment.

## Preserve qualifying evidence

- Actual router deployment and payment hashes, contract addresses and chain ID.
- Correlated invoice ID, token amount/recipient, block/receipt/confirmation and
  reviewed-runtime evidence, with revision/time/command and limitations.
- Setup instructions, actual demo/video URLs and allowed new-work disclosure.
- Restart recovery and negative-case verification on that candidate.
- Operator-approved publication/submission and genuine confirmation URL.

Keep customer data and secrets out of artifacts. The source test suite and CI
demonstrate deterministic correctness; they cannot replace this genuine run.
