# Inspect a buyer’s private quote check

Start with the [30-second local preview](assets/local-consent.mp4). The catalog, buyer and agent are test fixtures. The browser, site logic and database are real. Use the [local commands](TEST_REPORT.md) for an independent run. No Terminal 3 key is needed.

1. Open the buyer’s reservations. The fixture holds one item at USD 12.50. Select **Review private budget consent**. Confirm merchant, SKU, amount, quote reference, agent fingerprint and expiry.
2. With the consent box empty, try to save. The form stays open. Press Space on the checkbox, Tab to **Save consent**, then Enter. A saved choice survives reload. The screen explains why the comparison is unavailable. [Desktop](assets/consent-desktop.png) · [Mobile](assets/consent-mobile.png)
3. Choose **Withdraw consent**. The choice closes. The [browser test](../../../../tests/e2e/test_terminal3_review.py) also checks a lost response, prevents external traffic and reads back the unchanged unpaid state. The [route tests](../../../../tests/integration/test_terminal3_review_postgres.py) reject another buyer, staff access and a stale review from a different login.
4. Read the [component tests](../../../../integrations/terminal3/procurement-vault/tests/) for above-limit, below-limit, mismatched subject and changed quote cases. These use a controlled host. The [dispatch tests](../../../../tests/integration/test_terminal3_dispatch_postgres.py) distinguish a withdrawn unsent job from an attempt with no reply.

The website stores consent only. A positive comparison is sensitive and cannot trigger checkout. [Provider evidence](LIVE_EVIDENCE.md) and [release criteria](FINAL_RELEASE_GATE.md) explain what still needs to be demonstrated remotely.
