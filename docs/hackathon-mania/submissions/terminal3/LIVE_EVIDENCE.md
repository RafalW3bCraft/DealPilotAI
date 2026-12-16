# What Terminal 3 verified

On 16 December at 11:08 UTC the [credential-free preflight](../../evidence/terminal3_public_release_2026-12-16.json) again stopped at `attested_read_failed`. The newer [official SDK 5.49.0 distribution](https://registry.npmjs.org/@terminal3/t3n-sdk/5.49.0) still describes public load-balancer TLS termination pending passthrough. The app retains 5.44.1. No private call was made.

| Observation | Scope | Evidence |
|---|---|---|
| 28 November | Actual Testnet organization and private agent provisioning, including SDK identity reads. No end-user activity inferred. | [Provisioning](../../evidence/terminal3_provisioning_2026-11-28.json) · [SDK observations](../../evidence/terminal3_sdk_reads_2026-11-28.json) |
| 16 December, 05:53 UTC | The Singapore HTTPS attestation request returned HTTP 400 with “tls-attestation is answered only over TLS”. | [Public diagnostics](../../evidence/terminal3_public_preflight_2026-12-16.json) |
| 16 December, 06:11 UTC | The signed manifest verified at version 1795750395 with three pinned peers and one allowed RTMR1 measurement. | Same diagnostic file |
| 16 December, 06:15 UTC | The separate official SDK read exited 1 at `attested_read_failed`. Endpoint identity and cluster membership remain unverified. | [Probe source](../../../../integrations/terminal3/preflight.mjs) |
| 16 December, 06:57 UTC | The credential-free SDK probe again loaded manifest 1795750395 and stopped at `attested_read_failed` with exit 1. | [Recorded probe](../../evidence/terminal3_local_workflow_2026-12-16.json) |

The last check passed no credential, signed no transaction and made no protected invocation. A valid manifest identifies acceptable trust anchors. A connection still needs independent proof that the live server meets them.

After an official route or provider change, review the highest retained signed manifest version, then repeat the public check from the repository root. Increase the minimum if a newer signed version has already been retained.

```sh
env -i PATH="$PATH" HOME="$HOME" node integrations/terminal3/preflight.mjs --allow-public-read 1795750395
```

A successful status read alone cannot authorize a contract, identity, credit charge or pilot. Verify the deployed version and permissions, actual protected decision, denial, withdrawal and recovery separately. Never collect raw policies, private account data or login logs as submission evidence.

[Support questions](PROVIDER_SUPPORT_DRAFT.md) · [Release gate](FINAL_RELEASE_GATE.md)
