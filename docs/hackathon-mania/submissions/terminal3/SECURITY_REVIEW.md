# Private procurement security review

| Failure | Protection | Verification |
|---|---|---|
| Browser substitutes a buyer or quote | Reload buyer, merchant, inventory hold, amount, currency and commitment inside the domain lock. | [Fixed quotes](../../../../tests/integration/test_terminal3_procurement_postgres.py) |
| Consent withdrawal or changed grant | Recheck authorization before disclosing the result. Keep a verified charge even when withholding the decision. | [Consent](../../../../tests/integration/test_terminal3_consent_postgres.py) and [dispatch](../../../../tests/integration/test_terminal3_dispatch_postgres.py) |
| Duplicate calls or lost replies | Journal a one-shot reservation and permit only read-only reconciliation. Distinguish expiry before send from unknown delivery. | Concurrent requests, interrupted worker and migration replay exercised in PostgreSQL. |
| Broad delegation or budget extraction | Owner-only storage and removal. Exact check-only grant and fixed quote. Never expose the raw limit to the model. | Native Rust tests with synthetic host assertions. Provider ACL enforcement is pending. |
| Unverified node or manifest | Refuse credentials until trust and attested transport succeed. | Controlled Node tests and [real HTTP 400](../../evidence/terminal3_public_preflight_2026-12-15.json). No certificate bypass. |

The decision is itself sensitive. Avoid exposing arbitrary amounts for repeated comparison. The application has no production authorization adapter or grant to write private policies. Grant only the reviewed component and tenant map permissions. The [operator guide](OPERATIONS_GUIDE.md) describes safe shutdown and recovery.
