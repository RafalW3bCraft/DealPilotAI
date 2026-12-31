# Smart account and order assistance

The shopping assistant recommends from a merchant's published catalog. The new
account tools at `/assistant` read authoritative account records and perform a
small allowlist of explicitly confirmed actions. Private order data is not sent
to a model, and a model cannot authorize payments, refunds or role changes.

## Shopper journey

1. Register/sign in through the existing verified email account flow. Guests are
   redirected to `/shopper/account`; merely knowing an order ID grants no access.
2. Open **Account & order help** from the workspace navigation or the speech icon
   on commerce pages. The shopping popup also links to private account help.
3. Select one of your own goods orders, QDay orders when enabled, reservations or
   service requests. Merchant/platform roles do not expose other buyers' records
   in this account view. Lists are bounded to20records per type.
4. Check stored status and open the existing secure order page for checkout or
   provider reconciliation. A stored status is not a fresh chain/provider query.
5. For eligible unsent orders/holds or cancellable services, review the record
   and explicitly confirm cancellation. Dispatched/uncertain payments cannot
   release inventory through this assistant.
6. For a paid order, request merchant review of a refund. Returns additionally
   require delivered/completed fulfillment. Enter a reason, confirm sending and
   follow the private Messenger link. No funds or fulfillment states change.

If merchant support is unavailable, use an existing conversation or contact the
platform operator; the assistant reports that no new request was sent. Conflicting
payment evidence returns a review response, never a fabricated PAID result.

## Merchant and owner journey

Authorized merchant staff use existing goods/QDay order pages and Messenger to
inspect work and respond. A request is correspondence, not an approved return,
shipping label or provider-executed refund. Those settlement/operations processes
remain separate acceptance gates. Platform ownership does not silently grant
merchant membership or shopper ownership.

Two additional original resource-kit service drafts and four synthetic evaluation
personas are documented in [draft assets](pilot/offerings/LIFECYCLE_DRAFTS.md).
The commercial catalog drafts are unpublished/non-orderable. The resource ZIPs
themselves are now free local application downloads in `/tools`, without an
account, payment or merchant listing. Each fixed allowlist entry pins the reviewed
archive hash; the proposed commercial draft values do not price these downloads.
No hosted rollout is implied. No Firebase users, customer activity or merchant
delivery commitments were generated. Real users use normal registration; real
staff require verified identity and explicit organization membership.

## API and boundaries

The [API index](API_REFERENCE.md) and [security guide](SECURITY.md) describe shared
request handling and release boundaries. QDay views label catalog reference prices
separately from exact atomic invoice amounts, decimals and test-network chain IDs.

| Route | Contract |
|---|---|
| `POST /api/assistant/help` | `topic`; optionally exact `kind`/`id` for buyer-owned status |
| `POST /api/assistant/orders/<kind>/<id>/cancel` | `consent:true`, current `expected_state`, `version` (null for reservations) |
| `POST /api/assistant/orders/<kind>/<id>/support` | `request_type`, reason, stable `request_key`, `consent:true` |

Kinds: `goods`, `qday`, `service`, `reservation`. Topics: overview, account,
checkout, payment, cancel, return, refund, services. Unknown fields/actions are
rejected. Verified identity, CSRF, shared database quotas and `no-store` responses
are inherited from the platform boundary. Financial execution endpoints are not
exposed through this tool allowlist.

Support conversations/messages use existing durable uniqueness/payload-conflict
checks. Retrying the same key/text after an interrupted response returns the same
request; changing its content under that key fails. A deliberate new key is a new
request. No assistant transcript or order facts are saved in browser storage.

## Activation and verification

Routes register only with the existing protected platform, after its directory,
reservations, orders, services and support are initialized. No new database
migration, provider dependency, payment activation or automatic schema/role grant
is introduced. The isolated Reactive sample does not install these tools.

Tests: `tests/commerce/test_order_assistance*.py`,
`tests/integration/test_order_assistance_postgres.py`,
`tests/e2e/test_order_assistance.py`. Tests use synthetic identities/provider/wallet
boundaries with real local SQLite/PostgreSQL/browser execution. They do not prove
hosted operation, actual settlement, genuine adoption or production readiness.
