from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.evaluation.hero_benchmark import (
    build_hero_benchmark_package,
    build_public_synthetic_observations,
    write_hero_benchmark_package,
)
from inventoryflowopt.network.generator import generate_network


def test_hero_benchmark_package_writes_resume_ready_tables(tmp_path: Path) -> None:
    config = load_config("configs/tiny.yaml")
    network = generate_network(config)
    observations = build_public_synthetic_observations(
        config,
        sku_count=4,
        region_count=3,
        day_count=28,
    )
    scenarios = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=5,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )

    package = build_hero_benchmark_package(
        network,
        scenarios,
        scenario_count=2,
        random_seeds=[1, 2],
        solver_name="highs",
        activation_top_k=1,
    )
    written = write_hero_benchmark_package(package, tmp_path)

    assert {path.name for path in written} == {
        "hero_result.md",
        "medium_benchmark_summary.csv",
        "medium_oos_metrics.csv",
        "medium_sparse_ablation.csv",
    }
    assert package.hero_metrics["sku_count"] == 4
    assert package.hero_metrics["warehouse_count"] == config.network.num_warehouses
    assert package.hero_metrics["region_count"] == 3
    assert package.hero_metrics["scenario_count"] == 2
    assert package.hero_metrics["variable_reduction_pct"] > 0
    assert "simulated decision costs" in package.hero_markdown
    assert "not a real Walmart fulfillment network" in package.hero_markdown


def test_run_hero_benchmark_cli_writes_medium_artifacts(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-hero-benchmark",
            "--config",
            "configs/tiny.yaml",
            "--solver",
            "highs",
            "--num-scenarios",
            "2",
            "--train-scenarios",
            "5",
            "--oos-scenarios",
            "2",
            "--random-seeds",
            "1,2",
            "--report-dir",
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(completed.stdout)
    assert summary["tables_written"] == 4
    assert summary["scenario_count"] == 2
    assert summary["demand_source"] == "public synthetic M5-style fixture"
    assert (tmp_path / "medium_benchmark_summary.csv").exists()
    assert (tmp_path / "medium_sparse_ablation.csv").exists()
    assert (tmp_path / "medium_oos_metrics.csv").exists()
    assert (tmp_path / "hero_result.md").exists()

    with (tmp_path / "medium_sparse_ablation.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["comparison"] == "dense_vs_sparse"
    assert float(rows[0]["variable_reduction_pct"]) > 0


def test_resume_doc_and_readme_keep_hero_claims_conservative() -> None:
    readme = Path("README.md").read_text(encoding="utf-8")
    resume = Path("docs/RESUME.md").read_text(encoding="utf-8")

    assert "Stochastic Inventory Placement for E-commerce Fulfillment" in readme
    assert "Hero Result" in readme
    assert "simulated" in readme
    assert "public synthetic M5-style fixture" in readme
    assert "30-second pitch" in resume
    assert "M5 is used as a demand signal only" in resume
    assert "Do not claim" in resume
    assert "real Walmart fulfillment network" in resume


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    src_path = str(Path("src").resolve())
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{existing_pythonpath}" if existing_pythonpath else src_path
    )
    return env
