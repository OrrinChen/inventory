from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide
from inventoryflowopt.models.deterministic import (
    build_deterministic_model,
    solve_deterministic_mean,
)
from inventoryflowopt.network.generator import generate_network


def test_deterministic_pyomo_model_has_core_constraints() -> None:
    network, scenarios = _network_and_scenarios()

    model_data = build_deterministic_model(network, scenarios)

    assert model_data.model.demand_balance
    assert model_data.model.inventory_balance
    assert model_data.model.warehouse_capacity
    assert model_data.model.replenishment_capacity
    assert model_data.variable_count > 0
    assert model_data.constraint_count > 0


def test_deterministic_mean_model_solves_with_highs_and_evaluates_oos() -> None:
    network, scenarios = _network_and_scenarios()

    result = solve_deterministic_mean(
        network, scenarios, solver_name="highs", time_limit_seconds=60
    )

    assert result.stats.termination_condition.lower() in {"optimal", "terminationcondition.optimal"}
    assert result.stats.objective_value >= 0
    assert result.stats.variable_count > 0
    assert result.stats.constraint_count > 0
    assert result.plan.policy_name == "deterministic_mean"
    assert result.deterministic_metrics.fill_rate >= 0
    assert 0 <= result.oos_metrics.fill_rate <= 1


def test_solve_deterministic_cli_writes_solution_tables(tmp_path: Path) -> None:
    output_dir = tmp_path / "deterministic"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "solve-deterministic",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            "examples/m5_sales_tiny.csv",
            "--solver",
            "highs",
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

    summary = json.loads(completed.stdout)
    assert summary["policy_name"] == "deterministic_mean"
    assert summary["solver_name"] == "highs"
    assert summary["tables_written"] == 5
    assert summary["model_stats"]["variable_count"] > 0
    assert (output_dir / "placement.csv").exists()
    assert (output_dir / "replenishment.csv").exists()
    assert (output_dir / "model_stats.csv").exists()
    assert (output_dir / "deterministic_metrics.csv").exists()
    assert (output_dir / "oos_metrics.csv").exists()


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
