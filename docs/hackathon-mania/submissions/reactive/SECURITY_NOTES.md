# Security and operational limits

Three receipt legs and reviewed runtime hashes must agree before dispatch. An
actor ID/manifest is internal configuration, not authentication. Approved current
merchant owner/operator authority and an expiring bounded grant are checked before
claim and publication. Provider retries are zero. Immutable history and monotonic
daily usage prevent ordinary maintenance from resetting replay/cost protection.

The local operating extension adds retained revocation epochs and checks exact
SKU versions/provider/model transactionally at claim and publication. A durable
operating-grant cutover fences older in-memory workers. Direct restricted LOGIN
roles may UPDATE only inert lock markers on merchant identity/catalog records;
authority and inventory writes are rejected. These database checks have actual
isolated PostgreSQL regressions, not hosted-role acceptance.

Discovery is bounded and cannot replace the three-leg verifier. One shared
500-read/900-second soft budget must wrap discovery and both verification passes.
The offline deployment planner's maximum execution gas excludes L2 data surcharges;
no signing should be enabled before surcharge-aware preflight, exact wallet
approval and a durable unknown-send journal. New independent review remains open.

The origin event remains an unverified signal. Model text is untrusted content
and must be escaped when rendered. No automatic buying or catalog mutation exists.
Policy/grants must roll out coherently across workers; one authoritative retained
database and restricted roles are required. Public RPC trust, proxies/runtime
review, soft deadlines, operator resolution of uncertain claims, monitoring,
hosted restore and genuine execution remain operational/evidence gates.

See [full security boundaries](../../REACTIVE_WORKFLOW.md). This local review does
not certify production deployment or authorize wallet spending.
