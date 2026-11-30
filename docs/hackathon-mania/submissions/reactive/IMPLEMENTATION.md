# Implemented scope

## 30 November local candidate

`36fdfe6` adds publisher authorization and timestamp cooldown, reproducible
unsigned deployment preparation with immutable-runtime predictions, optional
bounded AI completion provenance, post-model chain/catalog publication checks,
and the optional 016 operating schema. Grants are durable/revocable epochs with
exact SKU/provider/model scope, at most two attempts/day and one-hour expiry.
Claims, quota and queue dispatch bind atomically. A grant cutover fences legacy
in-memory workers. Restricted runtime roles use inert lock markers rather than
role, approval, content or inventory write permissions.

Bounded fixed-contract log discovery and indexed correlation are implemented;
they yield hints requiring the existing full verifier. They do not yet provide
the complete foreground polling/search-progress service or a private setup/result
interface. No genuine chain/model loop or deployment is recorded for this candidate.
[Detailed implementation/limits](../../REACTIVE_WORKFLOW.md) ·
[Verified local checks](../../evidence/reactive_operating_checkpoint_2026-11-30.json).

## Original explicit worker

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
