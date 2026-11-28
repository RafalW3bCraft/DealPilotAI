# Terminal 3 official SDK read boundary

Implemented optional code, **not an enabled public integration or completed grant
entry**. The official stateless client `@terminal3/t3n-client`0.8.0 is pinned with
integrity in `integrations/terminal3/package-lock.json`; it has no runtime
dependencies. Terminal3's current [reference](https://docs.terminal3.io/developers/adk/reference)
and [member-delegation guide](https://docs.terminal3.io/developers/adk/get-started/member-delegation)
explicitly support this standalone SDK component for stateless callers. The full
SDK5.44.1 currently depends on it and re-exports the same methods. No second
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
`hardware_attestation_verified:false` and `contract_ownership_verified:false` are
explicit. No protected data is read, no tenant contract invoked, no account/agent
created and no credits funded. Real adoption/SDK credit consumption are unknown.

Credential format is restricted to documented org-owned opaque API keys, rejecting
wallet-style private keys. The API key appears only in the actual SDK's credential
header. Host/path/method are fixed to the three discovery reads; redirects, writes
and automatic retries are absent. Bodies are capped at64KiB, each SDK request has
a5s abort and each inspection at most three reads/15s soft elapsed checks. Fetch,
body reads and cancellation cannot indefinitely hold up the caller if an injected
transport ignores abort; cancellation is requested without awaiting it. Runtime
resource/event-loop limits still matter. Injected fetch remains labeled synthetic.
Errors never echo credentials, response bodies, policy files or underlying errors.

This is an internal operator library/CLI. Configuration/DID strings do not
authenticate a website user; there is no public route or automatic account-role
assignment. The existing Python policy remains a separate local commercial
restriction, not evidence that Terminal3 permitted or executed an operation.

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

The private policy JSON contains **exactly** these keys: `expected_agent_did`,
`organization_did` (credential membership), `subject_did`, `contract_id`,
`contract_version`, `function_name`, `scopes` (1–20 explicit paths), `expires_at`
(Unix seconds). No default/example DID or contract is provided as a real value.
The CLI reads a bounded operator file; it is not an untrusted public JSON endpoint.
Review its effective requested scope and retain the file hash. Use a short expiry.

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
and redact identities before any public sharing. No remote credentialed run has
been performed for this checkpoint.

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
