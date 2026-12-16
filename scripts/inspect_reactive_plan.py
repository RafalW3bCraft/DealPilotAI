#!/usr/bin/env python3
"""Reproduce an unsigned plan, then record bounded unapproved public-chain reads.

No dotenv, Firebase account creation, wallet key, signing, broadcast, journal
approval, receipt confirmation or model call. BLOCKED observations return exit2.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.plan_reactive import _absolute, compile_plan  # noqa:E402


def _read_json(value, maximum):
    from integrations.reactive.runtime import _object, _nonfinite
    path = _absolute(value)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > maximum:
            raise ValueError('Bounded regular operator file required')
        raw = source.read(maximum + 1)
    if len(raw) > maximum:raise ValueError('Operator input too large')
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_nonfinite)


def _reproduce(plan, *, node, library, expected_digest):
    from integrations.reactive.wallet_journal import validate_plan
    plan = validate_plan(plan, expected_digest)
    intents = plan['intents']
    inputs = dict(actor=plan['actor'],
        nonces={intent['chainId']:intent['nonce'] for intent in intents[:3]},
        gas={intent['step']:{field:intent[field] for field in
            ('gasLimit', 'maxFeePerGas', 'maxPriorityFeePerGas')} for intent in intents},
        funding=dict(reactiveWei=intents[4]['value'], callbackWei=intents[5]['value'],
            maxCostWei=plan['approvedMaximumCostWei']))
    reproduced = compile_plan(library=library, node=node, data=inputs)
    if reproduced != plan:
        raise ValueError('Plan differs from current pinned compilation')
    return reproduced


def inspect_plan(*, plan_path, expected_digest, prior_path, library, node, output):
    from integrations.reactive.plan_preflight import observe_plan, _prefix
    target = _absolute(output)
    parent = target.parent.stat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise ValueError('Operator-owned mode700 output directory required')
    if target.exists():raise ValueError('New private output required')
    plan = _read_json(plan_path, 1_048_576)
    # Validate prefix before compilation or any network operation.
    prior = _prefix(plan, _read_json(prior_path, 4096) if prior_path else [])
    plan = _reproduce(plan, library=library, node=node, expected_digest=expected_digest)
    observation = observe_plan(plan, prior)
    files = ['scripts/inspect_reactive_plan.py', 'scripts/plan_reactive.py',
        'integrations/reactive/plan_preflight.py', 'integrations/reactive/wallet_journal.py',
        'integrations/reactive/wallet_rpc.py']
    result = dict(kind='read-only-operator-plan-inspection', offline_plan_reproduced=True,
        source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files},
        observations=observation, signing_enabled=False)
    _absolute(output)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as destination:
        json.dump(result, destination, indent=2, sort_keys=True, allow_nan=False)
        destination.write('\n'); destination.flush(); os.fsync(destination.fileno())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, help='Absolute retained unsigned plan')
    parser.add_argument('--plan-sha256', required=True, help='Reviewed plan digest; this is not spending approval')
    parser.add_argument('--prior-steps', help='Absolute JSON array of exact ordered step/tx_hash receipts, never a success flag')
    parser.add_argument('--library', required=True, help='Absolute clean pinned Omni checkout')
    parser.add_argument('--node', required=True, help='Absolute Node22 executable')
    parser.add_argument('--output', required=True, help='New absolute JSON in a private mode700 directory')
    args = parser.parse_args(argv)
    try:
        result = inspect_plan(plan_path=args.plan, expected_digest=args.plan_sha256, prior_path=args.prior_steps,
            library=args.library, node=args.node, output=args.output)
        status = result['observations']['status']
        print(f'{status}: unapproved chain observations saved privately. Signing remains disabled.')
        return 2 if status == 'BLOCKED' else 0
    except Exception as exc:
        print(f'Read-only plan inspection failed ({type(exc).__name__}); no signing, retry or approval occurred.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
