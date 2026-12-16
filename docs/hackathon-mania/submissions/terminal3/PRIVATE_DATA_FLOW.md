# What crosses each boundary

| Data | Where it belongs | Disclosure rule |
|---|---|---|
| Quote, buyer and inventory hold | Merchant records and authorized shopper session | Only server records can establish the fixed quote commitment. |
| Budget and policy | Owner-controlled preparation and the owner's attested private map, once approved | Never send the threshold in a prompt, screenshot, receipt, support message or audit export. |
| Subject, tenant, agent and grant | Verified site binding and attested host context | The caller cannot assert a different subject through request fields. |
| Commitment and eligibility | One authorized comparison | Treat the returned boolean as sensitive. It cannot authorize checkout. |
| Correlation and accounting | Restricted PostgreSQL ledger | Request identifiers, digests and bounded cost allow reconciliation. Keep the policy out of the journal. |

A local withdrawal prevents subsequent disclosure. Removing provider-side data is a separate owner action using `forget`. Before a pilot, verify revocation, the retention period, map ownership and backups with the operator. The [component design](../../TERMINAL3_PROTECTED_PROCUREMENT.md#useful-operation-and-privacy-boundary) specifies the ABI and capabilities.
