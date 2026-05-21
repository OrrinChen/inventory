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
from inventoryflowopt.evaluation.sparse_activation_ablation import (
    run_sparse_activation_ablation,
)
from inventoryflowopt.models.extensive_form_saa import build_saa_model
from inventoryflowopt.network.generator import generate_network
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios


def test_sparse_saa_uses_same_scenarios_and_reduces_model_size() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=5)
    selected = select_random_train_scenarios(scenarios, scenario_count=2, seed=11)

    dense = build_saa_model(
        network,
        selected,
        scenario_count=2,
        activation_mode="dense",
    )
    sparse = build_saa_model(
        network,
        selected,
        scenario_count=2,
        activation_mode="sparse",
        activation_top_k=1,
    )

    assert dense.scenario_ids == sparse.scenario_ids
    assert dense.activation_mode == "dense"
    assert sparse.activation_mode == "sparse"
    assert sparse.active_fulfillment_arc_count < dense.active_fulfillment_arc_count
    assert sparse.variable_count < dense.variable_count
    assert sparse.constraint_count < dense.constraint_count
    assert sparse.build_time_seconds >= 0


def test_sparse_activation_ablation_reports_reductions_and_degradation() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=5)

    result = run_sparse_activation_ablation(
        network,
        scenarios,
        scenario_count=2,
        scenario_mode="random",
        selection_seed=11,
        activation_top_k=1,
        solver_name="highs",
    )

    assert [row.activation_mode for row in result.rows] == ["dense", "sparse"]
    assert result.rows[0].scenario_ids == result.rows[1].scenario_ids
    assert result.summary_row.variable_reduction_pct > 0
    assert result.summary_row.constraint_reduction_pct > 0
    assert result.summary_row.oos_cost_change_pct >= 0
    assert result.summary_row.fill_rate_degradation >= 0
    assert "same scenario set" in result.summary_row.notes


def test_run_sparse_ablation_cli_writes_dense_vs_sparse_tables(tmp_path: Path) -> None:
    output_dir = tmp_path / "sparse_ablation"
    report_dir = tmp_path / "reports"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-sparse-ablation",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            "examples/m5_sales_tiny.csv",
            "--solver",
            "highs",
            "--scenario-mode",
            "random",
            "--num-scenarios",
            "2",
            "--train-scenarios",
            "5",
            "--oos-scenarios",
            "2",
            "--selection-seed",
            "11",
            "--activation-top-k",
            "1",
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
    assert summary["scenario_mode"] == "random"
    assert summary["num_scenarios"] == 2
    assert summary["dense_scenario_ids"] == summary["sparse_scenario_ids"]
    assert summary["tables_written"] == 3
    assert summary["variable_reduction_pct"] > 0
    assert summary["constraint_reduction_pct"] > 0

    raw_path = output_dir / "sparse_activation_ablation.csv"
    summary_path = output_dir / "sparse_activation_summary.csv"
    report_path = report_dir / "ablation_sparse_activation.csv"
    assert raw_path.exists()
    assert summary_path.exists()
    assert report_path.exists()
    with raw_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with summary_path.open(newline="", encoding="utf-8") as handle:
        summary_rows = list(csv.DictReader(handle))

    assert {row["activation_mode"] for row in rows} == {"dense", "sparse"}
    assert len({row["scenario_ids"] for row in rows}) == 1
    assert {
        "build_time_seconds",
        "solve_time_seconds",
        "variable_count",
        "constraint_count",
        "oos_total_cost",
        "oos_fill_rate",
    } <= set(rows[0])
    assert summary_rows[0]["comparison"] == "dense_vs_sparse"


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
