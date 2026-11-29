#!/usr/bin/env python3
"""Prepare private configuration for a fresh clone; never overwrite local state."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    target=ROOT/'.env'
    if target.exists() or target.is_symlink():
        raise SystemExit('Local configuration already exists; preserved. Use the existing wrapper and credentials.')
    provenance=json.loads((ROOT/'setup-evidence.json').read_text())
    official=hashlib.sha256((ROOT/'docker-compose.yml').read_bytes()).hexdigest()
    if official!=provenance['official_compose_sha256']:
        raise SystemExit('Official Compose checksum differs from reviewed source')
    values={k:secrets.token_urlsafe(48) for k in ['LOCAL_FLAGSMITH_DB_PASSWORD',
        'LOCAL_FLAGSMITH_DJANGO_SECRET','LOCAL_FLAGSMITH_WAREHOUSE_SECRET']}
    for key in ['LOCAL_FLAGSMITH_IMAGE','LOCAL_FLAGSMITH_POSTGRES_IMAGE']:
        reference=provenance['images'][key]['resolved']
        if not re.fullmatch(r'[a-z0-9./-]+@sha256:[a-f0-9]{64}',reference):
            raise SystemExit('Invalid pinned image provenance')
        values[key]=reference
    (ROOT/'private').mkdir(mode=0o700,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=ROOT,delete=False) as file:
        os.fchmod(file.fileno(),0o600)
        file.write(''.join(key+'='+value+'\n' for key,value in values.items()))
        file.flush();os.fsync(file.fileno());temporary=Path(file.name)
    try:
        os.link(temporary,target)  # Atomic, exclusive publication; no overwrite.
    finally:temporary.unlink()
    print('Fresh isolated configuration prepared, mode0600; no containers or accounts created')


if __name__=='__main__':main()
