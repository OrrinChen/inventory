from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide
from inventoryflowopt.network.generator import generate_network
from inventoryflowopt.solvers.ph_prototype import (
    create_ph_scenario,
    run_serial_ph_prototype_comparison,
)
from inventoryflowopt.solvers.progressive_hedging import (
    create_mpisppy_inventory_scenario,
    run_mpisppy_ph_comparison,
    run_progressive_hedging_comparison,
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


def test_progressive_hedging_runs_true_multi_round_iterations() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=5)

    result = run_progressive_hedging_comparison(
        network,
        scenarios,
        scenario_count=2,
        selection_seed=11,
        solver_name="highs",
        rho=0.5,
        max_iterations=3,
        convergence_threshold=0.0,
    )

    assert result.extensive_form_row.method == "extensive_form_saa"
    assert result.ph_row.method == "progressive_hedging"
    assert result.ph_row.ph_iterations == 3
    assert result.ph_row.is_parallel == "false"
    assert result.ph_row.oos_total_cost >= 0
    assert len(result.iteration_rows) == 4
    assert result.iteration_rows[0].iteration == 0
    assert result.iteration_rows[-1].iteration == 3
    assert all(row.scenario_count == 2 for row in result.iteration_rows)
    assert "multi-round quadratic PH" in result.ph_row.notes


def test_mpisppy_scenario_creator_attaches_root_node_when_available() -> None:
    _skip_if_mpisppy_runtime_missing()
    network, scenarios = _network_and_scenarios(train_scenarios=5)

    model = create_mpisppy_inventory_scenario(
        "train_001",
        network=network,
        scenarios=scenarios,
        scenario_count=5,
    )

    assert hasattr(model, "_mpisppy_node_list")
    assert model._mpisppy_node_list[0].name == "ROOT"
    assert model._mpisppy_node_list[0].nonant_vardata_list
    assert hasattr(model, "_mpisppy_probability")
    assert float(model._mpisppy_probability) > 0


def test_mpisppy_ph_backend_runs_when_available() -> None:
    _skip_if_mpisppy_runtime_missing()
    network, scenarios = _network_and_scenarios(train_scenarios=5)

    result = run_mpisppy_ph_comparison(
        network,
        scenarios,
        scenario_count=2,
        selection_seed=11,
        solver_name="highs",
        rho=0.5,
        max_iterations=1,
    )

    assert result.ph_row.method == "mpisppy_ph"
    assert result.ph_row.ph_iterations == 1
    assert result.ph_row.industrial_mpi_scaling_claim == "false"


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


def test_run_ph_prototype_cli_writes_progressive_hedging_reports(tmp_path: Path) -> None:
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
            "--algorithm",
            "progressive_hedging",
            "--ph-iterations",
            "2",
            "--rho",
            "0.5",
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
    assert summary["row_count"] == 2
    assert summary["ph_iterations"] == 2
    assert summary["tables_written"] == 4

    comparison_path = report_dir / "ph_prototype_comparison.csv"
    history_path = report_dir / "ph_iteration_history.csv"
    assert comparison_path.exists()
    assert history_path.exists()
    with comparison_path.open(newline="", encoding="utf-8") as handle:
        comparison_rows = list(csv.DictReader(handle))
    assert {row["method"] for row in comparison_rows} == {
        "extensive_form_saa",
        "progressive_hedging",
    }
    with history_path.open(newline="", encoding="utf-8") as handle:
        history_rows = list(csv.DictReader(handle))
    assert [row["iteration"] for row in history_rows] == ["0", "1", "2"]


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


def _skip_if_mpisppy_runtime_missing() -> None:
    try:
        import mpisppy.utils.sputils  # noqa: F401
    except Exception as exc:
        pytest.skip(f"mpi-sppy runtime unavailable: {exc}")
