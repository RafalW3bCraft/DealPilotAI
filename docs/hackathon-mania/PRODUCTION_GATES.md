# Release gates — current platform

| Gate | Present evidence | Remaining requirement |
|---|---|---|
| Shared browser session | SQLite and real isolated PostgreSQL lifecycle/concurrency tests; provider credentials encrypted server-side | Real user/provider session exchange; reviewed rollout of tested principal quota/guest cutover; independent review and activation |
| Merchant publishing | Account-double HTTP tests and actual database approval/isolation checks | Intended owner bootstrap, authentic merchant data and hosted verification |
| AI | One genuine Featherless request against isolated test catalog returned expected SKU/price with no fallback | Real merchant catalog and full deployed workflow; quotas are request caps, not a dollar budget |
| Community/support | Local route and mobile-browser isolation, XSS, retry and moderation tests | Privacy/retention/abuse operations, exact-candidate review and rollout |
| Database upgrades | Additive migration checksum/repeat/concurrency tests on SQLite and PostgreSQL | Local dump/restore passed; hosted backup/restore and approved migration deployment remain |
| Financial operations | Merchant-bound immutable quotes and unpaid holds; PostgreSQL contention, expiry/replay, FK and mobile checks; payment controls preserved | Independent review, recipient/order/payment binding, capture/stock consumption, ambiguous recovery, refunds/disputes and explicit live-payment approval |
| Operations | Correlation logs, bounded requests and existing health endpoints | Cleanup schedule, monitoring/alerts, incident owner, restore/recovery runbooks exercised |
| Release candidate | Local tests and dependency audit | Exact candidate CI and independent review; anonymous deployed mobile/browser checks passed, account workflows remain gated |
| Hackathon entries | Historical eligibility research and local adapters | Each sponsor's actual required runtime/transaction evidence and complete submission artifacts |

The platform is not yet merchant-pilot-, live-money-production-, or
hackathon-submission-ready. Test fixtures and prepared artifacts are not real
customers, adoption or submitted entries.
