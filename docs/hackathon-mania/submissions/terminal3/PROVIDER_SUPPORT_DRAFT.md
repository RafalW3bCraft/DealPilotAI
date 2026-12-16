# Terminal 3 developer support request

Unsent. Use the official developer group or the support channel linked in the [Terminal 3 documentation](https://docs.terminal3.io/developers/adk/get-started/member-delegation). Include only the following public diagnostics.

> We’re building DealPilotAI, a private procurement agent. It compares a fixed quote with an owner’s confidential budget and returns a yes/no answer.
>
> On 16 December at 05:53:25 UTC our HTTPS GET to `https://cn-api.sg.testnet.t3n.terminal3.io/status?tls-attestation&nonce=<fresh nonce>` returned HTTP 400, “tls-attestation is answered only over TLS”. The request ID was `c72511f2-6948-4283-b357-92a60cc11671`. Our official Node SDK 5.44.1 verified signed manifest 1795750395, but the credential-free attested read failed. Node 22.23.5, stateless client 0.8.0. We’re keeping TLS attestation mandatory.
>
> 1. Which Testnet URL, SDK/client versions and trust-anchor migration currently support end-to-enclave TLS?
> 2. For a private org-owned agent, how can we enforce a per-call credit ceiling and recover an authenticated cost and decision for one request after a timeout? Is there a supported idempotency or receipt lookup field?
> 3. Does a member grant support exact version matching with `=0.1.0`, an explicit empty allowed-host list and a check-only validity window? How can we confirm effective organization permissions including role-derived grants?

[06:57 SDK retry](../../evidence/terminal3_local_workflow_2026-12-16.json) · [Initial diagnostics](../../evidence/terminal3_public_preflight_2026-12-16.json) · [15 December](../../evidence/terminal3_public_preflight_2026-12-15.json) · [13 December](../../evidence/terminal3_public_preflight_2026-12-13.json) · [12 December SDK comparison](../../evidence/terminal3_confidential_transport_research_2026-12-12.json)

Keep keys, DID lists, browser data, OAuth responses, budget values and raw application logs out of support messages. A response suggesting a different endpoint needs independent confirmation in official documentation before any credentialed use.
