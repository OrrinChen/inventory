from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.evaluation.hero_benchmark import build_public_synthetic_observations
from inventoryflowopt.evaluation.scaleup_benchmark import (
    build_scaleup_benchmark_package,
    write_scaleup_benchmark_package,
)
from inventoryflowopt.network.generator import generate_network


def test_scaleup_package_separates_local_scale_artifacts(tmp_path: Path) -> None:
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

    package = build_scaleup_benchmark_package(
        network,
        scenarios,
        scenario_count=2,
        selection_seed=11,
        solver_name="highs",
        activation_top_k=1,
        benchmark_label="test_scaleup",
    )
    written = write_scaleup_benchmark_package(package, tmp_path)

    assert {path.name for path in written} == {
        "local_scale_benchmark.md",
        "local_scale_benchmark_summary.csv",
        "local_scale_oos_metrics.csv",
        "local_scale_sparse_ablation.csv",
    }
    assert package.summary_metrics["benchmark_label"] == "test_scaleup"
    assert package.summary_metrics["sku_count"] == 4
    assert package.summary_metrics["variable_reduction_pct"] > 0
    assert "Maintained simulated OOS fill rate" in package.markdown
    assert "not production scale" in package.markdown


def test_run_scaleup_benchmark_cli_writes_scaleup_artifacts(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "run-scaleup-benchmark",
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
            "--selection-seed",
            "11",
            "--synthetic-skus",
            "4",
            "--synthetic-regions",
            "3",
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
    assert summary["demand_source"] == "public synthetic M5-style fixture"
    assert summary["scenario_count"] == 2
    assert (tmp_path / "local_scale_benchmark.md").exists()
    assert (tmp_path / "local_scale_benchmark_summary.csv").exists()
    assert (tmp_path / "local_scale_sparse_ablation.csv").exists()
    assert (tmp_path / "local_scale_oos_metrics.csv").exists()

    with (tmp_path / "local_scale_sparse_ablation.csv").open(
        newline="",
        encoding="utf-8",
    ) as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["comparison"] == "dense_vs_sparse"
    assert float(rows[0]["variable_reduction_pct"]) > 0


def test_docs_put_service_preservation_before_model_size() -> None:
    readme = Path("README.md").read_text(encoding="utf-8")
    resume = Path("docs/RESUME.md").read_text(encoding="utf-8")

    assert "Maintained simulated OOS fill rate" in readme
    assert readme.index("Maintained simulated OOS fill rate") < readme.index("59.8%")
    assert "local scale-up benchmark" in readme
    assert "not production scale" in readme
    assert "Maintained simulated OOS fill rate" in resume
    assert "local scale-up" in resume


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    src_path = str(Path("src").resolve())
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{existing_pythonpath}" if existing_pythonpath else src_path
    )
    return env
