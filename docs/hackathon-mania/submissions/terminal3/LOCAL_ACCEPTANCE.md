# Private budget check release gate

> Historical checkpoint. See the [16 December report](TEST_REPORT.md) for the current migration, release bytes, browser verification and test totals.

**15 December 2026 UTC.** A buyer can record or withdraw site consent for one fixed quote in the local PostgreSQL domain. The integration still needs verified website-to-DID binding, scoped T3 delegation, attested transport and an actual protected decision. Migrations 018 through 020 have run only in disposable PostgreSQL tests.

| Area | Verified implementation | Remaining gate |
|---|---|---|
| Quote and consent | The service locks and rechecks an unchanged buyer-owned hold, quote amount, currency, agent, commitment and expiry. Concurrent confirmations return one receipt and audit event. Revocation works after expiry, price change or rotation. A receipt always returns `invocation_authorized=false`. [Domain](../../../../commerce/terminal3_consent.py) · [Migration 018](../../../../migrations/018_terminal3_quote_consents.sql) | Bind an authenticated T3 principal to the website account, verify org membership and actual delegation. Expose the UI only with a reviewed operating scope. |
| SDK read boundary | Overbroad permissions and invalid host timestamps fail the read-only check. [SDK boundary](../../../../integrations/terminal3/sdk_boundary.mjs) | Verify the same boundaries in an authorized protected session. |
| Component | Rust 1.91.1 passed format, Clippy and 16 workflow tests. Locked release build for `wasm32-wasip2` passed validation and decoded-WIT import/export checking. SHA-256 `26851536f3f1489f7d2d7d5a644361647b7daf49d576be492e05e6a3bbf6fea9`. [Architecture and commands](../../TERMINAL3_PROTECTED_PROCUREMENT.md) | Obtain deployment authorization and verify deployed component identity, ownership and ACLs. |
| Identity and transport | Prior org/agent provisioning is recorded. On 15 December the public, credential-free TLS-attestation preflight returned HTTP 400. [Evidence](../../evidence/terminal3_public_preflight_2026-12-15.json) · [Support draft](PROVIDER_SUPPORT_DRAFT.md) | Obtain a supported attested route. Reverify the hardware quote before sending credentials or private test input. |
| Execution and adoption | The internal dispatcher verifies local consent and handles uncertain delivery with a controlled adapter. | Website-to-DID verification, attested adapter, approved credit limit, actual allowed and denied invocation, provider activity evidence, consented external users and grant metrics. [Pilot design](PILOT_AND_ADOPTION.md) |

## Controlled dispatch on 15 December

Commit `249acf8` adds [the dispatcher](../../../../commerce/terminal3_dispatch.py) and [migration 019](../../../../migrations/019_terminal3_dispatch.sql). Apply `migrate_consents(engine)` then `migrate_dispatch(engine)` explicitly to a disposable PostgreSQL database. Revision `c70a76b` also applies [migration 020](../../../../migrations/020_terminal3_unsent.sql). The command below passed 52 cases with 98.10% combined coverage. The [controlled adapter](../../../../tests/integration/test_terminal3_dispatch_postgres.py) simulates access verification and authenticated receipts. No public route invokes the dispatcher.

The operator configures a lifetime cap per agent and a maximum cost per check. A committed claim reserves the maximum before sending. Only the original claimant can record `unsubmitted` when expiry occurs before the first call. No charge or receipt is attributed to the provider. A timeout or lost worker leaves the claim uncertain and blocks new calls by that agent. Use `reconcile(actor, quote_id)` for read-only lookup. A verified receipt must match the original request, authorization binding, quote and cost limit. Expiry or withdrawal withholds the decision even if a charge can be accounted for. If the provider cannot verify an outcome, keep the reservation and investigate the request ID. Roll back by disabling the caller and retaining the ledger for reconciliation.

Before deployment, verify the live adapter can enforce the credit cap, prove the authenticated DID and organization, check the exact delegation and component, and recover a receipt by request ID. A local consent alone grants no provider permissions.

## Earlier layer checks

Local source `ef29ff4afc5ed74af0f1f1598ed6453d9fecbe89`. All 43 tests across the consent and procurement PostgreSQL suites, component capability parser and policy suite passed. Selected coverage on the two Python procurement/consent modules was 100% combined line/branch. The SDK's 54 controlled Node tests passed, with 97.26% line and 89.25% branch coverage. Native tests passed in the pinned offline build. These scopes exercise different layers and must not be added together as protected executions.

## Reproduce the local consent checks

Start with the [existing build instructions](../../TERMINAL3_PROTECTED_PROCUREMENT.md). Configure `TEST_POSTGRES_URL` only for the repository's disposable PostgreSQL test database. The fixtures initialize an isolated schema. Run from the repository root:

```sh
PYTHON_DOTENV_DISABLED=1 python -m pytest -q \
  tests/integration/test_terminal3_consent_postgres.py \
  tests/integration/test_terminal3_procurement_postgres.py \
  tests/integration/test_terminal3_dispatch_postgres.py \
  --cov=commerce.terminal3_consent --cov=commerce.terminal3_procurement --cov=commerce.terminal3_dispatch \
  --cov-branch --cov-fail-under=85
npm test --prefix integrations/terminal3
```

The migration is explicit and additive. A same-checksum repeat is idempotent. A pre-existing untracked table or checksum mismatch stops the transaction. Keep site consent local until DID association, private-data ACLs, attested execution, revocation and the operator's deployment gates have all been reviewed.

## Dependency verification

The 13 December dependency audit identified a high-severity advisory in `ws@8.21.0` transitive through ethers. The audit initially reported three affected nodes for that one advisory. Commit `69e9e07` changes the ethers transitive resolution to the vendor's patched `ws@8.23.0`. The Terminal 3 SDK and client pins are preserved. A fresh locked installation, one loopback WebSocket message round trip, all 54 SDK tests, and a second npm audit passed. The final npm audit reported zero known advisories. [Reviewed advisory](https://github.com/advisories/GHSA-37g9-w4hg-h9qr)

The [grant draft](SUBMISSION_FORM.md) is available for internal review. Protected execution and external-user evidence must be supplied before release.

## Build and dependency review on 15 December

[Candidate evidence](../../evidence/terminal3_candidate_2026-12-15.json) records the isolated rebuild and lockfile hash. Node 22.23.5 passed 54 tests with zero npm advisories. Rust 1.91.1 passed formatting, Clippy, 16 native cases, the locked WASI build, wasm-tools validation and the decoded capability check. The earlier cached component is excluded.

Cargo Audit 0.23.0 flagged serde_json 1.0.154 under [RUSTSEC-2026-0649](https://rustsec.org/advisories/RUSTSEC-2026-0649.html), [0650](https://rustsec.org/advisories/RUSTSEC-2026-0650.html) and [0659](https://rustsec.org/advisories/RUSTSEC-2026-0659.html). The lock now uses 1.0.157 and replaces three yanked serde 1.0.229 packages with 1.0.230. Rechecking all 37 locked dependencies against the same advisory database returned zero vulnerabilities and warnings.

## Restore rehearsal

Test revision `6fd1dfd` exercises an unresolved claim and a completed negative decision under migration 019. After migration 020 both retained their original amounts and the completed row retained its evidence digest. A PostgreSQL 17 custom-format schema dump was restored with `pg_restore --exit-on-error --single-transaction` into a separate disposable database. Both dispatch rows, two consents, ten migration records and nine audit rows matched before and after replaying the migration. The exercise used synthetic records. The hosted database and its recovery plan were outside this test.
