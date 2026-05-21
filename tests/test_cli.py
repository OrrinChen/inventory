from __future__ import annotations

import csv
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


def test_sample_scenarios_writes_tables(tmp_path: Path) -> None:
    sales_path = _write_m5_fixture(tmp_path)
    output_dir = tmp_path / "scenario_tables"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "sample-scenarios",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            str(sales_path),
            "--output-dir",
            str(output_dir),
            "--train-scenarios",
            "3",
            "--oos-scenarios",
            "2",
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(result.stdout)
    assert summary["tables_written"] == 3
    assert summary["train_scenarios"] == 3
    assert summary["oos_scenarios"] == 2
    assert (output_dir / "demand_scenarios.csv").exists()
    assert (output_dir / "scenario_probabilities.csv").exists()
    assert (output_dir / "scenario_split.csv").exists()


def test_run_policy_writes_plan_and_oos_metrics(tmp_path: Path) -> None:
    sales_path = _write_m5_fixture(tmp_path)
    output_dir = tmp_path / "policy_output"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-policy",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            str(sales_path),
            "--policy",
            "base_stock",
            "--output-dir",
            str(output_dir),
            "--train-scenarios",
            "3",
            "--oos-scenarios",
            "2",
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(result.stdout)
    assert summary["policy_name"] == "base_stock"
    assert summary["tables_written"] == 3
    assert summary["metrics"]["oos_scenarios"] == 2
    assert 0 <= summary["metrics"]["fill_rate"] <= 1
    assert (output_dir / "placement.csv").exists()
    assert (output_dir / "replenishment.csv").exists()
    assert (output_dir / "oos_metrics.csv").exists()


def _write_m5_fixture(tmp_path: Path) -> Path:
    path = tmp_path / "m5_sales_tiny.csv"
    day_columns = [f"d_{day}" for day in range(1, 29)]
    rows = [
        _sales_row("FOODS_1_001_CA_1", "FOODS_1_001", "CA_1", "CA", 1, day_columns),
        _sales_row("FOODS_1_001_TX_1", "FOODS_1_001", "TX_1", "TX", 2, day_columns),
        _sales_row("FOODS_1_002_CA_1", "FOODS_1_002", "CA_1", "CA", 3, day_columns),
        _sales_row("FOODS_1_002_TX_1", "FOODS_1_002", "TX_1", "TX", 4, day_columns),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["id", "item_id", "dept_id", "cat_id", "store_id", "state_id", *day_columns],
        )
        writer.writeheader()
        writer.writerows(rows)
    return path


def _sales_row(
    row_id: str,
    item_id: str,
    store_id: str,
    state_id: str,
    base: int,
    day_columns: list[str],
) -> dict[str, str | int]:
    row: dict[str, str | int] = {
        "id": row_id,
        "item_id": item_id,
        "dept_id": "FOODS_1",
        "cat_id": "FOODS",
        "store_id": store_id,
        "state_id": state_id,
    }
    for index, column in enumerate(day_columns, start=1):
        row[column] = base + (index % 5)
    return row
