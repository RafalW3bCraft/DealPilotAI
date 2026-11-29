"""Artifact guards only; never start a browser, provider or experiment."""
from pathlib import Path

import pytest

from scripts.flagsmith_demo import prepare_artifacts


def test_new_recording_gets_its_own_evidence_path(tmp_path):
    output = tmp_path / 'new' / 'judge.webm'
    evidence = prepare_artifacts(output)
    assert evidence == output.parent / 'evidence' / 'judge-browser.json'
    assert evidence.parent.is_dir()
    assert not evidence.exists()


@pytest.mark.parametrize('existing', ['video', 'evidence'])
def test_previous_artifact_is_preserved(tmp_path, existing):
    output = tmp_path / 'judge.webm'
    evidence = tmp_path / 'evidence' / 'judge-browser.json'
    evidence.parent.mkdir()
    target = output if existing == 'video' else evidence
    target.write_bytes(b'previous evidence')
    with pytest.raises(ValueError, match='exists'):
        prepare_artifacts(output)
    assert target.read_bytes() == b'previous evidence'


@pytest.mark.parametrize('existing', ['video', 'evidence'])
def test_broken_symlink_is_not_replaced(tmp_path, existing):
    output = tmp_path / 'judge.webm'
    evidence = tmp_path / 'evidence' / 'judge-browser.json'
    evidence.parent.mkdir()
    target = output if existing == 'video' else evidence
    target.symlink_to(tmp_path / 'missing')
    with pytest.raises(ValueError, match='exists'):
        prepare_artifacts(output)
    assert target.is_symlink()


def test_recording_container_extension_is_honest(tmp_path):
    with pytest.raises(ValueError, match='webm'):
        prepare_artifacts(tmp_path / 'mislabelled.mp4')
    assert list(Path(tmp_path).iterdir()) == []
