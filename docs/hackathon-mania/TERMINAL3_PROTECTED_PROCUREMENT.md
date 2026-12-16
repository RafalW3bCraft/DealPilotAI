# Terminal 3 private procurement gate

See the [16 December candidate](submissions/terminal3/README.md) for the consent UI, remapped component build, controlled dispatch and current external gates.

2026-11-29, `hackathon-mania`. **Implemented and locally tested; not deployed,
not an enabled protected agent workflow, and not submission-ready.** Actual
organization/private-agent provisioning is recorded separately in
[the setup evidence](evidence/terminal3_provisioning_2026-11-28.json).

## Useful operation and privacy boundary

A buyer can prepare a private budget policy for one existing, unchanged,
buyer-approved inventory hold. `commerce/terminal3_procurement.py` checks actual
quote ownership, approved merchant, active/versioned product, held inventory,
exact price/quantity/currency, expiry and absence of an existing order under the
existing inventory lock order. It computes the canonical quote commitment from
server records, including buyer, organization and immutable snapshot. Staff may
inspect orders but cannot prepare another buyer's private budget policy.

The returned policy contains the fixed quote total/currency/commitment, private
integer budget, selected agent DID and a validity window ending at the earlier
quote/hold expiry. Re-preparing unchanged inputs yields identical bytes even in a
later second: `valid_from_secs` uses immutable quote creation time. This is private
input for owner review, not a public response or an authenticated DID mapping.
The helper creates no stock hold, order, delegation, account or payment.

The Rust TEE component stores that policy under **host-supplied subject DID +
quote commitment**, in `z:<actual tenant DID>:procurement-policy`. On `check`, the
agent supplies only the commitment. It cannot change the amount, ask arbitrary
thresholds, name another subject or extract a private budget. It receives exactly
`allowed` and `quote_commitment`. A false decision can prevent an unsuitable
recommendation; a true decision never authorizes a purchase or wallet action.
The quote is fixed, so this interface does not expose an arbitrary threshold
oracle. Owner-chosen policies and the disclosed boolean are still sensitive.

| Export | Contract enforcement |
|---|---|
| `store` | Direct self call only; strict bounded JSON; canonical commitment/agent; integer money; supported two-decimal currency; at most1h window; identical retries allowed, conflicting replacement denied |
| `check` | Current host time; actual subject row; exact pinned authenticated agent; delegated function list exactly `check`; constant quote; no private values in response |
| `forget` | Direct self call only; exact quote key; missing row is safely repeatable |

The entry point ignores request `context` and `user-profile` for authority. It
uses only `host:tenant/tenant-context@2.0.0` for subject, authenticated actor,
delegation, function set and cluster time. Anonymous, inconsistent and cross-user
contexts fail closed. Even an accidentally broad grant cannot let an agent store
or delete a policy. Local native harnesses are synthetic; the real node must
independently enforce member/org delegation too.

The decoded component imports tenant-context and kv-store2.4.0 plus the exact
standard WASI0.2.6 interfaces allowed by `scripts/verify_t3_capabilities.py`.
It imports no HTTP, payment or host logging capability. WASI stderr exists from
Rust's standard library; the implementation does not log policy values. No
claim is made against a malicious namespace administrator changing map ACLs.

## Build and reproduce locally

Prerequisites: Rust1.91.1 with rustfmt/clippy/wasm32-wasip2, Node22, the pinned
Python environment, and a disposable `dealpilot_test` PostgreSQL database for the
preparation tests. Never load a production database into these fixtures.

```sh
cd integrations/terminal3/procurement-vault
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
bash ../../../scripts/build_terminal3_component.sh
cd ../../..
npm ci --prefix integrations/terminal3 --ignore-scripts
npm audit --prefix integrations/terminal3 --audit-level=low
npm test --prefix integrations/terminal3
PYTHON_DOTENV_DISABLED=1 python -m pytest -q tests/integration/test_terminal3_procurement_postgres.py tests/security/test_t3_component_capabilities.py
```

With independently installed pinned wasm-tools1.240.0:

```sh
wasm-tools validate integrations/terminal3/procurement-vault/target/wasm32-wasip2/release/dealpilot_procurement_vault.wasm
wasm-tools component wit integrations/terminal3/procurement-vault/target/wasm32-wasip2/release/dealpilot_procurement_vault.wasm > /tmp/dealpilot-procurement.wit
python scripts/verify_t3_capabilities.py /tmp/dealpilot-procurement.wit
```

CI verifies published binary hashes before using wasm-tools and cargo-audit0.23.0,
builds with the lockfile, checks capabilities and audits RustSec advisories.
Native test results, decoded WIT, audit and compiled component are retained as
**local build evidence**, never as a deployed contract address or runtime proof.

## Accepted confidential transport is mandatory

`confidential_transport.mjs` now wraps the actual full SDK5.44.1
`createAttestedTlsFetch`. The default inspector cannot send an opaque agent key
through raw global fetch. Node is required because browsers cannot inspect peer
certificates; browser fallback is explicitly refused. Only the fixed official
Testnet `/api/discover` POST path is allowed. There is no invoke path here.

The SDK verifies nonce, certificate SPKI binding, quote report data and hardware
measurement against a signed trust anchor before relaying a credential. It pins
the TLS key and may perform one fresh attestation on a rotated pin before sending
bytes. That is not a retry of a protected business operation. TLS-key verification
does not independently prove cluster membership, contract ownership or permission.
Synthetic SDK/fetch injection always stays labeled synthetic.

The manifest runs in a fixed isolated Node worker with no inherited environment
or Node injection flags. Its fetch permits only a credential-free GET of the
fixed official manifest, no redirects,8s network signal and64KiB streamed body
cap. The parent terminates the worker after10s, on failure and after completion;
SDK stdout/stderr are consumed privately. Its128MiB V8 old-generation setting is
**not a total RSS/native/WASM memory bound**. Independent stalled-body testing
confirmed worker termination closes its outstanding connection.

`T3N_MIN_MANIFEST_VERSION` must be a persisted, previously verified positive
manifest version. A blank or invalid floor fails closed. The loader retains a
same-process high-water too and rechecks concurrent responses before accepting
them: an older signed result cannot finish after a newer accepted result. The
operator must persist/advance the verified floor across process restarts; the CLI
does not silently edit configuration or trust a browser-supplied floor. Never
copy an unverified number as a claim that a manifest was accepted.

**Current genuine result:** the new credential-free SDK wrapper accepts the
signed manifest but refuses confidential transport. A separate public TLS quote
request returns HTTP400, `tls-attestation is answered only over TLS`, on the
public Testnet ALB. No agent credential was loaded or sent. Keep this failure
visible; do not use plain TLS, unsafe trust, a different unverified host, developer
impersonation or a token fallback to present a successful protected agent run.
The provider must serve a verifiable attested endpoint before this path activates.

The following credential-free reproduction does not load `.env`, authenticate,
invoke a contract or spend credits. Run it only when diagnosing a changed endpoint;
do not repeatedly retry the unchanged failure. Supply an independently accepted
manifest floor from your retained evidence, never a guessed version.

```sh
node --input-type=module - VERIFIED_MANIFEST_VERSION <<'JS'
import {createConfidentialTransport, transportEvidence}
  from './integrations/terminal3/confidential_transport.mjs';
const floor = Number(process.argv[2]);
try {
  const transport = await createConfidentialTransport({minimumManifestVersion: floor});
  const response = await transport('https://cn-api.sg.testnet.t3n.terminal3.io/api/discover', {
    method: 'POST', redirect: 'manual', headers: {'content-type': 'application/json'},
    body: JSON.stringify({method: 'whoami'})
  });
  console.log(JSON.stringify({http_status: response.status, ...transportEvidence(transport),
    authenticated: false, protected_contract_called: false}));
} catch {
  console.log(JSON.stringify({accepted: false, error_category: 'confidential_transport_unavailable',
    agent_key_loaded: false, protected_contract_called: false}));
  process.exitCode = 1;
}
JS
```

A 401 response after verified attestation would establish transport only, not
agent authentication or a useful workflow. For provider investigation, the
sanitized November 29 diagnostic is HTTP 400, request ID
`868bf9b7-5bfe-4563-94fd-5ba5c6c1b415`, SDK 5.44.1, official Testnet host, with
`tls-attestation is answered only over TLS`. No support message has been sent.

## Next engineering and operator gates

1. Implement/review explicit website-account ↔ actual subject/agent/tenant
   linking and consent. Email strings, configuration DIDs and org membership are
   insufficient. The namespace owning the contract may differ from the agent org.
2. Prepare a reviewed registration plan from the exact source/component hash,
   supported host ABI and owner tenant. Record numeric contract ID, version,
   descriptor/code provenance and rollback. Configure the private map's readers
   and writers to that contract ID only; inspect pre-existing ACLs without
   replacing someone else's entries. No deployment occurred here.
3. Obtain explicit operator approval for registration/metered Testnet execution,
   exact credit cap and narrow delegation. `check` needs no external profile
   scopes or hosts; never grant `store`, `forget`, wildcard functions or egress to
   the agent. Provisioning alone grants none of this. No transfer or grant was
   performed here, and no secret budget was uploaded.
4. Resolve accepted confidential transport; recheck actual identity, exact
   contract version/descriptor, member/org permissions, expiry and revocation
   before execution. Verify deployed code/ABI/map ownership independently.
5. Bind the [internal dispatcher](../../commerce/terminal3_dispatch.py) to a
   genuine attested adapter. The PostgreSQL journal now reserves the maximum cost
   and resolves ambiguous outcomes by lookup. Verify the provider can bind a
   receipt to the same request, contract, identity, credit cap and quote.
   The controlled adapter exercises local behavior only.
   [Migration, rollback and recovery](submissions/terminal3/LOCAL_ACCEPTANCE.md)
6. Run a genuinely useful permitted agent check and recommendation using authentic
   merchant data. Retain sanitized request/response/usage and revocation/denial
   evidence, then review hosted activation, UI, operations and reproducibility.

## Genuine adoption and submission

No real user has used this protected procurement feature; no adoption count is
claimed. Setup, diagnostic reads, synthetic tests and repeated automated calls
are excluded. After the actual useful workflow is working, invite permissioned
users, record their consent and actual completed tasks, and reconcile organization
SDK credit/unique-DID evidence with application analytics. The official
`SessionUsageReportClient.getOrgUsageReport` exposes a signed report; independent
signature/signer/window verification and privacy-safe export still need code.
Its reporting status or base64 payload alone is not verified adoption. Avoid
publishing personal DIDs/data or credentials without an appropriate basis.

The grant's traction/visibility scoring cannot be fulfilled by onboarding or
fabricated activity. Demo/video/social/form links and eligibility remain separate
requirements. See [submission state](submissions/terminal3/README.md).

## Official sources and reuse

- [Write the contract](https://docs.terminal3.io/developers/adk/get-started/walkthrough/write-contract)
- [Build](https://docs.terminal3.io/developers/adk/get-started/walkthrough/build-contract)
- [Register and map ACLs](https://docs.terminal3.io/developers/adk/get-started/walkthrough/register-contract)
- [Scoped invocation](https://docs.terminal3.io/developers/adk/get-started/walkthrough/invoke-contract)
- [Trust verification](https://docs.terminal3.io/developers/adk/tips/verify-trust-anchor)
- [Activity](https://docs.terminal3.io/developers/adk/tips/get-activity-log)

The source of truth was official Markdown when the browser tool could not read
these pages. Host WIT and the entry-point pattern are adapted from
[agent-vault-starter](https://github.com/Terminal-3/agent-vault-starter/tree/1c133f9035ed92db793daef0ce464beb87608014).
The Rust crate preserves Apache-2.0 LICENSE/NOTICE, unmodified vendored host WIT
and explicit modification notices. It does not reuse that starter's bank/KYC
record or arbitrary private-data question workflow. Local synthetic fixtures
remain tests; they are not authentic merchant inventory or customer activity.
