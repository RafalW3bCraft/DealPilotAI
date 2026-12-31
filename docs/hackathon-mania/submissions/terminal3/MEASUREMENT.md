# Reconcile permissioned pilot activity

## Independently match SDK activity

Use [the SDK reader](../../../../integrations/terminal3/activity_review.mjs) only in a restricted operator process with a previously authenticated, attested reviewer session. It has no login, credential loading or public route. The operator must verify reviewer authority, deployment version, consent and the grant window before a read. The current release has no connected reviewer session.

```js
const result = await reviewActivity(client, {actor, org, reviewer, contract, start, end},
                                    pilotKey, approvedProviderRows)
```

Use the approved agent, organization and reviewer DIDs, the exact deployed contract identifier, integer Unix seconds and a 32-byte Buffer for the HMAC key. Supply only authorized candidate references in memory. Use SHA-256 of the lowercase 64-character SDK entry hash as ASCII for `activity_digest`, HMAC-SHA256 of the canonical `on_behalf_of` DID as UTF-8 for `subject_hmac`, and the integer floor of `timestamp_ms / 1000` for `executed_at`. Keep the input key private and clear it afterward.

The [activity API](https://docs.terminal3.io/developers/adk/tips/get-activity-log) can return partial pages and substring matches. The reader resends filters on each inclusive cursor, checks exact identity, operation, subject, time and outcome, and requires the final null cursor. A timeout, ambiguous result or incomplete scan yields no totals. Use a shorter elapsed window if the 50-page bound is reached. The result only confirms matches in the supplied session. Activity logs cannot establish billing, consent, the component version or an independent customer. Continue with the two-source review below before reporting any figure.

**No participant data was used to develop this check.** The [offline reconciler](../../../../scripts/terminal3_adoption.py) accepts two independently prepared extracts. It compares them without connecting to a provider or database. A match alone cannot establish authenticity, applied grants, adoption or grant eligibility. The [adoption report](ADOPTION_REPORT.md) stays unmeasured until an authorized reviewer checks the underlying records.

## Before running

1. Confirm the reporting window with the organizer. Use an elapsed interval in UTC, including the start and excluding the end. Verify the deployed component, organization, agent, grant history and measurement permission. Keep the raw evidence in an approved restricted location.
2. Check the operator's authenticated dispatch and consent records against **independent** sponsor activity and billing records. Use only successful protected comparisons with a recoverable provider reference, authenticated user attribution, exact integer charge and verifiable link to the application request. Failed calls, uncertain charges and conflicts require separate operational review. Do not copy missing facts from the application into provider data. If the provider cannot support these links, stop and report the metric as unavailable.
3. Prepare the two JSON Lines files below from the same restricted scope. Use a per-pilot secret in the approved export environment to compute HMAC-SHA256 over each canonical verified participant DID. Apply exactly the same convention to both sources. Do not use plain hashes, the agent DID or the site account as a substitute for a verified participant. Never export signing keys, contact details, credentials, budgets, raw DIDs or actual comparison decisions.
4. Exclude anyone who did not authorize this processing. Recheck permission before release and regenerate the input after any withdrawal, across both sources and the entire affected history. Classify internal and test operations separately. The program cannot infer who operated an identity or detect fabricated extracts.

## Extract contract

This is a local interchange format. It does not imply that Terminal 3 exposes these fields or provides a particular receipt API. Use one deployment per run. Both sources must use the same reviewed unit for credits. Do not round or estimate charges. Values labeled as digests are 64 lowercase hexadecimal characters.

| Both files | Meaning |
|---|---|
| `request_id` | Original 32-character lowercase hexadecimal application request reference. The provider record must be traceable to this reference through authenticated evidence. |
| `subject_hmac` | Participant pseudonym computed above, 64 lowercase hex characters. |
| `deployment_digest` | SHA-256 of the reviewed deployment descriptor identifying the environment, component bytes, version, tenant and agent. |
| `evidence_digest` | SHA-256 of the same authenticated evidence represented in the dispatch journal and independently checked in the provider extract. |
| `charged` | Nonnegative integer verified credit units. Never substitute a reservation or infer cost from an unrelated change in balance. |

| Application only | Meaning |
|---|---|
| `commitment` | Unique quote commitment digest. |
| `cohort` | `external`, `staff`, `qa`, `automated` or `synthetic`. Only external comparisons count. |
| `measurement_consent` | Boolean indicating permission to include this comparison. A stale or missing permission cannot be reported. |
| `outcome` | `completed` for a released authorized comparison, regardless of whether the quote fit the budget. A `withheld` result is excluded. |
| `reserved` | Positive integer credit limit for this request. |
| `consented_at`, `claimed_at`, `recorded_at`, `expires_at` | Integer UTC Unix seconds for consent, dispatch claim, receipt recording and authority expiry. |

| Provider only | Meaning |
|---|---|
| `operation` | Must be `check`. |
| `executed_at` | Verified execution instant in integer UTC Unix seconds. |
| `activity_digest` | SHA-256 of a unique authenticated provider activity reference. |

## Run and interpret

Keep both files outside the checkout in a private directory. Each must be an owner-only regular file with mode 600, without links. Limit each record to 4,096 bytes including its newline and each file to 8 MiB. The command below expects local variables containing file paths, the reviewed deployment digest and timestamps in `YYYY-MM-DDTHH:MM:SSZ` format.

```sh
python scripts/terminal3_adoption.py \
  --application "$APP_EXTRACT" --provider "$PROVIDER_EXTRACT" \
  --deployment-digest "$DEPLOYMENT_DIGEST" --start "$REPORT_START" --end "$REPORT_END"
```

- Exit 0 returns review-only aggregate totals. Identical retries count once. Both execution and release must fit the reporting interval. Returning participants have eligible activity on two or more distinct UTC days. Credit units cover matched external comparisons only.
- Exit 1 withholds all totals on invalid input, conflicting retries, duplicate quote or proof across different requests, unmatched references, identity mismatch or inconsistent charges. Investigate the source records before trying again.
- Exit 2 reports `unmeasured` and a null aggregate if no comparison qualifies. This cannot establish zero real usage.

Every emitted report sets `publishable` to false. Keep outputs private until an independent reviewer checks attribution, source signatures, completeness, permission and small-group disclosure risk. Do not sum unique participant counts across deployments. Never use fixture totals in grant materials.

For verification without provider access, run `PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/commerce/test_terminal3_adoption.py`. These tests use synthetic data exclusively.
