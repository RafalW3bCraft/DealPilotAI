# Testnet attested TLS support request

Prepared locally for the Terminal 3 developer support channel. Sending this request requires operator approval.

**Subject** — Attested TLS on the public Singapore Testnet endpoint

We are integrating a private procurement agent that compares a merchant quote with a confidential budget. Our client verifies the official trust anchor and requires attested TLS before sending credentials or budget data.

At 17:03:11 UTC on 12 December 2026, a credential-free HTTPS request to the Testnet node's documented TLS attestation endpoint returned HTTP 400 with the message `tls-attestation is answered only over TLS`. The request ID was `947209a0-f173-4f26-bc5e-0b611060a907`. The request used the official `cn-api.sg.testnet.t3n.terminal3.io` host and a fresh nonce. Our installed SDK is `@terminal3/t3n-sdk@5.44.1` with client 0.8.0, Node 22.23.5 and OpenSSL 3.5.9.

A second credential-free preflight on 13 December at 07:58:54 UTC returned the same HTTP 400. Its request ID was `60b3328b-948e-4a7b-b97f-09f9cea86c09`. [Preflight result](../../evidence/terminal3_public_preflight_2026-12-13.json)

A third check on 15 December at 18:59:11 UTC produced the same result. The request ID was `9dd15915-c16b-4ffb-9b8a-8f41fe38cc71`. [Latest preflight](../../evidence/terminal3_public_preflight_2026-12-15.json)

Which public Testnet hostname and SDK/client versions currently support end-to-enclave TLS for this workflow? Has TLS passthrough been enabled on that route? If a new attestation format is required, please point us to the supported migration and trust-anchor instructions.

We can repeat the credential-free preflight after you identify a supported route. [Sanitized evidence and version comparison](../../evidence/terminal3_confidential_transport_research_2026-12-12.json)
