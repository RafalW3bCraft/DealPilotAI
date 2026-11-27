# Release gates — current platform

| Gate | Present evidence | Remaining requirement |
|---|---|---|
| Shared browser session | SQLite and real isolated PostgreSQL lifecycle/concurrency tests; provider credentials encrypted server-side; operator-led real local Firebase session exchange/read passed at 15:07 UTC | Hosted forwarding/logout/revocation; reviewed rollout of tested principal quota/guest cutover; real hosted activation |
| Merchant publishing | Account-double HTTP tests and actual database approval/isolation checks | Intended owner bootstrap, authentic merchant data and hosted verification |
| AI | One genuine Featherless request against isolated test catalog returned expected SKU/price with no fallback | Real merchant catalog and full deployed workflow; quotas are request caps, not a dollar budget |
| Community/support | Local route and mobile-browser isolation, XSS, retry and moderation tests | Privacy/retention/abuse operations, exact-candidate review and rollout |
| Database upgrades | Additive migration checksum/repeat/concurrency tests on SQLite and PostgreSQL | Local dump/restore passed; hosted backup/restore and approved migration deployment remain |
| Financial operations | Tenant sandbox recipient/order binding, authoritative receipt GET checks, exactly-once stock consumption, ambiguous recovery and manual fulfillment independently reviewed; real local PostgreSQL races and Chromium with doubles | Authentic merchant/recipient approval, genuine capture/webhook/restart evidence, refunds/disputes, shipping/negative-outcome operations and explicit live-money approval |
| Affiliate offers | Reviewed API contracts/cache/expiry, local PostgreSQL/Chromium and one genuine bounded AI topic selection | Approved Creators credentials/site/marketplace/use access, real catalog response, deployed monitored worker and cleanup |
| Operations | Correlation logs, bounded requests and existing health endpoints | Cleanup schedule, monitoring/alerts, incident owner, restore/recovery runbooks exercised |
| Release candidate | Local tests and dependency audit | Exact-source remote CI passed; scoped independent source/ingress review and anonymous mobile/browser checks passed. Real authenticated workflows and remaining operations gates are still open |
| Hackathon entries | Historical eligibility research and local adapters; two genuine OpenMinion sample-model runs and Cortensor preparation package | Cortensor video review/publication and controlling destination; remaining sponsors' actual runtime/transaction evidence and complete submission artifacts |

The platform is not yet merchant-pilot-, live-money-production-, or
hackathon-submission-ready. Test fixtures and prepared artifacts are not real
customers, adoption or submitted entries.
