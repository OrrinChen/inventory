"""Phase 10 final report package builder."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.evaluation.metrics import OosMetrics
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.models.deterministic import solve_deterministic_mean
from inventoryflowopt.models.extensive_form_saa import SaaResult, solve_random_saa
from inventoryflowopt.models.model_stats import ModelStats
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.base_stock import build_base_stock_policy
from inventoryflowopt.policies.newsvendor import build_newsvendor_policy
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
from inventoryflowopt.scenarios.scenario_reduction import reduce_train_scenarios_by_clustering

FIRST_SCREEN_HEADER = (
    "| Method | Scenarios | Activation | Variables | Runtime | OOS Cost | Fill Rate | "
    "Stockout | SLA Penalty |"
)


@dataclass(frozen=True)
class FinalBenchmarkRow:
    """One README-facing benchmark row."""

    method: str
    scenarios: str
    activation: str
    variables: int | str
    constraints: int | str
    runtime_seconds: float | str
    oos_total_cost: float
    fill_rate: float
    stockout_cost: float
    sla_penalty: float
    evaluation_window: str
    notes: str

    def to_row(self) -> dict[str, Any]:
        """Return a CSV-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class FinalReportPackage:
    """Final benchmark rows and rendered markdown artifacts."""

    benchmark_rows: list[FinalBenchmarkRow]
    oos_rows: list[dict[str, Any]]
    model_rows: list[dict[str, Any]]
    first_screen_markdown: str
    final_report_markdown: str

    def summary(self) -> dict[str, Any]:
        """Return a CLI-friendly summary."""
        return {
            "benchmark_rows": len(self.benchmark_rows),
            "oos_rows": len(self.oos_rows),
            "model_rows": len(self.model_rows),
        }


def build_final_report_package(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    selection_seed: int,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
    activation_top_k: int = 1,
) -> FinalReportPackage:
    """Build the final Phase 10 report package from held-out OOS metrics."""
    base_stock = build_base_stock_policy(network, scenarios)
    newsvendor = build_newsvendor_policy(network, scenarios)
    base_stock_metrics = evaluate_policy_oos(network, scenarios, base_stock)
    newsvendor_metrics = evaluate_policy_oos(network, scenarios, newsvendor)

    deterministic = solve_deterministic_mean(
        network,
        scenarios,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
    )
    selected_random = select_random_train_scenarios(
        scenarios,
        scenario_count=scenario_count,
        seed=selection_seed,
    )
    random_dense = solve_random_saa(
        network,
        selected_random,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode="random",
        activation_mode="dense",
        activation_top_k=activation_top_k,
    )
    random_sparse = solve_random_saa(
        network,
        selected_random,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode="random",
        activation_mode="sparse",
        activation_top_k=activation_top_k,
    )
    reduced = reduce_train_scenarios_by_clustering(scenarios, scenario_count=scenario_count)
    reduced_sparse = solve_random_saa(
        network,
        reduced,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode="reduced",
        activation_mode="sparse",
        activation_top_k=activation_top_k,
    )

    benchmark_rows = [
        _policy_row("Base-stock heuristic", base_stock_metrics),
        _policy_row("Newsvendor heuristic", newsvendor_metrics),
        _deterministic_row(deterministic.stats, deterministic.oos_metrics),
        _saa_row("Random SAA", random_dense),
        _saa_row("Random SAA", random_sparse),
        _saa_row("Scenario-reduced SAA", reduced_sparse),
    ]
    oos_rows = [
        _named_metrics_row("Base-stock heuristic", base_stock_metrics),
        _named_metrics_row("Newsvendor heuristic", newsvendor_metrics),
        _named_metrics_row("Deterministic mean-demand optimization", deterministic.oos_metrics),
        _named_metrics_row("Random SAA dense", random_dense.oos_metrics),
        _named_metrics_row("Random SAA sparse", random_sparse.oos_metrics),
        _named_metrics_row("Scenario-reduced SAA sparse", reduced_sparse.oos_metrics),
    ]
    model_rows = [
        _stats_row(deterministic.stats),
        _stats_row(random_dense.stats),
        _stats_row(random_sparse.stats),
        _stats_row(reduced_sparse.stats),
    ]
    first_screen = render_first_screen_table(benchmark_rows)
    final_report = render_final_report(benchmark_rows)
    return FinalReportPackage(
        benchmark_rows=benchmark_rows,
        oos_rows=oos_rows,
        model_rows=model_rows,
        first_screen_markdown=first_screen,
        final_report_markdown=final_report,
    )


def write_final_report_package(
    package: FinalReportPackage,
    output_dir: str | Path,
) -> list[Path]:
    """Write Phase 10 final report artifacts."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    written = [
        _write_dict_rows(
            [row.to_row() for row in package.benchmark_rows],
            target / "results_summary.csv",
        ),
        _write_dict_rows(package.oos_rows, target / "oos_metrics.csv"),
        _write_dict_rows(package.model_rows, target / "model_stats.csv"),
        _write_text(target / "README_FIRST_SCREEN_TABLE.md", package.first_screen_markdown),
        _write_text(target / "final_report.md", package.final_report_markdown),
    ]
    return written


def render_first_screen_table(rows: list[FinalBenchmarkRow]) -> str:
    """Render the README first-screen benchmark table."""
    lines = [
        "# README First-Screen Table",
        "",
        "All costs are simulated decision costs under a synthetic two-echelon fulfillment network.",
        "Metrics are evaluated on held-out demand paths.",
        "",
        FIRST_SCREEN_HEADER,
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(_markdown_row(row) for row in rows)
    lines.extend(
        [
            "",
            "Notes:",
            "- Scenario-reduced SAA is compared against random SAA with the same scenario budget.",
            (
                "- Sparse activation is compared against dense SAA with the same selected "
                "scenario set."
            ),
            "- M5 contributes demand signals only; this is not a real Walmart fulfillment network.",
            "",
        ]
    )
    return "\n".join(lines)


def render_final_report(rows: list[FinalBenchmarkRow]) -> str:
    """Render a concise final report markdown artifact."""
    return "\n".join(
        [
            "# InventoryFlowOpt Final Report",
            "",
            (
                "InventoryFlowOpt benchmarks stochastic inventory placement and replenishment "
                "policies using M5-derived demand signals and a synthetic two-echelon "
                "fulfillment network."
            ),
            (
                "It does not use a real Walmart fulfillment network, real replenishment logs, "
                "or true retailer inventory costs."
            ),
            "",
            "## First-Screen Benchmark",
            "",
            *_first_screen_table_lines(rows),
            "",
            "## Required Controls",
            "",
            "- random-SAA-vs-scenario-reduced-SAA uses the same scenario budget.",
            "- dense-vs-sparse activation uses the same selected scenario set and solver.",
            (
                "- deterministic planning, heuristic baselines, and SAA variants are "
                "evaluated on held-out demand paths."
            ),
            "",
            "## Boundary",
            "",
            (
                "All results are simulated decision costs under configured synthetic network, "
                "cost, capacity, and SLA assumptions. They are not real Walmart fulfillment "
                "outcomes."
            ),
            "",
        ]
    )


def _first_screen_table_lines(rows: list[FinalBenchmarkRow]) -> list[str]:
    return [
        FIRST_SCREEN_HEADER,
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[_markdown_row(row) for row in rows],
    ]


def _markdown_row(row: FinalBenchmarkRow) -> str:
    return (
        f"| {row.method} | {row.scenarios} | {row.activation} | "
        f"{_format_value(row.variables)} | {_format_runtime(row.runtime_seconds)} | "
        f"{row.oos_total_cost:.4f} | {row.fill_rate:.4f} | {row.stockout_cost:.4f} | "
        f"{row.sla_penalty:.4f} |"
    )


def _policy_row(method: str, metrics: OosMetrics) -> FinalBenchmarkRow:
    return FinalBenchmarkRow(
        method=method,
        scenarios="-",
        activation="policy",
        variables="-",
        constraints="-",
        runtime_seconds="-",
        oos_total_cost=metrics.total_cost,
        fill_rate=metrics.fill_rate,
        stockout_cost=metrics.stockout_cost,
        sla_penalty=0.0,
        evaluation_window="held-out OOS demand paths",
        notes="non-solver heuristic baseline",
    )


def _deterministic_row(stats: ModelStats, metrics: OosMetrics) -> FinalBenchmarkRow:
    return FinalBenchmarkRow(
        method="Deterministic mean-demand optimization",
        scenarios="mean",
        activation="dense",
        variables=stats.variable_count,
        constraints=stats.constraint_count,
        runtime_seconds=stats.runtime_seconds,
        oos_total_cost=metrics.total_cost,
        fill_rate=metrics.fill_rate,
        stockout_cost=metrics.stockout_cost,
        sla_penalty=0.0,
        evaluation_window="held-out OOS demand paths",
        notes="mean-demand optimization baseline",
    )


def _saa_row(method: str, result: SaaResult) -> FinalBenchmarkRow:
    return FinalBenchmarkRow(
        method=method,
        scenarios=str(result.num_scenarios),
        activation=result.activation_mode,
        variables=result.stats.variable_count,
        constraints=result.stats.constraint_count,
        runtime_seconds=result.stats.runtime_seconds,
        oos_total_cost=result.oos_metrics.total_cost,
        fill_rate=result.oos_metrics.fill_rate,
        stockout_cost=result.oos_metrics.stockout_cost,
        sla_penalty=0.0,
        evaluation_window="held-out OOS demand paths",
        notes=(
            "same selected scenario set"
            if result.scenario_mode == "random"
            else "clustering-based scenario reduction with same N"
        ),
    )


def _named_metrics_row(method: str, metrics: OosMetrics) -> dict[str, Any]:
    row = metrics.to_row()
    row["method"] = method
    row["evaluation_window"] = "held-out OOS demand paths"
    return row


def _stats_row(stats: ModelStats) -> dict[str, Any]:
    return stats.to_row()


def _write_dict_rows(rows: list[dict[str, Any]], path: Path) -> Path:
    if not rows:
        raise ValueError(f"cannot write empty final report table: {path.name}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def _write_text(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def _format_value(value: int | str) -> str:
    return str(value)


def _format_runtime(value: float | str) -> str:
    if isinstance(value, str):
        return value
    return f"{value:.4f}s"
