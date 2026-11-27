# Executable roadmap — 2026-11-27

Current deployed application: `d6e5c80`, revision `dealpilotai-staging-00016-zew`.
This is a working staging checkpoint, not overall completion. Sizes below are
relative engineering estimates; account/organizer response times are unknown.

| Priority | Next acceptance | Size | Dependency / verification |
|---|---|---|---|
| 1 | Verify/review the implemented principal quota and one-time guest cutover | Small | 39 focused account checks and 913 full-suite checks pass; deployed mobile checks pass; independent review pending |
| 2 | Coordinate legacy guest cutover at activation | Operator + verification | Migration 007; explicit at-most-seven-day deadline, guest-data audit and replay-safe journal retention |
| 3 | Real Firebase sign-in and secure hosted activation | Medium | Operator-held credentials, independent ingress/auth review, managed migrations and verified-UID owner bootstrap |
| 4 | Authentic merchant goods/services and owner approval | Operator + small verification | Owner supplies real descriptions, rights, prices and availability; no fabricated products |
| 5 | Legacy staging inventory audit and hosted recovery | Medium | Read-only audit and managed backup before any correction; preserve historical records |
| 6 | Review/test new tenant quotes and unpaid holds; implement order/payment recipient binding next | Large remaining | 29 focused checks and the full suite pass for new holds; independent review pending. Do not attach payment to unpaid-only expiry |
| 7 | Refund/dispute/fulfillment operations, monitoring and retention | Large | Supported provider operations, operational policies and authorized sandbox evidence |
| 8 | OpenMinion final output compatibility | Medium | Sanitized SDK finalization diagnostics/local provider fixture; stop unchanged real retries |
| 9 | Telegraph paid intelligence | External + engineering | Account/network/asset mapping, authenticated consumption receipts, bounded authority and explicit spend authorization |
| 10 | Reactive origin → reactive → callback → AI | Large + external | Current Omni interface, approved funded testnet transactions and correlated evidence |
| 11 | QDay invoice payment | Large + external | Invoice-specific chain binding, wallet consent and genuine Aevum verification |
| 12 | Terminal 3 and AlgoBharat | External + engineering | Real ADK account/runtime and adoption; named eligible regional event and official x402 implementation |
| 13 | CMC submission eligibility and artifacts | Organizer + operator | Originality/campaign ruling, real feature demo and approved submission-linked social post |

BCH remains outside active submission readiness without organizer late-entry
acceptance. See ELIGIBILITY_MATRIX.md for dated source context rather than
assuming an open window. Do not repeat completed research without a changed
dependency or a specific unresolved rule/API question.

Before any account activation: review Firebase provider-side password policy,
revocation/device behavior, privacy and moderation operations. Local logout is
not global Firebase revocation. Remote exact-candidate CI and historical
credential revocation confirmation remain release gates.

Resume from STATUS.md, ACCEPTANCE_MATRIX.json, BLOCKERS.md and TEST_EVIDENCE.md.
Implement one criterion with a failing regression, focused verification, review
and evidence before starting the next. Never describe pending engineering as
only an external-credential blocker.
