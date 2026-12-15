# Inspect the private quote check

A buyer has a confidential limit. The merchant needs a decision for one quote. The operation should disclose only eligibility and the quote commitment. The agent cannot change the amount or move funds.

1. Start with the [data flow and component build](../../TERMINAL3_PROTECTED_PROCUREMENT.md). Read the Rust [workflow cases](../../../../integrations/terminal3/procurement-vault/tests/) for an under-limit quote, an over-limit quote, the wrong subject and a changed commitment.
2. Run the [PostgreSQL and SDK commands](LOCAL_ACCEPTANCE.md#reproduce-the-local-consent-checks) against a disposable database. [Dispatch tests](../../../../tests/integration/test_terminal3_dispatch_postgres.py) show why an expired, unsent check costs zero while a timeout retains its full reservation.
3. Compare the [build and test record](../../evidence/terminal3_candidate_2026-12-15.json) with the [credential-free attestation result](../../evidence/terminal3_public_preflight_2026-12-15.json). The local checks exercise a controlled adapter. There is no remote private decision to replay yet.

No customer, account credential or private budget is needed for this review. A live demonstration must pass the [release gate](FINAL_RELEASE_GATE.md) first.
