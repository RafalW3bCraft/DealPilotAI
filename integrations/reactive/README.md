# Reactive Omni contract prototype

These contracts are disabled and undeployed. They compile against the official
[Omni library](https://github.com/Reactive-Network/reactive-lib-omni) at revision
`3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8`. The official
[reactive contract](https://dev.reactive.network/reactive-contracts) and
[callback contract](https://dev.reactive.network/callback-contracts) interfaces
specify `react(LogRecord)` and both callback authentication checks.

The deployer alone can set a nonzero destination. The event identity is the hash
of origin chain, block hash, transaction hash and log index from Omni's LogRecord.
Repeated deliveries of the same record request one callback; the receiver also
ignores repeated callbacks with that identity. This does not establish chain
finality: a reorganization can give the same transaction a new identity. A failed
or lost callback is not automatically retried by these contracts, and changing the
recipient does not transfer previously requested events to the new recipient.
Production needs an explicit finality, retry and reconciliation policy.
The Python loop remains a simplified diagnostic simulation, not an EVM or chain trace.

To reproduce the local contract test with Node 22 and git (no wallet, funds or
network transaction):

```sh
git clone https://github.com/Reactive-Network/reactive-lib-omni.git /tmp/dealpilot-reactive-lib-omni
git -C /tmp/dealpilot-reactive-lib-omni checkout 3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8
npm ci --prefix integrations/reactive --ignore-scripts --no-audit --no-fund
REACTIVE_LIB=/tmp/dealpilot-reactive-lib-omni npm test --prefix integrations/reactive
```

The local EVM test injects a simulated system contract; it does not prove real
subscription delivery, proxy behavior, funding, chain finality, or deployment.
The npm lockfile pins the complete resolved test dependency tree; install scripts
are disabled, so Ganache may use its slower JavaScript fallback. Verify the
checked-out SDK revision when using an existing clone. Neither the package nor
the test contacts a chain or deploys outside the local in-memory EVM.
