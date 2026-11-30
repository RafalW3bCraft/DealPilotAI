"""Canonical dependency migration and fail-closed runtime projection contracts."""

import hashlib
import importlib
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
# Normalized, sorted pre-migration manifests. Changing pins requires review.
BASELINE = {
    ("runtime",): (114, "0a804acd243ddae25c2b658c07d5cc48ff8bf66563b08eee1d56cd2ab5251629"),
    ("runtime", "qday"): (131, "72de071c6828fb99c0da8e1bee58085f0cb238ce6c449ef439733458b47d3f4e"),
    ("all",): (160, "837c2103bc497bcbbc777f27b8ec06b8f0586dba633f25c7cf04fed6274e7aa8"),
}


@pytest.mark.parametrize("profiles,expected", list(BASELINE.items()))
def test_projection_preserves_every_existing_pin_without_security_downgrades(profiles, expected):
    projector = importlib.import_module("scripts.project_requirements")
    manifest = projector.parse_manifest((ROOT / "requirements.txt").read_text())
    projected = projector.project(manifest, profiles)
    assert len(projected.splitlines()) == expected[0]
    assert hashlib.sha256(projected.encode()).hexdigest() == expected[1]


@pytest.mark.parametrize("line", [
    "-r another.txt", "-c another.lock", "--index-url https://example.test/",
    "package>=1 # profiles: core", "package==1", "package==1 # profiles: unknown",
    "package==1; python_version<'3.14' # profiles: core",
    "package @ https://example.test/a.whl # profiles: core",
])
def test_manifest_rejects_unpinned_or_unreviewed_install_directives(line):
    projector = importlib.import_module("scripts.project_requirements")
    with pytest.raises(ValueError):
        projector.parse_manifest(line)


def test_manifest_rejects_normalized_duplicates_even_if_versions_match():
    projector = importlib.import_module("scripts.project_requirements")
    with pytest.raises(ValueError, match="Duplicate"):
        projector.parse_manifest("Pydantic_Core==2.46.5 # profiles: core\npydantic-core==2.46.5 # profiles: dev\n")


def test_projection_is_sorted_deterministic_and_always_contains_core():
    projector = importlib.import_module("scripts.project_requirements")
    manifest = projector.parse_manifest(
        "zebra==3 # profiles: dev\nshared==2 # profiles: core,dev\nalpha==1 # profiles: core\n"
    )
    assert projector.project(manifest, ["runtime"]) == "alpha==1\nshared==2\n"
    assert projector.project(manifest, ["dev"]) == "alpha==1\nshared==2\nzebra==3\n"
    assert projector.project(manifest, ["dev", "dev", "runtime"]) == projector.project(manifest, ["dev"])
    with pytest.raises(ValueError):
        projector.project(manifest, ["arbitrary"])


def test_projector_cli_runs_from_other_directory_and_emits_only_pins(tmp_path):
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/project_requirements.py"), "--profile", "runtime", "--profile", "qday"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert hashlib.sha256(result.stdout.encode()).hexdigest() == BASELINE[("runtime", "qday")][1]


def test_active_install_consumers_use_canonical_manifest():
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    dockerfile = (ROOT / "deployment/Dockerfile").read_text()
    for superseded in (
        "requirements.lock", "requirements-dev.txt", "requirements-reactive.txt",
        "requirements-qday.txt", "requirements-cortensor.txt", "requirements-flagsmith.txt",
    ):
        assert superseded not in ci
        assert superseded not in dockerfile
    assert '"3.13"' in ci and '"3.14"' in ci
    assert "scripts/project_requirements.py" in dockerfile
