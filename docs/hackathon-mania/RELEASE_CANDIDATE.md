# Verified staging candidate — public accounts and payments gated

- Application source: `9f304734293126b5a6effc1812fd5c9cd96185d2`.
- Branch: `hackathon-mania`; canonical path `/home/watcher/work/DealPilotAI`.
- Runtime/test Python: 3.13.5. CI targets 3.14; exact candidate CI is not run.
- Dependency lock SHA-256: `5e15f1fd3a146ffaa8df99f180b0a0b1fff5568b77dcb34f0fb49d6b83eea732`.
- Full local suite: 874 passed, 6 skipped, 26 warnings, 86.13% line coverage.
  Dedicated PostgreSQL evidence-ledger test: one additional pass separately.
- Cloud Run: `dealpilotai-staging-00011-zum`, us-central1, 100% traffic.
- Image: `sha256:0ee811e4cc6aaefda4dc43408214487b9eb0a147b981c7d19c36a552059d4ceb`.
- Hosting version: `ad2a47f09080f8f1`; release `1795766901865000`.
- URL: https://ifdeal.tech ; ordinary mobile Chromium root/shop 200, no page
  errors, no horizontal overflow, stable CSRF. Empty catalog returns 409 guidance.
- Service and revision maximum instances: one. This is not a dollar spending cap.
- Rollback: `dealpilotai-staging-00006-tej`, image
  `sha256:27760c0ffc7bdbff20281332d6b61c5e71bc264813e89bb186af97a9c3bd9d52`.
- Hosted platform migrations: not applied. Core legacy schema remains; platform
  003–006 were validated in disposable SQLite/PostgreSQL only.
- Hosted flags: shopper, merchant and platform accounts off; sponsor/payment
  features remain gated. Public-account activation is not approved by this report.

A no-traffic predecessor was rejected after it exposed repository fixtures. Its
review tag was removed. The corrected runtime prohibits non-demo JSON loading/
seeding. Legacy staging inventory requires audit; records were not erased.
A cached Firebase 404 was diagnosed with a fresh-query control and resolved by
a new Hosting release, followed by an ordinary-URL mobile browser check.

The Firebase session role contains only `firebaseauth.users.createSession` and
`firebaseauth.users.get`. Its binding is confirmed, not an authenticated-user
workflow proof. Existing-account email verification was confirmed read-only.

Independent security review, real shared-session login, guest cutover and
principal quotas, authentic merchant data, tenant financial lifecycle, hosted
recovery, historical credential revocation and exact CI remain open. Five live
opt-in sponsor tests were not executed in this run; no sponsor settlement or
submission completion is claimed. See BLOCKERS.md and the machine-readable
`evidence/platform_candidate_2026-11-27.json`.
