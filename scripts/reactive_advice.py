#!/usr/bin/env python3
"""Explicit operator commands for Reactive correlation and governed AI advice.

No .env loading, deployment, wallet signing, fund transfer or automatic retries.
Run --help and read docs/hackathon-mania/REACTIVE_WORKFLOW.md first.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _source():
    try:
        sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        dirty = bool(subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], cwd=ROOT, text=True))
        untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '--',
            'commerce/reactive_advice.py', 'integrations/reactive', 'scripts/reactive_advice.py'],
            cwd=ROOT, text=True).splitlines()
        import hashlib
        selected = ['commerce/reactive_advice.py', 'commerce/published_catalog.py', 'ai/agent.py',
            'ai/providers.py', 'integrations/reactive/verified_loop.py', 'integrations/reactive/runtime.py',
            'integrations/reactive/advisor.py', 'scripts/reactive_advice.py', 'migrations/014_reactive_advice.sql']
        hashes = [{'path': path, 'sha256': hashlib.sha256((ROOT / path).read_bytes()).hexdigest()} for path in selected]
        return {'commit': sha, 'tracked_changes': dirty, 'untracked_runtime_paths': untracked,
                'selected_source_files': hashes, 'hash_scope': 'selected worker files, not an exhaustive release manifest'}
    except Exception:
        return {'commit': None, 'tracked_changes': None, 'untracked_runtime_paths': None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('verify', 'migrate', 'run', 'get'))
    parser.add_argument('--manifest')
    parser.add_argument('--id')
    parser.add_argument('--authorize-inference', action='store_true',
        help='Explicit approval for one bounded model dispatch; provider charges may apply')
    parser.add_argument('--output', required=True, help='New private JSON file; never overwrite an existing file')
    for role in ('origin', 'reactive', 'callback'):
        parser.add_argument('--' + role + '-tx')
        parser.add_argument('--' + role + '-log', type=int)
    args = parser.parse_args(argv)
    if args.command != 'migrate' and not args.manifest:
        parser.error('--manifest is required')
    if args.command in {'run', 'verify'} and any(
            getattr(args, role + '_tx') is None or getattr(args, role + '_log') is None
            for role in ('origin', 'reactive', 'callback')):
        parser.error('All three transaction hashes and log indices are required')
    if args.command == 'run' and not args.authorize_inference:
        parser.error('run requires --authorize-inference')
    if args.command == 'get' and not args.id:
        parser.error('get requires --id')
    directory = None
    try:
        source = _source()
        if args.command == 'run' and (not source['commit'] or source['tracked_changes'] is not False
                                     or source['untracked_runtime_paths'] != []):
            raise ValueError('Commit and review runtime changes before authorizing inference')
        # Reserve a private output first, so path failures never follow a billed request.
        descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
            from integrations.reactive.runtime import load_manifest, PublicTestnetRPC
            from integrations.reactive.verified_loop import LogRef, verify_loop
            policy, grant = (load_manifest(args.manifest, require_grant=args.command in {'run', 'get'})
                             if args.manifest else (None, None))
            if args.command in {'verify', 'run'}:
                rpcs = tuple(PublicTestnetRPC(item.chain_id) for item in (policy.origin, policy.reactive, policy.destination))
                refs = tuple(LogRef(getattr(args, role + '_tx'), getattr(args, role + '_log'))
                    for role in ('origin', 'reactive', 'callback'))
            if args.command == 'verify':
                result = {'correlated_observation': asdict(verify_loop(policy, rpcs, refs)),
                    'transport': 'official-public-testnet-rpc', 'model_called': False, 'funds_moved': False}
            else:
                from commerce.merchant_directory import MerchantDirectory
                from commerce.reactive_advice import ReactiveAdvice, migrate_advice
                # Deliberately require exported configuration; never accidentally discover a production .env.
                url = os.environ.get('COMMERCE_DATABASE_URL', '')
                if not url:
                    raise ValueError('Explicit database configuration required')
                directory = MerchantDirectory(url, create_schema=False)
                if args.command == 'migrate':
                    migrate_advice(directory.engine)
                    result = {'optional_advice_schema': 1, 'funds_moved': False}
                else:
                    values = {key: os.environ.get(key, '') for key in (
                        'AI_PROVIDER', 'AI_MODEL', 'OPENAI_API_KEY', 'FEATHERLESS_API_KEY', 'AI_RESPONSE_FORMAT')}
                    values['AI_RESPONSE_FORMAT'] = values['AI_RESPONSE_FORMAT'] or 'auto'
                    values.update(AI_MAX_RETRIES=0, AI_TIMEOUT_SECONDS=20)
                    worker = ReactiveAdvice(directory, policy, grant, config=SimpleNamespace(**values))
                    result = (worker.run(rpcs, refs, inference_authorized=True) if args.command == 'run'
                              else worker.get(args.id))
            record = {'command': args.command, 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                'source': source, 'result': result}
            json.dump(record, output, indent=2, allow_nan=False)
            output.write('\n')
        print('Reactive operation recorded in the requested private output file.')
        return 0
    except Exception as exc:
        # Never echo credentials, RPC bodies, manifest content or provider exceptions.
        print(f'Reactive operation did not complete ({type(exc).__name__}); inspect configuration and gates.', file=sys.stderr)
        return 1
    finally:
        if directory is not None:
            directory.close()


if __name__ == '__main__':
    raise SystemExit(main())
