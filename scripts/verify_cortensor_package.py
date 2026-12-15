"""Verify the judge package in a checkout, without credentials or network calls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'docs/hackathon-mania/submissions/cortensor'
EVIDENCE = 'docs/hackathon-mania/evidence'
MANIFEST = f'{PACKAGE}/CURRENT_CANDIDATE_MANIFEST.json'
ORIGINAL = '.local-evidence/cortensor-2026-11-27-yqe7wuqk/dealpilotai-cortensor-real-run.webm'
REQUIRED = {
    'integrations/cortensor/advisor.py', 'scripts/cortensor_model_smoke.py',
    f'{PACKAGE}/assets/DealPilotAI-Cortensor.mp4', f'{PACKAGE}/assets/captions.en.vtt',
    f'{EVIDENCE}/cortensor_hybrid_2026-11-27.json',
    f'{EVIDENCE}/cortensor_hybrid_repeat_2026-11-27.json',
    f'{EVIDENCE}/cortensor_recording_2026-11-27.json',
    f'{EVIDENCE}/cortensor_local_2026-12-15.json',
}


def verify(root, manifest, *, require_original=False):
    """Only the original ignored WebM may be absent in a public checkout."""
    if manifest.get('hash_algorithm') != 'SHA-256' or manifest.get('format_version') != 1:
        raise ValueError('Unsupported release manifest')
    root = root.resolve()
    seen = set()
    skipped = 0
    for entry in manifest['artifacts']:
        name = entry['path']
        relative = Path(name)
        path = root / relative
        if (name in seen or relative.is_absolute() or '..' in relative.parts or
                relative.as_posix() != name or path.resolve() != path):
            raise ValueError('Invalid or duplicate artifact path')
        seen.add(name)
        if name == ORIGINAL and not require_original and not path.exists():
            skipped += 1
            continue
        if not path.is_file() or path.stat().st_size != entry['bytes']:
            raise ValueError(f'Missing or wrong-size artifact: {name}')
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != entry['sha256']:
                raise ValueError(f'Checksum mismatch: {name}')
    if not REQUIRED <= seen or (require_original and ORIGINAL not in seen):
        raise ValueError('Manifest is missing required release evidence')
    return len(seen) - skipped, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-original', action='store_true',
                        help='also require the original private November recording')
    args = parser.parse_args()
    try:
        matched, skipped = verify(ROOT, json.loads((ROOT / MANIFEST).read_bytes()),
                                  require_original=args.require_original)
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f'Package verification failed: {error}', file=sys.stderr)
        return 1
    print(f'{matched} artifact checksums verified. Private originals absent: {skipped}.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
