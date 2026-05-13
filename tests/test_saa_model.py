from __future__ import annotations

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
from inventoryflowopt.models.deterministic import solve_deterministic_mean
from inventoryflowopt.models.extensive_form_saa import build_saa_model, solve_random_saa
from inventoryflowopt.network.generator import generate_network


def test_saa_first_stage_variables_are_shared_across_scenarios() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=3)

    model_data = build_saa_model(network, scenarios, scenario_count=3)

    assert len(model_data.model.place) == len(model_data.model.SKU) * len(
        model_data.model.WAREHOUSE
    )
    assert len(model_data.model.replenish) == (
        len(model_data.model.SKU)
        * len(model_data.model.FC)
        * len(model_data.model.WAREHOUSE)
        * len(model_data.model.PERIOD)
    )
    assert len(model_data.scenario_ids) == 3


def test_saa_recourse_variables_are_scenario_specific() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=3)

    model_data = build_saa_model(network, scenarios, scenario_count=3)

    assert model_data.model.FULFILL_ARC.dimen == 5
    assert len(model_data.model.ending_inventory) == (
        len(model_data.model.SCENARIO)
        * len(model_data.model.SKU)
        * len(model_data.model.WAREHOUSE)
        * len(model_data.model.PERIOD)
    )


def test_saa_model_uses_train_scenario_probabilities() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=3)

    model_data = build_saa_model(network, scenarios, scenario_count=3)

    assert sum(model_data.scenario_probabilities.values()) == pytest.approx(1.0)
    assert set(model_data.scenario_probabilities) == set(model_data.scenario_ids)
    assert all(probability > 0 for probability in model_data.scenario_probabilities.values())


def test_one_scenario_saa_matches_single_scenario_deterministic_objective() -> None:
    network, scenarios = _network_and_scenarios(train_scenarios=1)

    saa = solve_random_saa(network, scenarios, scenario_count=1, solver_name="highs")
    deterministic = solve_deterministic_mean(network, scenarios, solver_name="highs")

    assert saa.stats.objective_value == pytest.approx(deterministic.stats.objective_value, abs=1e-4)
    assert saa.plan.policy_name == "random_saa"
    assert 0 <= saa.oos_metrics.fill_rate <= 1


def test_solve_saa_cli_writes_solution_tables(tmp_path: Path) -> None:
    output_dir = tmp_path / "saa"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "solve-saa",
            "--config",
            "configs/tiny.yaml",
            "--sales-csv",
            "examples/m5_sales_tiny.csv",
            "--solver",
            "highs",
            "--scenario-mode",
            "random",
            "--num-scenarios",
            "3",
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
    assert summary["policy_name"] == "random_saa"
    assert summary["scenario_mode"] == "random"
    assert summary["num_scenarios"] == 3
    assert summary["tables_written"] == 5
    assert summary["model_stats"]["variable_count"] > 0
    assert (output_dir / "placement.csv").exists()
    assert (output_dir / "replenishment.csv").exists()
    assert (output_dir / "model_stats.csv").exists()
    assert (output_dir / "saa_train_metrics.csv").exists()
    assert (output_dir / "oos_metrics.csv").exists()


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
