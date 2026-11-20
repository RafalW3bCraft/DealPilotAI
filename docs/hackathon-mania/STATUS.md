# Hackathon Mania status

Updated 2026-11-20. The work through `787666b` is merged into main. Implementation
continues on `hackathon-mania`; main and the host-share checkout are preserved.
Registrations are user-confirmed. No sponsor submission is ready and no genuine
sponsor settlement has been recorded.

See [the current implementation checkpoint](IMPLEMENTATION_STATUS_2026-11-20.md)
for implemented behavior and remaining work, and [the evidence report](VERIFICATION_2026-11-20.md)
for actual checks. Earlier test totals are historical baselines, not acceptance.
Node 22 is available. The pinned Playwright browser was installed and existing
browser tests now run. The previous QDay ETH-holding faucet requirement is obsolete.

Release is blocked on complete merchant isolation across legacy checkout,
production settlement verification, live sponsor access/evidence and remaining
SDK/protocol implementation. Do not enable pilot or live-money processing.

## Local account and market checkpoint

The recovered worktree's local account profile now has an individual merchant
sign-in and a CoinMarketCap reference panel. See
[local setup](LOCAL_ACCOUNT_MARKET_2026-11-20.md). A live read-only BTC API
reference was observed on 2026-11-20; this does not verify campaign eligibility
or any payment. Owner provisioning is still a local operator action. The key
shared in chat should be rotated. Checkout remains disabled outside the offline
demo pending authoritative tenant inventory and payment isolation.

The host-share checkout has tracked deletions and cannot be written by the
current account. The working implementation lives in the recovered worktree;
its lost previous Git objects and old evidence ledger have not been restored.
