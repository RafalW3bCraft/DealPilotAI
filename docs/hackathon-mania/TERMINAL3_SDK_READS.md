# Terminal 3 official SDK read boundary

Implemented optional code, **not an enabled public integration or completed grant
entry**. The official stateless client `@terminal3/t3n-client`0.8.0 is pinned with
integrity in `integrations/terminal3/package-lock.json`; it has no runtime
dependencies. Terminal3's current [reference](https://docs.terminal3.io/developers/adk/reference)
and [member-delegation guide](https://docs.terminal3.io/developers/adk/get-started/member-delegation)
explicitly support this standalone SDK component for stateless callers. The full
SDK5.44.1 is now pinned alongside it for TLS attestation and signed-manifest
verification, resolving the same0.8.0 client through the lockfile. No second
server, Firebase sign-in substitute, client wallet key or imaginary SDK function
is introduced. Recheck the changelog deliberately when upgrading either package.

## Implemented behavior

`sdk_boundary.mjs` calls the actual SDK's `discoverWhoami`,
`discoverDescribeFunction` and `discoverCheckDelegation` against its fixed official
testnet HTTPS host. It verifies the returned principal matches a configured actual
agent DID and belongs to the expected credential organization. The mutable
`owner` field is ignored. `credential_organization_did` is membership evidence,
**not proof that this organization owns the target contract**. Contract ownership
and the Firebase merchant → T3 principal link require a separate reviewed mapping.

The selected tenant contract, exact version, read-only descriptor (`mutates:false`),
function, subject DID and scope paths must match trusted operator policy. A positive
observation needs disclosure, zero missing grants and the matching member and org
delegation edges. Old/unknown grant kinds, unsupported descriptor fields, implicit
mutability and nonboolean verdicts fail closed. Names suggesting payment, transfer,
refund, deletion or privilege mutation are denied. The standing node permissions
are checked; this code does not write them or replace another user's grants.

Results are observations at a point in time, **never authorization tokens for a
later action**. `invocation_authorized:false` and `payment_authorized:false` are
always retained. HTTPS/API authentication does not establish TEE attestation;
`hardware_attestation_verified` and `tls_key_attestation_verified` remain false
for synthetic transport or a failed quote; only the official attested transport
can report a verified TLS quote. Cluster membership is still unverified and
`contract_ownership_verified:false` remains explicit. No protected data is read, no tenant contract invoked, no account/agent
created and no credits funded. Real adoption/SDK credit consumption are unknown.

Credential format is restricted to documented org-owned opaque API keys, rejecting
wallet-style private keys. The API key appears only in the actual SDK's credential
header, after mandatory TLS-key attestation on the default CLI path. Host/path/method are fixed to discovery reads. No write or business retry is
performed; the SDK may re-attest one rotated TLS pin before sending bytes. Bodies are capped at64KiB, each SDK request has
a5s abort and each inspection at most three reads/15s soft elapsed checks. Fetch,
body reads and cancellation cannot indefinitely hold up the caller if an injected
transport ignores abort; cancellation is requested without awaiting it. Runtime
resource/event-loop limits still matter. Injected fetch remains labeled synthetic.
Errors never echo credentials, response bodies, policy files or underlying errors.

This is an internal operator library/CLI. Configuration/DID strings do not
authenticate a website user; there is no public route or automatic account-role
assignment. The existing Python policy remains a separate local commercial
restriction, not evidence that Terminal3 permitted or executed an operation.

## Actual setup completed — 2026-11-28

The supplied public DID authenticated as the developer identity. One Testnet
organization and one private agent now exist; do not rerun creation commands
for this project:

- Developer: `did:t3n:7ab3b90aca917f328c00069bdce698b008fa66dd`.
- Organization: `did:t3n:1e4442ecb3966bb4e4555b52f731e77cd29100e5`.
- Agent: `did:t3n:999fed92efc7db3605edfd7586d7050571211077`.

Actual full SDK5.44.1 verified signed manifests and encrypted enclave admin
sessions; fresh authenticated reads confirm admin membership, agent roster and
private card. The one-time opaque key was saved in ignored0600.env; it is never
included here. No agent funding/delegation/publication, merchant-role assignment
or useful protected workflow. Onboarding consumes metered Testnet credits; exact
cost not measured. The stateless inspector has not sent the opaque key or run a
real discovery request; accepted confidential transport remains unresolved.
[Sanitized evidence and limits](evidence/terminal3_provisioning_2026-11-28.json).
The full SDK is an isolated operator tool, not a hosted application dependency.
Old exposed-key revocation remains unconfirmed; new ownership used the fresh
credential the operator confirmed. Do not reuse or test the old key.

## Install and verify without an account

Node22:

```sh
npm ci --prefix integrations/terminal3 --ignore-scripts
npm audit --prefix integrations/terminal3 --audit-level=low
npm test --prefix integrations/terminal3
node scripts/terminal3_inspect.mjs --help
```

Tests import and execute the real pinned SDK with injected HTTP responses. They
exercise actual endpoint/header/envelope shapes, identity/org substitution,
descriptor/version/function drift, both permission edges, revoked/undisclosed
verdicts, timeout/abort/body bounds, key-safe errors, immutable configuration and
private new-only CLI output. They contact no account and consume no real credits.

## How to obtain prerequisites before supplying a credential

1. Open Terminal3's official [claim and credits instructions](https://docs.terminal3.io/developers/adk/get-started/prerequisites/request-test-tokens)
   and complete your own account sign-in. Keep all login/key material private.
2. Follow [create an organization](https://docs.terminal3.io/developers/adk/get-started/create-organisation)
   and [provision an org-owned agent](https://docs.terminal3.io/developers/agents/provision-org-agent).
   Review any credit funding/spending prompt yourself. This inspector creates or
   funds nothing. Do not reuse the tenant's wallet-style login key as the agent key.
3. Record the actual agent, organization and data-owner DIDs returned by the
   platform; never derive them from a wallet/email or invent them. Identify a
   reviewed deployed contract, its exact version, a nonmutating function and
   explicit scope paths. The actual member and org owners approve standing
   delegation through supported T3 infrastructure; this inspector cannot grant it.
4. Save only the new org-owned opaque credential as `T3N_AGENT_API_KEY` in ignored
   local `.env` (or private process environment). Never paste it in chat, the
   manifest, `.env.example`, public evidence or a browser bundle.

The initial **identity-only** policy contains exactly `expected_agent_did`,
`organization_did` and `expires_at`. This permits `identity` only; `inspect`
rejects it before HTTP. Use actual DIDs returned during provisioning. Do not
invent a subject, contract or permission just to inspect a newly created account.

The full `inspect` policy JSON contains **exactly** these keys: `expected_agent_did`,
`organization_did` (credential membership), `subject_did`, `contract_id`,
`contract_version`, `function_name`, `scopes` (0–20 explicit paths; empty for a KV-only contract, never wildcard), `expires_at`
(Unix seconds). No default/example DID or contract is provided as a real value.
The CLI reads a bounded operator file; it is not an untrusted public JSON endpoint.
Review its effective requested scope and retain the file hash. The default CLI
also requires a persisted verified `T3N_MIN_MANIFEST_VERSION`; blank fails closed.
Raw fetch and browser fallbacks are refused. See the
[confidential transport and component gate](TERMINAL3_PROTECTED_PROCUREMENT.md). Use a short expiry.

### Operator terminal steps for a new account

**This project is already provisioned.** The following creation instructions
are for a separate new account only; skip them for the DIDs above.

First complete the official [claim page](https://terminal3.io/claim-page) yourself.
Its developer key is a private admin signing key, **not** `T3N_AGENT_API_KEY`.
Use Node22 and the reviewed CLI5.44.1. These commands are instructions for the
operator, not automatically executed provisioning. Creation writes consume
credits; create each organization once and retain its actual DID.

```sh
unset T3N_CLIENT_ID T3N_REDIRECT_URI
read -r -s -p 'T3 developer key (hidden): ' T3N_API_KEY
export T3N_API_KEY
T3N_ATTESTED_TLS=0 npx --yes @terminal3/t3n-sdk@5.44.1 org create --name 'DealPilotAI' --env testnet --json
```

The standard **admin session on Testnet only** above keeps required signed
trust-manifest and enclave DKG/ML-KEM session verification. This is not a
credential-free stateless/token flow: OAuth client/redirect variables are unset.
It explicitly omits optional TLS-key attestation because the public endpoint
currently rejects it with HTTP400 even over HTTPS. SDK5.44.1 documents that its
public DNS still terminates TLS at an ALB. A credential-free signed-manifest
lookup and encrypted, unauthenticated handshake both succeeded at11:46–11:47UTC;
no org, agent, authentication or contract call was performed by those diagnostics.
Independent static review confirmed local developer-key signing and the separate
required verified-handshake path. No unsafe/custom anchor/host override is used.

This does **not** verify TLS termination inside an enclave, approve production,
or permit confidential stateless agent-key/token/protected-data operation. Never
substitute `unsafe_trust_server`, use this advice for production, or silently
retry through a weaker transport. An independently accepted attested transport
remains a separate protected-workflow gate. The initial suggested optional flag
was premature for this endpoint's rollout; this standard-path correction is
explicit, not a claim that TLS attestation was fixed.

Copy the returned organization DID into `ORG_DID` yourself, then run:

```sh
read -r -p 'Organization DID: ' ORG_DID
T3N_ATTESTED_TLS=0 npx --yes @terminal3/t3n-sdk@5.44.1 agent create --org "$ORG_DID" --name 'DealPilotAI Procurement' --env testnet
unset T3N_API_KEY
```

Save the one-time **opaque agent key** to ignored `.env` as `T3N_AGENT_API_KEY`.
Keep the developer key elsewhere privately. Record both public DIDs. This creates
a private identity/card, not data permissions. Agent credits initially remain0;
funding and delegation are separate operator-reviewed steps. Do not publish,
grant broad scopes or fund automatically. If setup fails, report only the error; never select unsafe trust or send a
private key. If any key was exposed, replace it before provisioning ownership.

Only after approving these read-only authenticated requests:

```sh
node --env-file=.env scripts/terminal3_inspect.mjs identity \
  --policy /private/t3-read-policy.json --output /private/new-t3-identity.json \
  --allow-remote
node --env-file=.env scripts/terminal3_inspect.mjs inspect \
  --policy /private/t3-read-policy.json --output /private/new-t3-delegation.json \
  --allow-remote
```

The flag is explicit authorization for these reads only, never protected execution
or credit funding. Files are new-only/0600; a failed request may leave an empty
file, not evidence of success. Output records selected source hashes and policy
file hash; it is not an exhaustive release manifest. Inspect private DID evidence
and redact identities before any public sharing. The stateless inspector has not
run with a real opaque key; the separate fullSDK admin onboarding above is genuine.

## Remaining engineering and submission gates

Bind merchant/session identity to explicitly approved T3 identities; implement a
useful reviewed TEE contract and authenticated protected-data workflow; independently
verify required attestation and responses; add durable dispatch/recovery and real
permission revocation/tenant isolation checks before invoking anything consequential.
Do not treat a discovery verdict as permission cached for a later operation.
Hosted operator controls, real SDK evidence and truthful signed usage/adoption
reports remain. The program's traction/visibility criteria cannot be satisfied by
synthetic tests, configured keys or repeated artificial reads. Social drafts are
preparation only; no post or submission was published.
