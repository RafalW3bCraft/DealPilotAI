# Production and submission gates

| Gate | Current evidence | Still required |
|---|---|---|
| Accounts and sessions | Real hosted sign-in/read/owner/moderation/logout on 75b1eb7; full current source contracts; opaque cookie/CSRF/revocation and SDK loading through Hosting | Fresh-user hosted verification/recovery exercise, device/account lifecycle and pilot operating procedures; real password login not repeated on 00033; account implementation unchanged |
| Merchant catalog | Approved publishing, CSV/version/tenant tests; managed schema and verified owner deployed | Authentic offerings, real merchant application/approval/publication, selected primary storefront |
| AI | Genuine sample-model runs; shared inference quotas; popup/backend empty-catalog guidance | Actual merchant catalog and useful deployed recommendation; quota is not a dollar spending cap |
| Community and support | Reviewed isolation/XSS/retry/moderation contracts and browser journeys; public routes deployed, owner access real | Actual merchant conversations and moderation operating/retention procedures |
| Database | Backup 1795799821307; managed migration 003–009 and startup verification; local recovery/race tests | Hosted restore/recovery drill, cleanup schedule and monitoring |
| Payments and fulfillment | Tested recipient/quote/idempotency/reconciliation/hold invariants and manual lifecycle | Authentic recipient, authorized provider capture/webhook/restart evidence, refunds/disputes/shipping and live-money approval |
| Affiliate referrals | Reviewed Creators adapter, durable five-hour cache/expiry/quotas and tests | Approved credentials/site/marketplace access, genuine products and monitored hosted worker |
| Release | Source 45d30c7 full local/CI/secret/dependency checks; no-traffic preflight and 100% promotion; compatible rollback 00030 | Ongoing monitoring/incident operations and operator confirmation of historical credential revocation |
| QDay reservation | Local same-ID immutable plan reservation, strict observation and 205 tests; separate-process SQLite recovery | Authoritative hosted durable policy/dispatch/receipt/settlement journal, shared policy epoch/order mapping, wallet ownership, authorized deployment and actual payment |
| Hackathon entries | Track packages and historical genuine evidence where explicitly named | Eligibility/access/publication decisions and each mandatory sponsor runtime/transaction result; no entry is ready |

Limited account staging is available. Merchant-pilot, live-money production and
hackathon submission readiness remain separate and incomplete. Runtime readiness
200 does not prove any of those levels. No adoption/revenue/payment is fabricated.
See [release candidate](RELEASE_CANDIDATE.md) and [current status](STATUS.md).
