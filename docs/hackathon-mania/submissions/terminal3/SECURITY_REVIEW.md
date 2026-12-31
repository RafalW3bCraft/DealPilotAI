# Private procurement security review

| Failure | Protection | Verification |
|---|---|---|
| Browser substitutes a buyer or quote | Reload buyer, merchant, inventory hold, amount, currency and commitment inside the domain lock. | [Fixed quotes](../../../../tests/integration/test_terminal3_procurement_postgres.py) |
| Consent withdrawal or changed grant | Recheck authorization before disclosing the result. Keep a verified charge even when withholding the decision. | [Consent](../../../../tests/integration/test_terminal3_consent_postgres.py) and [dispatch](../../../../tests/integration/test_terminal3_dispatch_postgres.py) |
| Duplicate calls or lost replies | Journal a one-shot reservation and permit only read-only reconciliation. Distinguish expiry before send from unknown delivery. | Concurrent requests, interrupted worker and migration replay exercised in PostgreSQL. |
| Broad delegation or budget extraction | Owner-only storage and removal. Exact check-only grant and fixed quote. Never expose the raw limit to the model. | Native Rust tests with synthetic host assertions. Provider ACL enforcement is pending. |
| Replaced component or unexpected response | Compare the release digest before loading and require only the decision and matching commitment on success. | [Pinned local component test](../../../../tests/integration/test_terminal3_component_postgres.py) refused changed bytes. A clean export reproduced the reviewed binary. |
| Inflated participant or credit figures | Reject duplicate evidence, unmatched references, inconsistent charges and ambiguous records. Exclude synthetic and internal cohorts. | [Reconciliation tests](../../../../tests/commerce/test_terminal3_adoption.py) use synthetic data. An independent reviewer must validate the underlying records and permission to publish. |
| Unverified node or manifest | Refuse credentials until trust and attested transport succeed. | Controlled Node tests and [real HTTP 400](../../evidence/terminal3_public_preflight_2026-12-16.json). No certificate bypass. |

The decision is itself sensitive. Avoid exposing arbitrary amounts for repeated comparison. The application has no production authorization adapter or grant to write private policies. Grant only the reviewed component and tenant map permissions. The [operator guide](OPERATIONS_GUIDE.md) describes safe shutdown and recovery.

## 16 December review and regression fixes

| Finding | Correction and evidence |
|---|---|
| A second login for the same account could confirm an old review | Before the fix the request returned HTTP 200. The signed review is now session-specific. [Regression](../../../../tests/integration/test_terminal3_review_postgres.py) expects HTTP 409. |
| A change between claim and attempted send could leave stale authority | Migration 021 adds a durable send phase. [Tests](../../../../tests/integration/test_terminal3_dispatch_postgres.py) cover authority changes, hold cancellation, expiry, recovery races and an interrupted sender. The external adapter still has to enforce the same bounds at execution. |
| The original review omitted the merchant, and an unavailable history table could obstruct ordinary reservations | Display the server-owned merchant. Preserve cancellation controls with an explicit history warning. Consent writes still fail closed. |
| An owner session could change during delegated reads | [Controlled SDK tests](../../../../tests/commerce/terminal3_owner.test.mjs) exercise session continuity, timeouts, replay and mismatched owner bindings. They cannot prove remote identity or grant enforcement. |

Independent reviews covered the journal, transport and site integration. A verified attested adapter, restricted production roles, an effective organization grant and protected request receipts remain release blockers.
