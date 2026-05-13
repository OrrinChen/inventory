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
from inventoryflowopt.evaluation.saa_benchmark import run_same_budget_saa_benchmark
from inventoryflowopt.network.generator import generate_network
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
from inventoryflowopt.scenarios.scenario_reduction import reduce_train_scenarios_by_clustering


def test_clustering_reduction_returns_same_budget_medoid_bundle() -> None:
    _network, scenarios = _network_and_scenarios(train_scenarios=5)

    reduced = reduce_train_scenarios_by_clustering(scenarios, scenario_count=2)

    original_train_ids = {header.scenario_id for header in scenarios.train_scenarios}
    reduced_train_ids = {header.scenario_id for header in reduced.train_scenarios}
    reduced_demand_ids = {row.scenario_id for row in reduced.demand_rows if row.set_name == "train"}
    assert len(reduced.train_scenarios) == 2
    assert reduced_train_ids <= original_train_ids
    assert reduced_demand_ids == reduced_train_ids
    assert len(reduced.oos_scenarios) == len(scenarios.oos_scenarios)
    assert sum(row.probability for row in reduced.train_probabilities) == 1.0
    assert all(row.probability > 0 for row in reduced.train_probabilities)


def test_random_selection_uses_same_budget_and_seeded_subset() -> None:
    _network, scenarios = _network_and_scenarios(train_scenarios=5)

    selected_a = select_random_train_scenarios(scenarios, scenario_count=2, seed=11)
    selected_b = select_random_train_scenarios(scenarios, scenario_count=2, seed=12)

    assert len(selected_a.train_scenarios) == 2
    assert len(selected_b.train_scenarios) == 2
    assert {row.scenario_id for row in selected_a.train_probabilities} != {
        row.scenario_id for row in selected_b.train_probabilities
    }
    assert sum(row.probability for row in selected_a.train_probabilities) == 1.0


def test_same_budget_benchmark_runs_random_controls_and_reduced_saa() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=5)

    result = run_same_budget_saa_benchmark(
        network,
        scenarios,
        scenario_count=2,
        random_seeds=[11, 12],
        solver_name="highs",
        time_limit_seconds=60,
    )

    rows = result.rows
    assert [row.scenario_mode for row in rows].count("random") == 2
    assert [row.scenario_mode for row in rows].count("reduced") == 1
    assert {row.num_scenarios for row in rows} == {2}
    assert all(row.variable_count > 0 for row in rows)
    assert all(row.constraint_count > 0 for row in rows)
    assert all(0 <= row.oos_fill_rate <= 1 for row in rows)
    assert all(0 <= row.oos_stockout_rate <= 1 for row in rows)
    assert all(row.sla_policy == "strict_eligibility" for row in rows)

    summary_rows = result.summary_rows
    assert {row.scenario_mode for row in summary_rows} == {"random", "reduced"}
    random_summary = next(row for row in summary_rows if row.scenario_mode == "random")
    reduced_summary = next(row for row in summary_rows if row.scenario_mode == "reduced")
    assert random_summary.run_count == 2
    assert random_summary.oos_total_cost_std > 0
    assert reduced_summary.run_count == 1
    assert reduced_summary.oos_total_cost_std == 0.0
    assert random_summary.num_scenarios == reduced_summary.num_scenarios == 2


def test_run_saa_benchmark_cli_writes_same_n_comparison_table(tmp_path: Path) -> None:
    output_dir = tmp_path / "benchmark"
    report_dir = tmp_path / "reports"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-saa-benchmark",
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
            "--random-seeds",
            "11,12",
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
    assert summary["random_control_runs"] == 2
    assert summary["reduced_runs"] == 1
    assert summary["tables_written"] == 3

    table_path = output_dir / "saa_benchmark.csv"
    summary_path = output_dir / "saa_benchmark_summary.csv"
    report_path = report_dir / "ablation_scenario_reduction.csv"
    assert table_path.exists()
    assert summary_path.exists()
    assert report_path.exists()
    with table_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with summary_path.open(newline="", encoding="utf-8") as handle:
        summary_rows = list(csv.DictReader(handle))

    assert len(rows) == 3
    assert {row["scenario_mode"] for row in rows} == {"random", "reduced"}
    assert {row["num_scenarios"] for row in rows} == {"2"}
    assert {"oos_total_cost", "oos_fill_rate", "oos_stockout_rate", "sla_penalty_cost"} <= set(
        rows[0]
    )
    assert {row["scenario_mode"] for row in summary_rows} == {"random", "reduced"}
    assert {
        "oos_total_cost_mean",
        "oos_total_cost_std",
        "oos_fill_rate_mean",
        "oos_fill_rate_std",
        "oos_stockout_rate_mean",
        "sla_penalty_cost_mean",
        "runtime_seconds_mean",
    } <= set(summary_rows[0])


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
