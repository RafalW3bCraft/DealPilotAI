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
    ("dev",): (118, "a0cc22921dd9aa2723dbc7e6463412a58c14bcd8ea64689a2c7f40232adc0fc4"),
    ("reactive",): (116, "9df4a4ba302f1833b2c7f83525c1689bc00d4d9a67601c7043c4c4a449c35e1b"),
    ("cortensor",): (132, "4765bf34aa393761032f04627a25f773c2c5c3fcf8fbaa8b49432755bc66d47c"),
    ("flagsmith",): (121, "142ea18908a3d6ff561066d747a65df369b97af465f71de959d31f788c757fa4"),
    ("all",): (160, "837c2103bc497bcbbc777f27b8ec06b8f0586dba633f25c7cf04fed6274e7aa8"),
}


def reviewed_baseline_bytes(projected):
    """Retain every historical golden, allowing only reviewed security fixes.

    GHSA-vfhw-gfwp-vxfj / CVE-2026-141555 fixes the former0.4.6 pin in0.4.7.
    All profiles include core. Reject missing, older or unreviewed newer pins;
    GHSA-v72p-9mx4-gh3c and related local lock advisories require filelock4.3.0.
    Normalize exactly these two reviewed lines, preserving all other goldens.
    """
    assert projected.splitlines().count('lxml-html-clean==0.4.7') == 1
    assert 'lxml-html-clean==0.4.6\n' not in projected
    assert projected.splitlines().count('filelock==4.3.0') == 1
    assert 'filelock==4.2.5\n' not in projected
    return projected.replace('lxml-html-clean==0.4.7\n', 'lxml-html-clean==0.4.6\n').replace(
        'filelock==4.3.0\n', 'filelock==4.2.5\n').encode()


@pytest.mark.parametrize('version', ['4.2.5', '4.2.12', '4.5.1'])
def test_baseline_rejects_vulnerable_or_unreviewed_filelock_versions(version):
    with pytest.raises(AssertionError):
        reviewed_baseline_bytes(f'filelock=={version}\nlxml-html-clean==0.4.7\n')


@pytest.mark.parametrize("profiles,expected", list(BASELINE.items()))
def test_projection_preserves_existing_pins_except_reviewed_security_fix(profiles, expected):
    projector = importlib.import_module("scripts.project_requirements")
    manifest = projector.parse_manifest((ROOT / "requirements.txt").read_text())
    projected = projector.project(manifest, profiles)
    assert len(projected.splitlines()) == expected[0]
    assert hashlib.sha256(reviewed_baseline_bytes(projected)).hexdigest() == expected[1]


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


def test_empty_manifest_cannot_generate_a_successful_empty_install():
    projector = importlib.import_module("scripts.project_requirements")
    with pytest.raises(ValueError, match="no pinned packages"):
        projector.parse_manifest("# No dependency records\n\n")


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
    with pytest.raises(ValueError):
        projector.project(manifest, [])


def test_projector_cli_runs_from_other_directory_and_emits_only_pins(tmp_path):
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/project_requirements.py"), "--profile", "runtime", "--profile", "qday"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert hashlib.sha256(reviewed_baseline_bytes(result.stdout)).hexdigest() == BASELINE[("runtime", "qday")][1]


def test_cli_defaults_to_the_existing_runtime_profile(capsys):
    projector = importlib.import_module("scripts.project_requirements")
    assert projector.main([]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert hashlib.sha256(reviewed_baseline_bytes(output.out)).hexdigest() == BASELINE[("runtime",)][1]


def test_cli_manifest_failure_emits_no_partial_dependency_output(monkeypatch, capsys):
    projector = importlib.import_module("scripts.project_requirements")

    def invalid_manifest(text):
        raise ValueError("Invalid canonical dependency record")

    monkeypatch.setattr(projector, "parse_manifest", invalid_manifest)
    with pytest.raises(SystemExit) as result:
        projector.main(["--profile", "all"])
    assert result.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "Invalid canonical dependency record" in output.err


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
