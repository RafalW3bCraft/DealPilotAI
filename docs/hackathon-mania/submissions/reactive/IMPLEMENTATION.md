# Implemented scope

The contracts live in `integrations/reactive/contracts/`; `verified_loop.py`
checks all three canonical logs and exact runtime pins. `runtime.py` provides a
strict bounded manifest and fixed public testnet read transport. The internal
`commerce/reactive_advice.py` worker checks current approved merchant authority,
claims one logical origin and shared daily quota atomically, then invokes the
existing grounded shopping service once. It persists a result or an honest
unavailable/review state without automatic retry or financial authority.

`scripts/reactive_advice.py` exposes explicit `verify`, `migrate`, `run` and `get`
commands, not a public unauthenticated endpoint. Optional migration014/schema1 is
additive and inactive hosted. [Exact boundaries and commands](../../REACTIVE_WORKFLOW.md).

Still required: reviewed deployed contracts, actual transaction loop, authentic
catalog mapping, approved genuine inference, hosted operation and judge recording.
