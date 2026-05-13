from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pyomo.environ as pyo

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide
from inventoryflowopt.models.deterministic import build_deterministic_model
from inventoryflowopt.models.milp_activation import (
    build_milp_activation_model,
    solve_milp_activation,
    write_milp_activation_summary,
)
from inventoryflowopt.network.generator import generate_network


def test_milp_activation_model_adds_binary_stocking_decisions() -> None:
    network, scenarios = _network_and_scenarios()
    lp_model = build_deterministic_model(network, scenarios)

    milp_model = build_milp_activation_model(
        network,
        scenarios,
        fixed_stocking_cost=0.25,
        max_active_warehouses_per_sku=1,
    )

    assert milp_model.model.stock_active
    assert all(variable.domain is pyo.Binary for variable in milp_model.model.stock_active.values())
    assert milp_model.model.place_activation_link
    assert milp_model.model.replenish_activation_link
    assert milp_model.model.max_active_warehouses_per_sku
    assert milp_model.variable_count > lp_model.variable_count
    assert milp_model.constraint_count > lp_model.constraint_count
    assert milp_model.binary_variable_count == len(milp_model.model.SKU) * len(
        milp_model.model.WAREHOUSE
    )


def test_milp_activation_solves_and_respects_max_active_warehouses() -> None:
    network, scenarios = _network_and_scenarios()

    result = solve_milp_activation(
        network,
        scenarios,
        solver_name="highs",
        time_limit_seconds=60,
        fixed_stocking_cost=0.25,
        max_active_warehouses_per_sku=1,
    )

    assert result.plan.policy_name == "milp_activation"
    assert result.stats.model_name == "milp_activation"
    assert result.stats.termination_condition.lower() in {"optimal", "terminationcondition.optimal"}
    assert result.binary_variable_count > 0
    assert result.active_pair_count <= result.binary_variable_count
    active_by_sku: dict[str, int] = {}
    for row in result.activation_rows:
        if row.active:
            active_by_sku[row.sku_id] = active_by_sku.get(row.sku_id, 0) + 1
    assert all(active_count <= 1 for active_count in active_by_sku.values())
    assert 0 <= result.oos_metrics.fill_rate <= 1


def test_solve_milp_activation_cli_writes_extension_artifacts(tmp_path: Path) -> None:
    output_dir = tmp_path / "milp_activation"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "solve-milp-activation",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            "examples/m5_sales_tiny.csv",
            "--solver",
            "highs",
            "--fixed-stocking-cost",
            "0.25",
            "--max-active-warehouses-per-sku",
            "1",
            "--train-scenarios",
            "3",
            "--oos-scenarios",
            "2",
            "--output-dir",
            str(output_dir),
        ],
        check=True,
        capture_output=True,
        env=_subprocess_env(),
        text=True,
    )

    summary = json.loads(completed.stdout)
    assert summary["policy_name"] == "milp_activation"
    assert summary["tables_written"] == 6
    assert summary["binary_variable_count"] > 0
    assert (output_dir / "placement.csv").exists()
    assert (output_dir / "replenishment.csv").exists()
    assert (output_dir / "model_stats.csv").exists()
    assert (output_dir / "deterministic_metrics.csv").exists()
    assert (output_dir / "oos_metrics.csv").exists()
    assert (output_dir / "milp_activation.csv").exists()


def test_milp_extension_summary_and_docs_are_conservative(tmp_path: Path) -> None:
    network, scenarios = _network_and_scenarios()
    result = solve_milp_activation(
        network,
        scenarios,
        solver_name="highs",
        time_limit_seconds=60,
        fixed_stocking_cost=0.25,
        max_active_warehouses_per_sku=1,
    )

    summary_path = write_milp_activation_summary(result, tmp_path)

    with summary_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["model_name"] == "milp_activation"
    assert rows[0]["fixed_stocking_cost"] == "0.25"
    assert rows[0]["max_active_warehouses_per_sku"] == "1"

    readme = Path("README.md").read_text(encoding="utf-8")
    resume = Path("docs/RESUME.md").read_text(encoding="utf-8")
    assert "limited MILP extension" in readme
    assert "small-instance" in readme
    assert "not production scale" in readme
    assert "limited MILP" in resume
    assert "fixed stocking costs" in resume


def _network_and_scenarios():
    config = load_config("configs/tiny.yaml")
    network = generate_network(config)
    sales = load_m5_sales_wide("examples/m5_sales_tiny.csv")
    observations = transform_sales_to_demand(sales)
    scenarios = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=3,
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
