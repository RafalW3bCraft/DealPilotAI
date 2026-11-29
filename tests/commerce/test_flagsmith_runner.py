"""Synthetic temporary secrets only, no real operator files."""
import concurrent.futures
import json
import os
from types import SimpleNamespace

from scripts.run_flagsmith_evaluation import evaluation_secrets


def test_concurrent_first_start_uses_one_persisted_secret_set(tmp_path):
    writes=[]
    def write(path,data):
        writes.append(data)
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,'w') as file:json.dump(data,file)
    bootstrap=SimpleNamespace(PRIVATE=tmp_path,write_private=write,
                              read_private=lambda p:json.loads(p.read_text()))
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results=list(pool.map(lambda _:evaluation_secrets(bootstrap),range(5)))
    assert len(writes)==1
    assert all(result==results[0] for result in results)
    assert len(results[0]['identity'])>=32
    assert (tmp_path/'evaluation-secrets.json').stat().st_mode&0o777==0o600
    assert (tmp_path/'evaluation-secrets.lock').stat().st_mode&0o777==0o600
