"""Phase 12A local scale-up benchmark helpers."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.evaluation.sparse_activation_ablation import (
    run_sparse_activation_ablation,
)
from inventoryflowopt.network.schema import SyntheticNetwork


@dataclass(frozen=True)
class ScaleupBenchmarkPackage:
    """Scale-up benchmark rows and rendered markdown."""

    summary_metrics: dict[str, Any]
    sparse_ablation_rows: list[dict[str, Any]]
    oos_rows: list[dict[str, Any]]
    markdown: str

    def summary(self) -> dict[str, Any]:
        """Return a compact CLI-friendly summary."""
        return {
            **self.summary_metrics,
            "sparse_ablation_rows": len(self.sparse_ablation_rows),
            "oos_rows": len(self.oos_rows),
        }


def build_scaleup_benchmark_package(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    selection_seed: int,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
    activation_top_k: int = 1,
    benchmark_label: str = "local_scaleup",
    demand_source: str = "public synthetic M5-style fixture",
) -> ScaleupBenchmarkPackage:
    """Build a local scale-up dense-vs-sparse SAA benchmark package."""
    result = run_sparse_activation_ablation(
        network,
        scenarios,
        scenario_count=scenario_count,
        scenario_mode="random",
        selection_seed=selection_seed,
        activation_top_k=activation_top_k,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
    )
    sparse_summary = result.summary_row.to_row()
    summary_metrics = _summary_metrics(
        network,
        scenarios,
        scenario_count=scenario_count,
        benchmark_label=benchmark_label,
        demand_source=demand_source,
        sparse_summary=sparse_summary,
    )
    oos_rows = [
        {
            "benchmark_label": benchmark_label,
            "method": row.method,
            "scenario_mode": row.scenario_mode,
            "activation_mode": row.activation_mode,
            "num_scenarios": row.num_scenarios,
            "oos_total_cost": row.oos_total_cost,
            "oos_fill_rate": row.oos_fill_rate,
            "oos_stockout_cost": row.oos_stockout_cost,
            "oos_stockout_rate": row.oos_stockout_rate,
            "solve_time_seconds": row.solve_time_seconds,
            "variable_count": row.variable_count,
            "constraint_count": row.constraint_count,
        }
        for row in result.rows
    ]
    return ScaleupBenchmarkPackage(
        summary_metrics=summary_metrics,
        sparse_ablation_rows=[{"benchmark_label": benchmark_label, **sparse_summary}],
        oos_rows=oos_rows,
        markdown=render_scaleup_report(summary_metrics),
    )


def write_scaleup_benchmark_package(
    package: ScaleupBenchmarkPackage,
    output_dir: str | Path,
) -> list[Path]:
    """Write local scale-up benchmark artifacts."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    return [
        _write_dict_rows([package.summary_metrics], target / "local_scale_benchmark_summary.csv"),
        _write_dict_rows(package.sparse_ablation_rows, target / "local_scale_sparse_ablation.csv"),
        _write_dict_rows(package.oos_rows, target / "local_scale_oos_metrics.csv"),
        _write_text(target / "local_scale_benchmark.md", package.markdown),
    ]


def render_scaleup_report(summary_metrics: dict[str, Any]) -> str:
    """Render a concise scale-up report."""
    return "\n".join(
        [
            "# Local Scale-Up Benchmark",
            "",
            (
                f"Benchmark label: `{summary_metrics['benchmark_label']}`. Demand source: "
                f"{summary_metrics['demand_source']}."
            ),
            "",
            "## Result",
            "",
            (
                "Maintained simulated OOS fill rate while reducing solve time by "
                f"{_format_pct(summary_metrics['solve_time_reduction_pct'])}%, variables by "
                f"{_format_pct(summary_metrics['variable_reduction_pct'])}%, and fulfillment "
                f"arcs by {_format_pct(summary_metrics['fulfillment_arc_reduction_pct'])}% "
                "versus dense SAA on the same selected scenario set."
            ),
            "",
            "## Scale",
            "",
            (
                f"{summary_metrics['sku_count']} SKUs, {summary_metrics['warehouse_count']} "
                f"warehouses, {summary_metrics['region_count']} demand regions, "
                f"{summary_metrics['horizon_days']} days, and "
                f"{summary_metrics['scenario_count']} train scenarios."
            ),
            "",
            "## Boundary",
            "",
            (
                "This is a local scale-up benchmark, not production scale. Costs are simulated "
                "decision costs under a synthetic fulfillment network. Raw M5 data is optional "
                "and never committed."
            ),
            "",
        ]
    )


def _summary_metrics(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    benchmark_label: str,
    demand_source: str,
    sparse_summary: dict[str, Any],
) -> dict[str, Any]:
    return {
        "benchmark_label": benchmark_label,
        "demand_source": demand_source,
        "sku_count": len({row.sku_id for row in scenarios.demand_rows}),
        "warehouse_count": len(network.warehouses),
        "region_count": len({row.region_id for row in scenarios.demand_rows}),
        "horizon_days": scenarios.split.horizon_days,
        "scenario_count": scenario_count,
        "variable_reduction_pct": sparse_summary["variable_reduction_pct"],
        "constraint_reduction_pct": sparse_summary["constraint_reduction_pct"],
        "solve_time_reduction_pct": sparse_summary["solve_time_reduction_pct"],
        "fulfillment_arc_reduction_pct": sparse_summary["fulfillment_arc_reduction_pct"],
        "oos_cost_change_pct": sparse_summary["oos_cost_change_pct"],
        "fill_rate_change": sparse_summary["fill_rate_change"],
        "fill_rate_degradation": sparse_summary["fill_rate_degradation"],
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
