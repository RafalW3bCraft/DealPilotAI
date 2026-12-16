# DealPilotAI

Governed AI commerce for merchant products and manually fulfilled services, with account ownership, merchant approval, public discussions and private merchant support.

**Recorded hosted release (30 November 2026):** source `4d943dc`, Cloud Run `00044-ber`, serving
https://ifdeal.tech. All seven exact-source CI jobs pass; local regression:
1,983 passed /5 live-provider opt-in skips,88.87% line coverage. Free original
[DealPilot Tools](https://ifdeal.tech/tools) downloads are available. CMC parsing
and response limits are hardened; public payments remain off.
[Release, evidence and remaining gates](docs/hackathon-mania/HOSTED_RELEASE_2026-11-30.md).

**Current local work (12 December 2026):** [account and order assistance](docs/SMART_ASSISTANCE.md)
adds private buyer-owned status, guarded cancellation, and merchant-reviewed
return/refund requests at `/assistant`. An accessible help icon connects commerce
pages to these tools. The local `/tools` library now has five original free kits;
two additional commercial service drafts remain unpublished. No real user accounts
or merchant inventory were generated. Shopping AI remains catalog-grounded;
account actions use deterministic server checks and cannot execute payments.

**Hosted acceptance:** the earlier staging account/session/owner/logout checks
passed, but they do not verify this newer code. On 12 December anonymous HTTPS
checks timed out from the verification environment; Cloud Run's control plane
still reports `00044-ber` ready with 100% traffic. Current public HTTP, catalog and
AI behavior therefore remain unverified. No new deployment or payment activation
occurred. See [current status](docs/hackathon-mania/STATUS.md),
[activation history](docs/hackathon-mania/HOSTED_ACCOUNTS_2026-11-27.md) and
[test evidence](docs/hackathon-mania/TEST_EVIDENCE.md).

On November 27, operator-led real Firebase login established a local server session.
Separately, the optional OpenMinion advisor completed two real model-backed runs
against an isolated sample catalog on source `87dddde`. See the
[Cortensor reproduction package](docs/hackathon-mania/submissions/cortensor/README.md).
These results do not publish merchant inventory or complete a hackathon submission;
limited hosted account activation is recorded separately.

## Toggle Wars — Track 01

The optional [recommendation transparency experiment](docs/hackathon-mania/submissions/flagsmith/README.md)
uses the official Flagsmith Python SDK and a self-hosted Experimentation warehouse.
It compares existing recommendation cards with a server-calculated budget panel;
quote creation is the conversion. Explicit activation, pseudonymous identity,
CSRF, durable deduplication and conservative uncertain-outcome handling preserve
commerce controls. The isolated evaluation uses synthetic catalog data and
clearly labelled deterministic ranking; it does not enable payments or publish
merchant stock. [Current evidence and remaining submission gates](docs/hackathon-mania/STATUS.md)
are authoritative. A working local experiment is separate from hosted production
and other sponsor submissions.

## Platform workflow

Verified accounts apply for a merchant store at `/workspace`. The platform owner reviews applications at `/owner`. Approved merchants publish their own catalog; the same database records feed the storefront and AI. Shoppers can request a service, ask public questions at `/community`, and contact the merchant privately through `/messenger`. Service fulfillment is independent of payment settlement.

See [account assistance](docs/SMART_ASSISTANCE.md), the
[API index](docs/API_REFERENCE.md) and [security boundaries](docs/SECURITY.md)
for the local candidate's contracts and release limits.

An optional [QDay Testnet invoice workflow](docs/hackathon-mania/QDAY_WALLET_CHECKOUT.md)
connects held goods quotes to wallet-control proof, exact buyer consent, separate
wallet approvals and server-verified settlement. It defaults off and is not
enabled on the hosted site. Local signature/PostgreSQL/browser tests use synthetic
wallet transactions; reviewed deployment, real merchant terms and genuine payment
evidence remain activation requirements.

An optional [Reactive commerce advisor](docs/hackathon-mania/REACTIVE_WORKFLOW.md)
correlates reviewed origin/Lasna/callback receipts before a scoped, durable AI
job. Replay, quota, revocation, result integrity and database restore are tested
locally. The [private local operator profile](docs/hackathon-mania/REACTIVE_LOCAL_OPERATOR.md)
adds fenced foreground polling, durable correlation progress, a disclosed sample
catalog, an authenticated dashboard and a reviewed-step unsigned wallet journal.
It remains inactive hosted; real deployment/preflight, wallet approval, correlated
transactions and associated genuine inference are required before submission.
The normal Flask app also supports this private history through explicit
`ENABLE_REACTIVE_WORKSPACE` activation and a separate restricted history database
connection. It verifies the shared database/schema and preserves existing account
and merchant permissions; the flag starts no model worker or wallet flow. See the
[activation steps](docs/hackathon-mania/REACTIVE_LOCAL_OPERATOR.md#main-platform-integration-disabled-by-default)
and [scoped production audit](docs/hackathon-mania/PRODUCTION_AUDIT.md).

The optional [Terminal 3 SDK inspector](docs/hackathon-mania/TERMINAL3_SDK_READS.md)
uses the official pinned stateless SDK for identity, descriptor and delegation
reads. Actual SDK/synthetic HTTP tests pass. Separately, authorized Testnet setup
created and verified a real organization and private agent; see the
[provisioning evidence](docs/hackathon-mania/evidence/terminal3_provisioning_2026-11-28.json).
No useful protected invocation, TLS-to-enclave binding or adoption is claimed.
The inspector remains internal and inactive hosted.
A new [private procurement component](docs/hackathon-mania/TERMINAL3_PROTECTED_PROCUREMENT.md)
checks one quote against a private budget, without exposing the budget or
authorizing payment. It builds/tests locally; no protected agent run is enabled.
The default inspector now requires official TLS attestation before sending a key.

Use the [account activation plan](docs/hackathon-mania/ACCOUNT_AUTH_PLAN_2026-11-26.md) and [deployment guide](docs/DEPLOYMENT.md) before enabling this profile. Catalog and account features are disabled by default. The separate tenant sandbox order workflow is implemented and reviewed, but activation requires authentic catalog data, verified identity/recipient binding, managed migrations and genuine provider evidence. See the [order checkpoint](docs/hackathon-mania/TENANT_ORDERS_2026-11-27.md).

## Run locally

See [testing](docs/TESTING.md), [migrations](docs/DATABASE_MIGRATIONS.md) and
[tenant payment recovery](docs/PAYMENT_RECONCILIATION.md) for exact verification
commands and operational limits.

[Access retention](docs/pilot/ACCESS_RETENTION.md) documents the internal bounded
session/quota cleanup, dry-run default, atomic audit and operational prerequisites.
It is not scheduled or executed against hosted data by this checkpoint.

CI tests the complete canonical dependency set on Python 3.13 and 3.14. The deployed platform and a fresh container install were verified with Python 3.13.5; [deployed-source Python 3.14 CI passed](https://github.com/RafalW3bCraft/DealPilotAI/actions/runs/46000463857), with a separate pinned SDK contract job. Newer source checks are recorded in the test evidence above. The repository license is [MIT](LICENSE).

```bash
git clone https://github.com/RafalW3bCraft/DealPilotAI.git
cd DealPilotAI
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install --with-deps chromium
python scripts/run_web.py --offline
```

`requirements.txt` contains all 160 reviewed Python pins, including test tools,
Reactive, QDay, Cortensor and Flagsmith. It is the single maintained dependency
source. For a smaller installation, generate a temporary projection:

```bash
python scripts/project_requirements.py --profile runtime > /tmp/dealpilot-runtime.txt
python -m pip install -r /tmp/dealpilot-runtime.txt -c requirements.txt
```

The runtime projection preserves the original 114 core pins. Add `--profile qday`
to include the optional verifier's 17 additional pins. Docker retains the existing
`INSTALL_QDAY_VERIFIER=true` switch and generates the same projection during its
build. Other available profiles are `dev`, `reactive`, `cortensor`, `flagsmith`
and `all`; every selected profile includes core. Profile membership and versions
are defined together in the canonical file. Historical submission artifacts
retain their original pinned-revision reproduction instructions.

Open http://127.0.0.1:5000/shop. Offline mode ignores `.env`, disables external integrations, labels deterministic recommendations, and supports catalog selection, cart quotes, edits and expiration recovery. Payment is unavailable. No Telegram account, AI key, or PayPal account is needed for this profile.

## Configure real AI and sandbox checkout

```bash
cp .env.example .env
# Edit .env privately; never commit credentials.
python scripts/config_check.py --online
python scripts/ai_smoke.py
python scripts/ai_release_smoke.py
python scripts/run_web.py
```

Legacy merchant dashboards and shared-token access are available only in the labeled demo. Non-demo checkout and global metrics are disabled until tenant-scoped inventory and authorization are complete. Use a private random `FLASK_SECRET_KEY` of at least 16 characters and a durable `COMMERCE_DATABASE_URL` for a configured environment. SQLite is sufficient for the local demonstration; PostgreSQL is exercised by separate integration tests. Set `APP_BASE_URL=http://127.0.0.1:5000` for local browser returns. Remote origins must use HTTPS. The application derives `/paypal/return` and `/paypal/cancel` from this configured origin, never from an untrusted Host header.

For AI, set `AI_PROVIDER=featherless` or `openai`, the corresponding private key, and a model accessible to that account. The staging model verified on November 26 was `Qwen/Qwen3-8B` on Featherless; model access and availability depend on the provider account. `AI_RESPONSE_FORMAT=auto` uses prompt-requested JSON on Featherless and JSON-object mode on OpenAI. The verified Featherless model returned empty content with JSON-object mode; prompt JSON succeeded. Both transports require strict server parsing and catalog validation. Timeouts default to 20 seconds and retries to one.

For reviewed sandbox activation, configure `PAYPAL_CLIENT_ID`, `PAYPAL_CLIENT_SECRET` and `PAYPAL_WEBHOOK_ID` privately. The tenant path additionally needs explicit `ENABLE_TENANT_PAYPAL_SANDBOX`, organization ID and intended merchant ID; setting keys alone does not enable it. Live PayPal endpoints are refused. A sandbox merchant account and a separate sandbox personal buyer account are required. First publish authentic products through an approved merchant. In the enabled tenant workflow, review a quote, approve a hold, prepare a sandbox order, then separately authorize dispatch and provider-approved capture. The legacy online quote route remains blocked; no fictional lamp/organizer catalog is seeded. The legacy `/merchant/login` is limited to demo use. Public merchants use the shared Firebase account and owner-approved workspace. Legacy individual password login remains disabled. Tokens belong in the login form or bearer header, never URL parameters.

AI chooses and ranks SKUs and proposes quantities. Price, currency, availability and displayed commercial facts are server-authored from catalog data. The AI cannot capture a payment. Recommendations are alternatives; the proposed cart is independently checked against the whole budget. Unavailable inference is visibly labeled fallback.

## Recovery and webhooks

Pending orders have bounded automatic checks and manual refresh. Checkout replay returns the existing order reference, including after payment or quote expiry. An uncertain create does not create another payment: the merchant can verify the original PayPal ID against the stored quote and attempt references. Completed funds conflicting with a canceled/failed order remain recorded and visibly require review.

```bash
python scripts/retry_paypal_webhooks.py
python scripts/retry_paypal_webhooks.py --watch --interval 60 --limit 20
```

A genuine webhook requires a public HTTPS forwarder to the local `/webhooks/paypal` endpoint and matching sandbox webhook subscriptions. A simulator or mocked signature is not live evidence. See [integration evidence](docs/release/INTEGRATION_EVIDENCE.md).

## Verify

```bash
python -m compileall -q ai commerce paypal_checkout web core scripts tests
python -m pip check
python -m ruff check .
python -m pytest -q
python -m pytest --cov=ai --cov=commerce --cov=paypal_checkout --cov=web --cov-report=term-missing
python -m pip_audit -r requirements.txt
```

For PostgreSQL concurrency tests, provide `TEST_POSTGRES_URL` pointing to an expendable database named **dealpilot_test**. These tests truncate that database. CI provisions PostgreSQL 17 automatically; local runs without the variable explicitly skip those cases. Browser tests use a fake payment boundary and are not real capture evidence. Exact results and limitations are in the [test report](docs/release/TEST_REPORT.md).

## Product and architecture

- [Architecture and production boundaries](docs/ARCHITECTURE.md)
- [Audit and remediation matrix](docs/release/AUDIT.md)
- [Demo script and recording checklist](docs/DEMO_RUNBOOK.md)
- [Platform operation and verification](docs/PLATFORM_GUIDE.md)
- [Account access and recovery](docs/ACCOUNT_ACCESS.md)
- [Supported Amazon referral feed](docs/AFFILIATE_OFFERS.md)
- [Deployment and rollback](docs/DEPLOYMENT.md)
- [Hackathon development history](docs/HACKATHON_CHANGELOG.md)

![Repaired merchant storefront](docs/screenshots/shop-desktop-repaired.png)

The legacy offline profile uses synthetic catalog fixtures and illustrations. The platform profile uses only merchant-published database records; it never seeds those fixtures into live inventory. Its service requests do not move money, and production payments remain gated.

The supported `/offers` referral feed uses Creators API and an independent five-hour worker; it remains disabled pending approved API credentials and hosted scheduling. It never populates merchant inventory. See the affiliate guide above.

The separate legacy Telegram/Amazon lane is optional. It requires `ENABLE_EXTERNAL_AFFILIATE=true`; scraping additionally requires `DISABLE_UNVERIFIED_AMAZON_SCRAPING=false` and authorization to use the source. It does not turn Amazon items into merchant PayPal products. Legacy bot commands remain available through `python main.py bot` when configured. Web-only startup uses `scripts/run_web.py` and does not initialize Telegram.

The public staging site supports browsing and honest empty-catalog guidance. Catalog-grounded hosted recommendations await authentic merchant publication. Judges can run the disclosed sample OpenMinion example with their own authorized model access. Free complete integration access has not been established for judges. No public demonstration video or hackathon submission is claimed.
