# Private procurement pilot

**Proposed user.** A merchant buyer who needs to check a supplier quote against an approved confidential budget. The merchant wants an auditable yes/no decision while keeping the budget out of the shopping model, storefront and support logs.

**Pilot release gate.** An operator verifies the provider's attested transport and component identity, reviews the exact grant and credit cap, and authorizes a sandbox run with a synthetic budget. Record the allowed invocation, a denied request, withdrawal and recovery evidence. Obtain operating approval before inviting a real buyer. [Protected workflow](../../TERMINAL3_PROTECTED_PROCUREMENT.md) · [Provider support draft](PROVIDER_SUPPORT_DRAFT.md)

**Onboarding journey.** Invite one consenting procurement team. Have its buyer choose a fixed quote, review the purpose and expiry, bind their identity through the supported identity proof, and authorize only the comparison. Show the buyer the decision, request reference and how to withdraw permission. Offer a support contact through the existing merchant support channel. Ask whether the decision helped them approve or decline a quote, and whether the privacy explanation made sense.

**Measurement.** For the grant period, reconcile successful protected invocations against sponsor activity receipts and scoped agent permissions. Count consenting external participants by distinct verified DID across sessions. Deduplicate retries by the local request and provider audit references. Exclude staff, QA, synthetic fixtures and repeat sessions by the same participant from the unique-user count. Report credit consumption from sponsor records. Obtain permission for testimonials and redact public identifiers from screenshots. Keep private budgets, raw DIDs and credentials out of the public report.

| Grant evidence | Current acceptance |
|---|---|
| Independent users and retention | No verified external-user evidence available |
| Protected decisions for an actual pilot | No verified provider execution available |
| Grant-period external credit usage | No reconciled figure available |
| Visibility | Existing social copy is a draft. Public impressions and engagement require actual platform evidence. |

The organization and test agent provisioned in November are integration evidence. Record actual pilot observations only after the privacy, access and operator gates pass. [Provisioning evidence](../../evidence/terminal3_provisioning_2026-11-28.json)
