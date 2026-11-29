# Prior work and new contribution

DealPilotAI's existing Flask platform, merchant identity/catalog, AI shopping
service, payment controls and historical evidence are reused dependencies.
Historical Reactive contract/simulation/advisor/journal implementations are
disclosed as prior checkpoint work; inspect their actual Git history rather than
claiming the entire repository as new event work.

The 2026-11-28 increment adds `verified_loop.py`, bounded `runtime.py`, optional
PostgreSQL advice schema/worker, explicit operator commands, regression/contract
CI coverage and these reproduction materials. The existing advisor gains a
post-inference catalog consistency check. Compare the checkpoint against parent
`10df5c022193a37add2d30406259f1ead6d81567` to review this increment.

The official Omni library remains pinned at
`3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8`; retain its license and the project's
applicable notices. Confirm final event-window/reuse compliance before submission.
