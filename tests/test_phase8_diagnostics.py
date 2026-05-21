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
from inventoryflowopt.evaluation.diagnostics import (
    build_stress_diagnostics,
    write_diagnostic_rows,
)
from inventoryflowopt.network.generator import generate_network
from inventoryflowopt.policies.base_stock import build_base_stock_policy


def test_phase8_stress_configs_exist_and_encode_required_stress_modes() -> None:
    config_paths = {
        "capacity": Path("configs/stress_capacity.yaml"),
        "stockout": Path("configs/stress_stockout.yaml"),
        "sla": Path("configs/stress_sla.yaml"),
        "long_tail": Path("configs/stress_long_tail.yaml"),
        "regional_spike": Path("configs/stress_regional_spike.yaml"),
    }

    configs = {name: load_config(path) for name, path in config_paths.items()}

    assert (
        configs["capacity"].stress.capacity_tightness
        < load_config("configs/tiny.yaml").stress.capacity_tightness
    )
    assert configs["stockout"].stress.demand_scale > 1.0
    assert configs["stockout"].stress.stockout_penalty_scale > 1.0
    assert configs["sla"].stress.sla_tightness > 1.0
    assert configs["long_tail"].stress.long_tail_sku_ratio > 0.5
    assert configs["regional_spike"].stress.regional_skew > 0.5


def test_stress_diagnostics_identify_required_bottlenecks(tmp_path: Path) -> None:
    network, scenarios, plan = _network_scenarios_and_plan("configs/stress_capacity.yaml")

    rows = build_stress_diagnostics(
        network,
        scenarios,
        plan,
        scenario_name="stress_capacity",
        activation_top_k=1,
    )

    bottlenecks = {row.bottleneck for row in rows}
    assert {
        "warehouse_capacity",
        "top_stockout_sku",
        "sla_bottleneck",
        "sparse_removed_arcs",
    } <= bottlenecks
    assert all(row.evidence for row in rows)
    assert all(row.suggested_action for row in rows)

    output_path = write_diagnostic_rows(rows, tmp_path)
    with output_path.open(newline="", encoding="utf-8") as handle:
        written = list(csv.DictReader(handle))
    assert len(written) == len(rows)
    assert {"scenario_name", "bottleneck", "entity_id", "evidence", "suggested_action"} <= set(
        written[0]
    )


def test_diagnose_cli_writes_stress_diagnostics_report(tmp_path: Path) -> None:
    output_dir = tmp_path / "diagnostics"
    report_dir = tmp_path / "reports"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "inventoryflowopt.cli",
            "diagnose",
            "--config",
            "configs/stress_capacity.yaml",
            "--sales-csv",
            "examples/m5_sales_tiny.csv",
            "--policy",
            "base_stock",
            "--train-scenarios",
            "3",
            "--oos-scenarios",
            "2",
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
    assert summary["scenario_name"] == "stress_capacity"
    assert summary["diagnostic_rows"] >= 4
    assert {
        "warehouse_capacity",
        "top_stockout_sku",
        "sla_bottleneck",
        "sparse_removed_arcs",
    } <= set(summary["bottlenecks"])
    assert (output_dir / "diagnostics.csv").exists()
    assert (report_dir / "stress_diagnostics.csv").exists()


def _network_scenarios_and_plan(config_path: str):
    config = load_config(config_path)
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
        train_scenarios=3,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )
    plan = build_base_stock_policy(network, scenarios)
    return network, scenarios, plan


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    src_path = str(Path("src").resolve())
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{existing_pythonpath}" if existing_pythonpath else src_path
    )
    return env
