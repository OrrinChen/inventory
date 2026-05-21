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
from inventoryflowopt.evaluation.final_report import (
    build_final_report_package,
    write_final_report_package,
)
from inventoryflowopt.network.generator import generate_network


def test_final_report_package_contains_required_benchmark_methods() -> None:
    network, scenarios = _network_and_scenarios()

    package = build_final_report_package(
        network,
        scenarios,
        scenario_count=2,
        selection_seed=11,
        solver_name="highs",
    )

    methods = [row.method for row in package.benchmark_rows]
    assert methods == [
        "Base-stock heuristic",
        "Newsvendor heuristic",
        "Deterministic mean-demand optimization",
        "Random SAA",
        "Random SAA",
        "Scenario-reduced SAA",
    ]
    assert [row.activation for row in package.benchmark_rows] == [
        "policy",
        "policy",
        "dense",
        "dense",
        "sparse",
        "sparse",
    ]
    assert all(row.oos_total_cost >= 0 for row in package.benchmark_rows)
    assert all(0 <= row.fill_rate <= 1 for row in package.benchmark_rows)
    assert all(
        row.evaluation_window == "held-out OOS demand paths" for row in package.benchmark_rows
    )
    assert "TBD" not in package.first_screen_markdown
    assert "synthetic two-echelon fulfillment network" in package.final_report_markdown
    assert "same scenario budget" in package.final_report_markdown


def test_final_report_writer_outputs_readme_first_screen_and_report(tmp_path: Path) -> None:
    network, scenarios = _network_and_scenarios()
    package = build_final_report_package(
        network,
        scenarios,
        scenario_count=2,
        selection_seed=11,
        solver_name="highs",
    )

    written = write_final_report_package(package, tmp_path)

    assert {path.name for path in written} == {
        "README_FIRST_SCREEN_TABLE.md",
        "final_report.md",
        "model_stats.csv",
        "oos_metrics.csv",
        "results_summary.csv",
    }
    first_screen = (tmp_path / "README_FIRST_SCREEN_TABLE.md").read_text(encoding="utf-8")
    final_report = (tmp_path / "final_report.md").read_text(encoding="utf-8")
    assert "| Method | Scenarios | Activation | Variables | Runtime" in first_screen
    assert "real Walmart fulfillment network" in final_report
    assert "dense-vs-sparse activation" in final_report
    assert "random-SAA-vs-scenario-reduced-SAA" in final_report

    with (tmp_path / "results_summary.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    assert {row["evaluation_window"] for row in rows} == {"held-out OOS demand paths"}


def test_run_final_report_cli_writes_phase10_artifacts(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-final-report",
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
            "--report-dir",
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(completed.stdout)
    assert summary["benchmark_rows"] == 6
    assert summary["report_dir"] == str(tmp_path)
    assert summary["tables_written"] == 5
    assert (tmp_path / "results_summary.csv").exists()
    assert (tmp_path / "oos_metrics.csv").exists()
    assert (tmp_path / "model_stats.csv").exists()
    assert (tmp_path / "README_FIRST_SCREEN_TABLE.md").exists()
    assert (tmp_path / "final_report.md").exists()


def test_readme_first_screen_uses_final_benchmark_language() -> None:
    readme = Path("README.md").read_text(encoding="utf-8")

    assert "## First-Screen Benchmark" in readme
    first_screen = readme.split("## First-Screen Benchmark", maxsplit=1)[1].split(
        "## Boundary", maxsplit=1
    )[0]
    assert "TBD" not in first_screen
    assert "held-out demand paths" in first_screen
    assert "synthetic two-echelon fulfillment network" in first_screen


def _network_and_scenarios():
    config = load_config("configs/tiny.yaml")
    network = generate_network(config)
    sales = load_m5_sales_wide("examples/m5_sales_tiny.csv")
    observations = transform_sales_to_demand(
        sales,
        max_skus=config.network.num_skus,
        max_regions=config.network.num_regions,
    )
    scenarios = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=5,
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
