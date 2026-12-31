"""Opt-in OpenMinion echo turn. Echo is not a model-backed recommendation."""

import os
import subprocess
import sys

import pytest

from integrations.cortensor.advisor import ProcurementAdvisor, OpenMinionRunner
from tests.commerce.test_cortensor import _catalog


pytestmark = pytest.mark.skipif(os.getenv("CORTENSOR_LIVE") != "1", reason="set CORTENSOR_LIVE=1")


def test_openminion_echo_turn_stays_catalog_priced(tmp_path, monkeypatch):
    home = tmp_path / "openminion-home"
    home.mkdir()
    monkeypatch.setenv("OPENMINION_HOME", str(home))
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "openminion",
            "config",
            "init",
            "--provider",
            "echo",
            "--force",
            "--storage-location",
            "config",
        ],
        check=True,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    config = home / ".openminion" / "agents.json"
    assert config.is_file(), completed.stderr
    advice = ProcurementAdvisor(
        _catalog(),
        runner=OpenMinionRunner(str(config)),
        provider="echo",
    ).advise("headphones", budget="30")
    assert advice["model_backed"] is False
    assert advice["selected"]["sku"] == "HP-2"
    assert advice["quote"]["total"] == "25.00"
    assert advice["runtime_note"] == "openminion turn completed"
    assert advice["sdk_diagnostics"]["run_state"] == "completed"
    # The echo provider cannot deliver the typed final answer required to
    # expose SDK text. Its independently calculated catalog fallback still works.
    assert advice["sdk_diagnostics"]["finalization_status"] != "final_answer"
    assert advice["sdk_text"] == ""
