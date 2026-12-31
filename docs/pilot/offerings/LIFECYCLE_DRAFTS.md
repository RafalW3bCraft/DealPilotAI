# Account and service workflow draft assets

These two original MIT resource kits are available free through the local
application's `/tools` library. The fixed download allowlist verifies each ZIP's
reviewed SHA-256 before serving it; no account or payment is required. This is a
local application change, not evidence of a hosted rollout.

The separate commercial service catalog entries remain unpublished drafts. No
merchant listing, account, customer request, financial transaction or adoption
claim has been created. The free kits complement the existing public resources
in this directory and are not exclusive content.

| Draft | Proposed evaluation value | Files provided |
|---|---:|---|
| Support Request Organizer | USD 5.00 | Request worksheet, case tracker, guide, MIT notice |
| Service Requirements Workbook | USD 7.00 | Service brief, deliverables table, guide, MIT notice |

These values are review hypotheses, not approved prices or a payment offer.
They do not apply to the free `/tools` downloads or grant exclusive access to
the templates.
[JSON](lifecycle-drafts.json) and [CSV](lifecycle-drafts.csv) use the canonical
`CatalogProduct` schema. Both entries are services with `active=false`,
`accepting_orders=false`, and `stock=0`. Do not classify digital material as
physical inventory to use goods checkout. Service requests remain `UNPAID` in
the existing implementation. A completed service or support conversation does
not prove a payment, refund, shipment or return.

The deliverable is only the supplied editable Markdown/CSV files and license.
There is no staffed support, merchant representation, eligibility decision,
automatic refund, live price research, hosting or delivery deadline. The operator
must confirm rights, commercial terms, capacity and any later delivery channel
before considering publication. No response time or outcome is promised.

## Local evaluation

- [Support kit source](kits/support-request-organizer/README.md) and
  [ZIP](bundles/dealpilot-support-request-organizer.zip).
- [Service kit source](kits/service-requirements/README.md) and
  [ZIP](bundles/dealpilot-service-requirements.zip).
- Free local application downloads:
  `/tools/support-request-organizer/download` and
  `/tools/service-requirements/download`.
- [Four synthetic personas](../../../tests/fixtures/pilot-personas.json) and
  [real account handoff](../../../tests/fixtures/README.md).
- Run `.venv/bin/python -m pytest tests/commerce/test_pilot_draft_assets.py -q`
  from the repository root. It validates JSON/CSV through application schemas,
  imports drafts only into a temporary SQLite database, checks tenant authority,
  and proves the drafts cannot create service requests.

Any later import uses the normal authenticated merchant preview/import, under
the merchant's own approved organization, after checking SKU/version conflicts.
These files contain no import automation or publication switch.
