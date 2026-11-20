# Implementation checkpoint, 2026-11-20

This is a foundation increment, not completion of the approved multi-integration
plan or permission to onboard paying merchants. Registration is user-confirmed
for every named event. Eligibility, access and submission readiness remain separate.

## Branch and baseline

`hackathon-mania` was fast-forwarded to `787666bfc50102588a1d2bb510aa5d894a767ea9`.
The previous work is merged into `main`; main and the host-share checkout were
preserved. Baseline: 287 passing, eight skipped, 80.89% coverage, excluding browser
checks. Node 22.23.5 is available. Playwright 1.64.1 Chromium revision 1248 was
installed during implementation; browser execution is now available. Older
statements that Node or browser execution are unavailable are superseded.

## Implemented in this increment

- Merchant organizations, individual password accounts, single-use invitations,
  owner/operator/viewer memberships, hashed revocable session tokens, CSRF-protected
  account APIs and internal owner provisioning. Tenant-scoped catalog APIs support
  atomic imports, exports, optimistic edits and audited stock adjustments.
- Telegraph persisted actor/merchant/workflow grants with explicit aggregate
  allowance, expiry and revocation. Atomic budget reservation precedes a single
  durable signing transition. Idempotency collisions reject changed requests.
  Ambiguous signed attempts retain budget and cannot trigger another signature.
  Settlement and delivery have separate states. Legacy paid claims remain on disk
  but are returned as unverified without settlement evidence.
- Both x402 and Telegraph receipts must correlate, then an independent verification
  adapter must approve settlement. The production builder has no such adapter;
  it fails before signing. Sponsor spending defaults disabled. No genuine sponsor
  settlement occurred. Asset-budget results filter USD catalog products without
  modifying catalog-controlled checkout prices.
- CMC stable asset IDs, exact/fresh quotes, cache/coalescing and rate-limit backoff,
  with a disabled-by-default merchant panel. A live authenticated BTC reference returned on 2026-11-20; campaign-specific eligibility has not been independently verified.
- Cortensor strict structured selection and observed catalog-tool traces, with
  server-generated quotes. Echo and arbitrary SKU mentions cannot count as model
  execution. A genuine model run is still missing.
- Aevum payer/time/network/token/recipient/confirmation checks, concurrent claims
  and retained canonical RPC evidence. This is transfer verification, not proof
  of invoice-specific intent; the new service is not exposed for checkout.
- Legacy PayPal checkout atomically reserves inventory with attempt creation,
  retains reservations through ambiguous outcomes, and releases on confirmed
  failure/cancellation. Fulfillment state is separate from payment state.
- Additive inventory/fulfillment migration, evidence ledger, typed integration
  boundaries, and managed project-local ECC Cursor adapter with hooks disabled.

## Material remaining implementation

The isolated identity/catalog domain is not yet a complete invited-merchant MVP.
Legacy products, quotes, orders, PayPal records, events, inventory and audit paths
are still the single legacy merchant domain. Do not attach individual merchant
sessions to that global portal or enable multi-merchant checkout until migration
and authorization cover every domain service and background worker. Shared-token
legacy access is not pilot authority. Invitation revocation/issuer changes, pilot
UI/onboarding, distributed login throttling, and deployment remain unfinished.

Telegraph needs production independent chain/consumption verification, verified
payer-to-signer binding, request/receipt provenance, and durable delivery recovery.
Its current budget ledger is SQLite only; a PostgreSQL implementation is required
before the pilot profile. Aevum needs wallet authorization and invoice-specific
on-chain binding, shared replay authority and reorganization reconciliation.

AlgoBharat, Reactive, Terminal 3 and Anna implementation gates remain unfinished;
no custom x402 headers or simulated SDK claims were substituted. BCH implementation
is gated on mandatory rules. Gensyn remains excluded pending a meaningful eligible
commerce-evidence fit. No submission package is marked ready.

## Parallel work and review

One coordinator and three workers were used. Initial patches were applied in
isolated worktrees, tested by the coordinator, reviewed and committed before
landing. Worker sessions had no callable tools; their reviews are explicitly
source/design reviews, not independent execution. Cross-review identified the
Aevum invoice-binding gap and requirements around tenant scope, signing crash
boundaries, tool provenance and rate-limit handling. Exact final verification is
recorded in the evidence report; earlier test totals are checkpoints only.

## Recovery and subsequent hardening

After tracked files were deleted from the main working directory, `git restore`
recovered the tracked paths at the checked-out `main` revision while preserving the
`.env.example` modification. The implementation worktree and branch history remained
intact. The host-share checkout is owned by a different account and could not be
restored by this user. Git cannot recover untracked local databases from a commit;
previous local `commerce.db` and `evidence-ledger.sqlite3` files were not found in
`/home/watcher/work` during the recovery check. No claim is made that their data was
restored; use a verified backup if those local files held needed information.

An independent review found that a PayPal buyer's cancel redirect did not prove
that the remote order was voided. Checkout now holds inventory in review unless
PayPal reports the matching order `VOIDED` without captures; the UI describes the
uncertainty. A later valid capture can be reconciled. Regression tests also ensure
invalid asset budgets are rejected before any provider call, repeated requests bind
shopping context, post-signature uncertainty returns an owned review attempt, and
CMC API keys are not forwarded across redirects. The standalone Telegraph chain
adapter is not connected to spending because chain verification does not authenticate
provider consumption receipts. Invitation provenance and owner revocation are added;
existing pending invitations without issuer provenance fail closed.

## Reconstructed Git history and inventory guard

The previous writable clone was replaced, losing local branch refs and commit
objects. Surviving implementation files were copied to a new `hackathon-mania`
worktree and committed from baseline `787666b`; original unpushed commit IDs and
exact-tree evidence cannot be reconstructed. The original files remain preserved.
One surviving local SQLite commerce database was copied with the SQLite backup API.
Its observed contents were catalog records, with no quote, order, capture or event
rows. The older evidence ledger could not be found.

A fail-closed inventory drift check and audited internal reconciliation were added
for the legacy checkout. This is not tenant-scoped inventory: catalog file changes
and database reconciliation are not one atomic operation, so a stale in-flight
snapshot can race a catalog update. Keep the invited-merchant pilot disabled until
one tenant-scoped authoritative stock ledger and atomic updates are implemented.
Legacy shared-token authority is limited to the explicitly labeled demo; individual
accounts are not granted access to the global merchant dashboard.

A later independent test reproduced a stale in-process catalog reader accepting two
reservations for one current unit. The drift check alone cannot serialize a JSON
catalog change with a database reservation. Accordingly, `/checkout/start` is
blocked outside demo mode until an authoritative tenant-scoped inventory service
exists. The internal legacy reconciliation also refuses balances that have consumed
stock; it is not a general restock mechanism. Global `/api/stats` and `/api/deals`
are blocked outside the demo until tenant-scoped views exist. Existing PayPal return,
webhook and reconciliation paths remain available for prior sandbox orders.
