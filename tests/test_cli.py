from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    src_path = str(Path("src").resolve())
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{existing_pythonpath}" if existing_pythonpath else src_path
    )
    return env


def test_cli_help_smoke() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "inventoryflowopt.cli", "--help"],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    assert "Stochastic inventory placement" in result.stdout
    assert "describe-config" in result.stdout


def test_describe_config_outputs_json_summary() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "describe-config",
            "--config",
            "configs/tiny.yaml",
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(result.stdout)
    assert summary["experiment"] == "tiny"
    assert summary["network"]["skus"] == 50
    assert summary["solver"] == "highs"


def test_generate_network_writes_tables(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "generate-network",
            "--config",
            "configs/tiny.yaml",
            "--output-dir",
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(result.stdout)
    assert summary["tables_written"] == 6
    assert summary["output_dir"] == str(tmp_path)
    assert (tmp_path / "skus.csv").exists()
    assert (tmp_path / "warehouse_regions.csv").exists()
