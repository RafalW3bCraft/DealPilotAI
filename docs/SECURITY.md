# Security boundaries and release acceptance

The current local checks and scoped independent reviews are recorded in the
[production audit](hackathon-mania/PRODUCTION_AUDIT.md) and
[test evidence](hackathon-mania/TEST_EVIDENCE.md). Passing them does not establish
live-money, hosted operational or event-submission acceptance.

## Identity, tenants and private account tools

Firebase-backed verified identity and the opaque server-backed `__session`
mechanism remain the account boundary. Browser-provided subjects, email matches,
wallet addresses and synthetic personas cannot grant roles. Platform ownership,
merchant membership and shopper order ownership are separate authorities. Follow
the explicit bootstrap/linking process in the [platform guide](PLATFORM_GUIDE.md).

Account help resolves buyer and payment rail server-side. It reuses canonical
locked lifecycle methods; model output cannot authorize capture, transfer, refund,
settlement, inventory release or privilege changes. Return/refund requests create
private merchant correspondence only. Request uniqueness protects unchanged retries;
changed content under one key is rejected. Payment and fulfillment remain separate.

Protected writes use verified identity, CSRF and shared database quotas. Responses
are non-cacheable. The browser renders untrusted facts as text, checks link origins,
requires explicit confirmations and clears private views across navigation.
Deadlines and lifecycle guards reject stale responses; private facts/transcripts
are not stored in browser persistent storage. The application CSP remains strict.

## AI and financial authority

Shopping AI is grounded in the selected merchant's published catalog. The server
owns prices, currencies, quantities and quote arithmetic. Private account records
are not sent to the model by the account tools. Provider failure must remain an
unavailable state; deterministic tools must not be presented as model inference.

Stored account status is not a fresh provider/chain check. Payment activation needs
the rail's exact recipient, network/asset, buyer authorization, amount, idempotency,
independent receipt and reconciliation acceptance. Live-money operation additionally
requires the operator's explicit approval and operational readiness. Do not disable
attestation or signature verification to obtain a successful sponsor response.

## Secrets, builds and operations

Keep credentials in the approved private environment/secret store. Build only
committed allowlisted source as described in [Deployment](DEPLOYMENT.md); never
upload the raw workspace, local evidence, databases, archives or private credentials.
Logs and public evidence must exclude secrets and customer data. A clean changed-file
scan does not prove historical credentials were revoked: that confirmation remains
a separate release gate.

The current dependency manifest includes the reviewed filelock4.3.0 security fix.
The older hosted revision has not received this candidate's approved rollout.
Backup-job success and deletion protection do not prove restore, least privilege,
incident response or monitoring acceptance. Track those requirements separately in
[Production gates](hackathon-mania/PRODUCTION_GATES.md).

## Reporting and limits

Send sensitive findings to the repository operator through an agreed private
channel. Do not put credentials, customer records or exploitable private details
in public issues. A published security contact, response/rotation procedure and
operational exercise remain owner requirements; this document does not invent a
support address, response-time promise or compliance certification.
