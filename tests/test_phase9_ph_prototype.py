from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide
from inventoryflowopt.network.generator import generate_network
from inventoryflowopt.solvers.ph_prototype import (
    create_ph_scenario,
    run_serial_ph_prototype_comparison,
)


def test_ph_scenario_creator_exposes_root_nonanticipative_variables() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=5)
    scenario = create_ph_scenario(network, scenarios, scenario_id="train_001")

    assert scenario.scenario_id == "train_001"
    assert scenario.root_node_name == "ROOT"
    assert scenario.probability > 0
    assert any(name.startswith("place[") for name in scenario.nonanticipative_variables)
    assert any(name.startswith("replenish[") for name in scenario.nonanticipative_variables)
    assert scenario.demand_row_count > 0


def test_serial_ph_prototype_compares_consensus_against_extensive_form() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=5)

    result = run_serial_ph_prototype_comparison(
        network,
        scenarios,
        scenario_count=2,
        selection_seed=11,
        solver_name="highs",
    )

    assert result.extensive_form_row.method == "extensive_form_saa"
    assert result.ph_row.method == "serial_ph_style_consensus"
    assert result.extensive_form_row.scenario_ids == result.ph_row.scenario_ids
    assert result.ph_row.ph_iterations == 1
    assert result.ph_row.is_parallel == "false"
    assert result.ph_row.oos_total_cost >= 0
    assert "not industrial MPI scaling" in result.ph_row.notes
    assert result.summary()["row_count"] == 2


def test_run_ph_prototype_cli_writes_comparison_report(tmp_path: Path) -> None:
    output_dir = tmp_path / "ph"
    report_dir = tmp_path / "reports"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-ph-prototype",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            "examples/m5_sales_tiny.csv",
            "--solver",
            "highs",
            "--num-scenarios",
            "2",
            "--train-scenarios",
            "5",
            "--oos-scenarios",
            "2",
            "--selection-seed",
            "11",
            "--output-dir",
            str(output_dir),
            "--report-dir",
            str(report_dir),
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(completed.stdout)
    assert summary["num_scenarios"] == 2
    assert summary["row_count"] == 2
    assert summary["industrial_mpi_scaling_claim"] == "false"
    assert summary["tables_written"] == 2

    raw_path = output_dir / "ph_prototype_comparison.csv"
    report_path = report_dir / "ph_prototype_comparison.csv"
    assert raw_path.exists()
    assert report_path.exists()
    with report_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert {row["method"] for row in rows} == {
        "extensive_form_saa",
        "serial_ph_style_consensus",
    }
    assert all(row["industrial_mpi_scaling_claim"] == "false" for row in rows)
    assert any("not industrial MPI scaling" in row["notes"] for row in rows)


def _network_and_scenarios(train_scenarios: int):
    config = load_config("configs/tiny.yaml")
    network = generate_network(config)
    sales = load_m5_sales_wide("examples/m5_sales_tiny.csv")
    observations = transform_sales_to_demand(sales)
    scenarios = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=train_scenarios,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )
    return network, scenarios


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    src_path = str(Path("src").resolve())
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{existing_pythonpath}" if existing_pythonpath else src_path
    )
    return env
