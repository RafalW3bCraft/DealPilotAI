import hashlib

import pytest

from scripts.verify_cortensor_package import ORIGINAL, REQUIRED, verify


@pytest.fixture
def release(tmp_path):
    row = {'bytes': 5, 'sha256': hashlib.sha256(b'judge').hexdigest()}
    for name in REQUIRED:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'judge')
    return {'hash_algorithm': 'SHA-256', 'format_version': 1,
            'artifacts': [dict(path=name, **row) for name in sorted(REQUIRED | {ORIGINAL})]}


def test_clean_checkout_can_omit_only_the_unpublished_original(tmp_path, release):
    assert verify(tmp_path, release) == (len(REQUIRED), 1)
    with pytest.raises(ValueError, match='wrong-size'):
        verify(tmp_path, release, require_original=True)
    path = tmp_path / ORIGINAL
    path.parent.mkdir(parents=True)
    path.write_bytes(b'judge')
    assert verify(tmp_path, release, require_original=True) == (len(REQUIRED) + 1, 0)


def test_replaced_or_omitted_public_artifact_fails(tmp_path, release):
    name = sorted(REQUIRED)[0]
    (tmp_path / name).write_bytes(b'other')
    with pytest.raises(ValueError, match='Checksum mismatch'):
        verify(tmp_path, release)
    release['artifacts'] = [row for row in release['artifacts'] if row['path'] != name]
    with pytest.raises(ValueError, match='missing required release evidence'):
        verify(tmp_path, release)


@pytest.mark.parametrize('path', ['../elsewhere', '/dev/null', ORIGINAL])
def test_manifest_rejects_escape_and_duplicate(tmp_path, release, path):
    release['artifacts'].append({'path': path, 'bytes': 0, 'sha256': ''})
    with pytest.raises(ValueError, match='Invalid or duplicate'):
        verify(tmp_path, release)


def test_current_cpu_evidence_cannot_be_dropped_from_the_manifest(tmp_path, release):
    name = 'docs/hackathon-mania/evidence/cortensor_local_2026-12-15.json'
    release['artifacts'] = [row for row in release['artifacts'] if row['path'] != name]
    with pytest.raises(ValueError, match='missing required release evidence'):
        verify(tmp_path, release)
