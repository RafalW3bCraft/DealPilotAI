#!/usr/bin/env python3
"""Recompile pinned contracts and write an unsigned deployment plan, entirely offline.

Explicit JSON input contains actor, nonces, gas and funding only. No .env is
loaded, no wallet or RPC is opened, and output never enables journal signing.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_PROGRAM = r"""
const fs = require('node:fs');
const root = process.argv[1], library = process.argv[2];
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const build = require(root + '/scripts/build_reactive.cjs');
const planner = require(root + '/integrations/reactive/deployment.cjs');
const artifact = planner.verifyArtifact(build.compileArtifact({library}), {library});
process.stdout.write(JSON.stringify(planner.buildPlan({...input, artifact})));
"""


def _absolute(value):
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('Explicit absolute path without traversal required')
    current = Path(path.anchor)
    for component in path.parts[1:]:
        current /= component
        if current.is_symlink():
            raise ValueError('Symlink paths are not permitted')
    return path


def _input(value):
    from integrations.reactive.runtime import _object, _nonfinite
    path = _absolute(value)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 16384:
            raise ValueError('Bounded regular input file required')
        raw = source.read(16385)
    if len(raw) > 16384:
        raise ValueError('Bounded planning input required')
    data = json.loads(raw, object_pairs_hook=_object, parse_constant=_nonfinite)
    if not isinstance(data, dict) or set(data) != {'actor', 'nonces', 'gas', 'funding'}:
        raise ValueError('Exact actor, nonces, gas and funding fields required')
    # The planner requires decimal strings. Ban JSON numbers (including rounded
    # floats) and prototypes before passing data to another language runtime.
    pending = [(data, 0)]
    while pending:
        item, depth = pending.pop()
        if not isinstance(item, dict) or depth > 3:
            raise ValueError('Bounded planning objects with string values required')
        for key, value in item.items():
            if key in {'__proto__', 'constructor', 'prototype'}:
                raise ValueError('Unsupported planning key')
            if isinstance(value, dict):
                pending.append((value, depth + 1))
            elif not isinstance(value, str) or len(value) > 200:
                raise ValueError('Canonical bounded string values required')
    return data


def generate(*, library, node, input_path, output):
    data = _input(input_path)
    target = _absolute(output)
    parent = target.parent.stat()
    if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise ValueError('Output directory must be owned by this user with mode 700')
    if target.exists():
        raise ValueError('New output file required; existing evidence is preserved')
    plan = compile_plan(library=library, node=node, data=data)
    # Recheck paths, then atomically refuse an output created during compilation.
    _absolute(output)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as destination:
        json.dump(plan, destination, indent=2, sort_keys=True, allow_nan=False)
        destination.write('\n')
        destination.flush()
        os.fsync(destination.fileno())
    return plan


def compile_plan(*, library, node, data):
    """Reproduce an offline plan without writing files or opening an RPC."""
    library, node = _absolute(library), _absolute(node)
    if not library.is_dir() or not node.is_file():
        raise ValueError('Existing pinned library and explicit Node executable required')
    # No inherited NODE_OPTIONS/preloads, provider credentials or dotenv values.
    env = {'PATH': os.defpath, 'LANG': 'C.UTF-8'}
    version = subprocess.run([str(node), '--version'], env=env, capture_output=True, timeout=5, check=True)
    if not version.stdout.startswith(b'v22.'):
        raise ValueError('Pinned Node 22 runtime required')
    result = subprocess.run([str(node), '-e', _PROGRAM, str(ROOT), str(library)],
        input=json.dumps(data).encode(), env=env, cwd=ROOT, capture_output=True, timeout=60, check=True)
    if len(result.stdout) > 1_048_576:
        raise ValueError('Bounded compiler plan required')
    from integrations.reactive.runtime import _object, _nonfinite
    from integrations.reactive.wallet_journal import validate_plan
    plan = json.loads(result.stdout, object_pairs_hook=_object, parse_constant=_nonfinite)
    validate_plan(plan, plan.get('plan_sha256'))
    return plan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', required=True, help='Absolute clean pinned Omni checkout')
    parser.add_argument('--node', required=True, help='Absolute Node 22 executable')
    parser.add_argument('--input', required=True, help='Absolute reviewed JSON file, no credentials')
    parser.add_argument('--output', required=True, help='New absolute JSON in a private directory')
    args = parser.parse_args(argv)
    try:
        plan = generate(library=args.library, node=args.node, input_path=args.input, output=args.output)
        print('Unsigned plan written; signing disabled. Plan SHA-256: ' + plan['plan_sha256'])
        return 0
    except Exception as exc:
        # Child diagnostics/input may contain private paths or accidental secrets.
        print(f'Offline Reactive planning failed ({type(exc).__name__}); no signing or broadcast occurred.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
