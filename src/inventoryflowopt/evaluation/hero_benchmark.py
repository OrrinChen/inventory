"""Phase 11 hero benchmark and resume packaging helpers."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from inventoryflowopt.config import InventoryFlowOptConfig
from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.data.demand_transform import DemandObservation
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.evaluation.saa_benchmark import run_same_budget_saa_benchmark
from inventoryflowopt.evaluation.sparse_activation_ablation import (
    run_sparse_activation_ablation,
)
from inventoryflowopt.models.deterministic import solve_deterministic_mean
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.base_stock import build_base_stock_policy
from inventoryflowopt.policies.newsvendor import build_newsvendor_policy


@dataclass(frozen=True)
class HeroBenchmarkPackage:
    """Resume-facing benchmark artifact bundle."""

    hero_metrics: dict[str, Any]
    benchmark_summary_rows: list[dict[str, Any]]
    sparse_ablation_rows: list[dict[str, Any]]
    oos_metric_rows: list[dict[str, Any]]
    hero_markdown: str

    def summary(self) -> dict[str, Any]:
        """Return a compact CLI-friendly summary."""
        return {
            **self.hero_metrics,
            "benchmark_summary_rows": len(self.benchmark_summary_rows),
            "sparse_ablation_rows": len(self.sparse_ablation_rows),
            "oos_metric_rows": len(self.oos_metric_rows),
        }


def build_public_synthetic_observations(
    config: InventoryFlowOptConfig,
    *,
    sku_count: int | None = None,
    region_count: int | None = None,
    day_count: int = 42,
) -> list[DemandObservation]:
    """Build deterministic public M5-style demand observations without raw M5 files."""
    if day_count < config.network.horizon_days * 2:
        raise ValueError("day_count must contain at least two planning horizons")
    selected_skus = sku_count or config.network.num_skus
    selected_regions = region_count or config.network.num_regions
    observations: list[DemandObservation] = []
    for sku_index in range(selected_skus):
        sku_id = f"SKU_{sku_index + 1:04d}"
        source_item_id = f"PUBLIC_ITEM_{sku_index + 1:04d}"
        sku_scale = 0.45 + ((sku_index % 9) + 1) * 0.08
        for region_index in range(selected_regions):
            region_id = f"R_{region_index + 1:02d}"
            source_store_id = f"PUBLIC_STORE_{region_index + 1:02d}"
            region_scale = 0.75 + ((region_index % 5) * 0.12)
            for day_index in range(1, day_count + 1):
                weekly = 1.0 + 0.18 * math.sin(2 * math.pi * day_index / 7)
                trend = 1.0 + (day_index / day_count) * 0.08
                intermittent = 0.0 if (sku_index + region_index + day_index) % 23 == 0 else 1.0
                demand = max(
                    0.0,
                    round(sku_scale * region_scale * weekly * trend * intermittent, 4),
                )
                observations.append(
                    DemandObservation(
                        sku_id=sku_id,
                        region_id=region_id,
                        day_index=day_index,
                        demand=demand,
                        source_item_id=source_item_id,
                        source_store_id=source_store_id,
                    )
                )
    return observations


def build_hero_benchmark_package(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    random_seeds: list[int],
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
    activation_top_k: int = 1,
    demand_source: str = "public synthetic M5-style fixture",
) -> HeroBenchmarkPackage:
    """Run the post-MVP hero benchmark using existing benchmark components."""
    base_stock_metrics = evaluate_policy_oos(
        network,
        scenarios,
        build_base_stock_policy(network, scenarios),
    )
    newsvendor_metrics = evaluate_policy_oos(
        network,
        scenarios,
        build_newsvendor_policy(network, scenarios),
    )
    deterministic = solve_deterministic_mean(
        network,
        scenarios,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
    )
    saa = run_same_budget_saa_benchmark(
        network,
        scenarios,
        scenario_count=scenario_count,
        random_seeds=random_seeds,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
    )
    sparse = run_sparse_activation_ablation(
        network,
        scenarios,
        scenario_count=scenario_count,
        scenario_mode="random",
        selection_seed=random_seeds[0],
        activation_top_k=activation_top_k,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
    )
    hero_metrics = _hero_metrics(
        network,
        scenarios,
        scenario_count=scenario_count,
        demand_source=demand_source,
        sparse_summary=sparse.summary_row.to_row(),
    )
    benchmark_summary_rows = [
        {
            "benchmark_area": "deterministic_baseline",
            "method": "Deterministic mean-demand optimization",
            "scenario_mode": "mean",
            "num_scenarios": 1,
            "run_count": 1,
            "runtime_seconds_mean": deterministic.stats.runtime_seconds,
            "variable_count_mean": deterministic.stats.variable_count,
            "constraint_count_mean": deterministic.stats.constraint_count,
            "oos_total_cost_mean": deterministic.oos_metrics.total_cost,
            "oos_fill_rate_mean": deterministic.oos_metrics.fill_rate,
            "notes": "single deterministic mean-demand solve",
        },
        *[
            {
                "benchmark_area": "same_budget_saa",
                **row.to_row(),
            }
            for row in saa.summary_rows
        ],
        {
            "benchmark_area": "sparse_activation",
            **sparse.summary_row.to_row(),
        },
    ]
    sparse_ablation_rows = [sparse.summary_row.to_row()]
    oos_metric_rows = [
        _oos_row("Base-stock heuristic", "policy", base_stock_metrics.to_row()),
        _oos_row("Newsvendor heuristic", "policy", newsvendor_metrics.to_row()),
        _oos_row(
            "Deterministic mean-demand optimization",
            "mean",
            deterministic.oos_metrics.to_row(),
        ),
        *[
            {
                "method": row.method,
                "scenario_mode": row.scenario_mode,
                "activation": "dense",
                "oos_total_cost": row.oos_total_cost,
                "oos_fill_rate": row.oos_fill_rate,
                "oos_stockout_cost": row.oos_stockout_cost,
                "oos_stockout_rate": row.oos_stockout_rate,
            }
            for row in saa.rows
        ],
        *[
            {
                "method": row.method,
                "scenario_mode": row.scenario_mode,
                "activation": row.activation_mode,
                "oos_total_cost": row.oos_total_cost,
                "oos_fill_rate": row.oos_fill_rate,
                "oos_stockout_cost": row.oos_stockout_cost,
                "oos_stockout_rate": row.oos_stockout_rate,
            }
            for row in sparse.rows
        ],
    ]
    return HeroBenchmarkPackage(
        hero_metrics=hero_metrics,
        benchmark_summary_rows=benchmark_summary_rows,
        sparse_ablation_rows=sparse_ablation_rows,
        oos_metric_rows=oos_metric_rows,
        hero_markdown=render_hero_result(hero_metrics),
    )


def write_hero_benchmark_package(
    package: HeroBenchmarkPackage,
    output_dir: str | Path,
) -> list[Path]:
    """Write Phase 11 hero benchmark artifacts."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    return [
        _write_dict_rows(package.benchmark_summary_rows, target / "medium_benchmark_summary.csv"),
        _write_dict_rows(package.sparse_ablation_rows, target / "medium_sparse_ablation.csv"),
        _write_dict_rows(package.oos_metric_rows, target / "medium_oos_metrics.csv"),
        _write_text(target / "hero_result.md", package.hero_markdown),
    ]


def render_hero_result(hero_metrics: dict[str, Any]) -> str:
    """Render a concise HR-facing hero-result markdown artifact."""
    return "\n".join(
        [
            "# Hero Result",
            "",
            (
                "InventoryFlowOpt is a stochastic inventory placement benchmark for "
                "multi-warehouse e-commerce fulfillment."
            ),
            "",
            "## Key Result",
            "",
            (
                f"On a {hero_metrics['sku_count']}-SKU / "
                f"{hero_metrics['warehouse_count']}-warehouse / "
                f"{hero_metrics['region_count']}-region / "
                f"{hero_metrics['scenario_count']}-scenario public benchmark, sparse "
                "SKU-warehouse activation reduced extensive-form variables "
                f"by {_format_pct(hero_metrics['variable_reduction_pct'])}%, fulfillment arcs "
                f"by {_format_pct(hero_metrics['fulfillment_arc_reduction_pct'])}%, and solve "
                f"time by {_format_pct(hero_metrics['solve_time_reduction_pct'])}% versus dense "
                "SAA on the same selected scenario set, with fill-rate degradation of "
                f"{_format_pct(hero_metrics['fill_rate_degradation'])}."
            ),
            "",
            "## Boundary",
            "",
            (
                "All reported costs are simulated decision costs under a synthetic two-echelon "
                "fulfillment network. The public run uses a public synthetic M5-style fixture; "
                "optional local runs may use M5-derived demand signals when raw M5 files are "
                "available. This is not a real Walmart fulfillment network."
            ),
            "",
        ]
    )


def _hero_metrics(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    demand_source: str,
    sparse_summary: dict[str, Any],
) -> dict[str, Any]:
    sku_count = len({row.sku_id for row in scenarios.demand_rows})
    region_count = len({row.region_id for row in scenarios.demand_rows})
    return {
        "demand_source": demand_source,
        "sku_count": sku_count,
        "warehouse_count": len(network.warehouses),
        "region_count": region_count,
        "horizon_days": scenarios.split.horizon_days,
        "scenario_count": scenario_count,
        "variable_reduction_pct": sparse_summary["variable_reduction_pct"],
        "constraint_reduction_pct": sparse_summary["constraint_reduction_pct"],
        "solve_time_reduction_pct": sparse_summary["solve_time_reduction_pct"],
        "fulfillment_arc_reduction_pct": sparse_summary["fulfillment_arc_reduction_pct"],
        "oos_cost_change_pct": sparse_summary["oos_cost_change_pct"],
        "fill_rate_degradation": sparse_summary["fill_rate_degradation"],
    }


def _oos_row(method: str, scenario_mode: str, metrics: dict[str, Any]) -> dict[str, Any]:
    total_demand = float(metrics["total_demand"])
    shortage_units = float(metrics["shortage_units"])
    return {
        "method": method,
        "scenario_mode": scenario_mode,
        "activation": "policy" if scenario_mode == "policy" else "dense",
        "oos_total_cost": metrics["total_cost"],
        "oos_fill_rate": metrics["fill_rate"],
        "oos_stockout_cost": metrics["stockout_cost"],
        "oos_stockout_rate": 0.0 if total_demand == 0 else round(shortage_units / total_demand, 6),
    }


def _write_dict_rows(rows: list[dict[str, Any]], path: Path) -> Path:
    if not rows:
        raise ValueError(f"cannot write empty table: {path}")
    fieldnames = sorted({key for row in rows for key in row})
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def _write_text(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def _format_pct(value: Any) -> str:
    return f"{float(value):.1f}"
