# Scoped shipping security review

## PostgreSQL persistence checkpoint —54e06f8

A new explicit PostgreSQL backend reuses the existing grant/dispatch policy and
passes58 focused checks (96.70% selected lines+branches), independently reviewed
with17 adapter and10 actual PostgreSQL checks. [Store, role, migration and recovery
contract](../../TELEGRAPH_POSTGRES_STORE.md). Read contexts cannot write; all policy
writes share the same lock; restricted login and schema checks fail closed.

This supersedes the local-file-only implementation limitation below for isolated
backend testing. Hosted wiring/canonical legacy-hold cutover, restricted roles,
actual restore/monitoring acceptance and receipt verification remain unpassed.
Full new-source regression passes1,913/5 opt-in live skips/38warnings,88.74% lines.
[Exact evidence](../../evidence/telegraph_postgres_2026-11-29.json).
No public route or paid execution is enabled.
The earlier shipping-only source/results below remain historical evidence.

Reviewed source `690d814`; ECC native payment-security, TDD, security-review and
verification guidance applied. This is a scoped review, not a whole-platform
security certificate or authorization to run a payment.

An independent reviewer first identified missing intent scope in the proposed
design: reusing an old price grant for shipping would expand its approved purpose.
The implementation adds explicit shipping scope, migrates old grants as price-only
and checks scope inside the shared reservation and dispatch transactions.

The reviewer then reproduced uppercase URL schemes/addresses and Unicode line
separators passing the first label validator. Eight added tests failed at616fea1;
the final validator excludes URL delimiters and Unicode separators, retains
international place names and describes labels accurately as untrusted input.
Semantic truth or absence of prompt instructions cannot be proven from a label.
No model output can grant spending authority.

## Executed review

- Root broader synthetic regression:317 passes;257/273 lines and96/108 branches
  covered across the three changed modules (92.65% combined,94.14% lines,
  88.89% branches).
- Independent final selection:161 passes, no remaining material scoped findings.
- Independent additional synthetic probes: wrong transport key produced zero HTTP
  calls; grant-intent mutation rejected; failed additive payload migration rolled
  back new scope/trigger and preserved an existing30,000-unit hold. These were
  inline reviewer probes, not additional retained test files.
- Reviewed negative boundaries: price-to-shipping grant reuse, route/weight/cap
  substitution, cross-actor/merchant access, key mismatch, canceled/expired/revoked
  requests, cross-intent dispatch, concurrent shared ceiling and restart replay.
- Compilation, whole-project Ruff, dependency consistency and diff checks pass.
  Full regression and its exact limits are recorded separately in the main
  [test evidence](../../TEST_EVIDENCE.md).

## Open release risks

No accepted receipt verifier/account-payer mapping, typed result contract,
reviewed actual paid HTTP wiring, explicit real-user consent flow or genuine paid
execution is claimed. The SQLite budget is local to one ledger file, not multiple
workers with separate copies. Public controls stay disabled. Current local source
is unpromoted; no new candidate CI is claimed. Merchant inventory, operating gates
and historical secret revocation require their own acceptance.
In particular, the experimental local SQLite ledger must not be treated as a
durable shared ledger on Cloud Run's instance filesystem.

[Independent receipt research](../../evidence/telegraph_receipt_trust_2026-11-29.json) ·
[Implementation](IMPLEMENTATION.md) · [Release gate](FINAL_RELEASE_GATE.md).
