from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.evaluation.decision_focused_learning import (
    build_quantile_selection_table,
    compare_model_selection_strategies,
)
from src.evaluation.main_experiment import (
    build_baseline_forecast_set,
    run_main_experiment,
)
from src.evaluation.stress_tests import load_cost_scenarios
from src.reports.tables import build_report_tables

REQUIRED_REPORT_TABLES = {
    "forecast_metrics",
    "rmse_vs_inventory_cost",
    "model_policy_cost",
    "cost_frontier",
    "decision_selection",
    "quantile_selection",
}


@dataclass(frozen=True)
class ReportArtifact:
    """Generated Markdown and source tables for the final report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def build_markdown_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization under Uncertainty",
    assumptions: Sequence[str] | None = None,
    limitations: Sequence[str] | None = None,
    reproducibility_commands: Sequence[str] | None = None,
) -> str:
    """Render the final report Markdown from prepared report tables."""
    _validate_tables(tables)
    assumptions = list(assumptions or _default_assumptions())
    limitations = list(limitations or _default_limitations())
    reproducibility_commands = list(reproducibility_commands or _default_repro_commands())

    sections = [
        f"# {title}",
        _problem_framing_section(),
        _dataset_assumptions_section(assumptions),
        _forecasting_section(tables["forecast_metrics"]),
        _inventory_simulator_section(),
        _inventory_policies_section(),
        _cost_scenarios_section(tables["quantile_selection"]),
        _main_experiment_section(tables["rmse_vs_inventory_cost"]),
        _stress_tests_section(tables["cost_frontier"]),
        _decision_focused_section(tables["decision_selection"]),
        _failure_analysis_section(),
        _limitations_section(limitations),
        _reproducibility_section(reproducibility_commands),
    ]
    return "\n\n".join(sections).strip() + "\n"


def build_demo_report() -> ReportArtifact:
    """Build a synthetic no-data report that exercises the complete reporting path."""
    result = _demo_main_result()
    scenarios = load_cost_scenarios(Path("configs/cost_scenarios.yaml"))
    selected_scenarios = {name: scenarios[name] for name in ["balanced", "high_stockout_penalty"]}
    selection = compare_model_selection_strategies(result.main_table)
    quantiles = build_quantile_selection_table(
        selected_scenarios,
        available_quantiles=[0.50, 0.80, 0.90, 0.95],
    )
    tables = build_report_tables(result, selection, quantiles)
    markdown = build_markdown_report(tables=tables)
    return ReportArtifact(markdown=markdown, tables=tables)


def write_demo_report(output_path: Path) -> ReportArtifact:
    """Write the synthetic final-report demo to disk and return the report artifact."""
    artifact = build_demo_report()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(artifact.markdown, encoding="utf-8")
    return artifact


def _problem_framing_section() -> str:
    return "\n".join(
        [
            "## Problem Framing",
            "",
            "The core thesis is `forecast accuracy != decision quality`.",
            "This report evaluates whether lower forecast error translates into lower simulated "
            "inventory cost under explicit holding-cost, stockout-cost, and lead-time assumptions.",
            "",
            "Primary comparison: RMSE rank vs inventory cost rank.",
        ]
    )


def _dataset_assumptions_section(assumptions: Sequence[str]) -> str:
    return "\n".join(
        [
            "## Dataset and Simulation Assumptions",
            "",
            *[f"- {assumption}" for assumption in assumptions],
        ]
    )


def _forecasting_section(forecast_metrics: pd.DataFrame) -> str:
    return "\n".join(
        [
            "## Forecasting Baselines",
            "",
            "The current report path uses deterministic baselines and labels heuristic "
            "uncertainty envelopes separately from calibrated probabilistic forecasts.",
            "",
            _markdown_table(forecast_metrics.head(8)),
        ]
    )


def _inventory_simulator_section() -> str:
    return "\n".join(
        [
            "## Inventory Simulator",
            "",
            "The simulator uses lost sales, daily review, lead-time order arrivals, on-hand "
            "inventory, incoming orders, holding cost, stockout cost, ordering cost, fill rate, "
            "service level, and tail shortage risk diagnostics.",
        ]
    )


def _inventory_policies_section() -> str:
    return "\n".join(
        [
            "## Inventory Policies",
            "",
            "- Point forecast plus safety stock.",
            "- Newsvendor quantile policy using the cost-implied critical ratio.",
            "- Service-level policy using a target quantile.",
            "- CVaR-style robust policy using upper-tail shortage-risk buffering.",
        ]
    )


def _cost_scenarios_section(quantile_selection: pd.DataFrame) -> str:
    return "\n".join(
        [
            "## Cost Scenarios",
            "",
            "M5 does not provide real inventory logs, replenishment lead times, or stockout "
            "penalties. Costs in this report are configurable simulation assumptions.",
            "",
            _markdown_table(quantile_selection),
        ]
    )


def _main_experiment_section(rmse_vs_cost: pd.DataFrame) -> str:
    return "\n".join(
        [
            "## Main Experiment",
            "",
            "The main experiment joins forecast metrics to downstream decision metrics so "
            "forecast-error rankings can be compared with inventory-cost rankings.",
            "",
            _markdown_table(rmse_vs_cost.head(12)),
        ]
    )


def _stress_tests_section(cost_frontier: pd.DataFrame) -> str:
    return "\n".join(
        [
            "## Stress Tests",
            "",
            "Stress-test tables support lead-time, cost-ratio, and demand-shock analysis. "
            "The synthetic demo report shows the cost frontier fields used for these plots.",
            "",
            _markdown_table(cost_frontier.head(12)),
        ]
    )


def _decision_focused_section(selection: pd.DataFrame) -> str:
    return "\n".join(
        [
            "## Decision-Focused Tuning",
            "",
            "Decision-focused selection compares the model selected by forecast error against "
            "the model selected by downstream validation inventory cost.",
            "",
            _markdown_table(selection),
        ]
    )


def _failure_analysis_section() -> str:
    return "\n".join(
        [
            "## Failure Analysis",
            "",
            "- Lower RMSE can still understock when stockout penalties dominate.",
            "- Heuristic quantile envelopes are useful for policy plumbing but are not calibrated.",
            "- Simulated costs must not be described as real Walmart or M5 inventory outcomes.",
            "- Full-data conclusions remain blocked until local M5 CSVs are configured and run.",
        ]
    )


def _limitations_section(limitations: Sequence[str]) -> str:
    return "\n".join(
        [
            "## Known Limitations",
            "",
            *[f"- {limitation}" for limitation in limitations],
        ]
    )


def _reproducibility_section(commands: Sequence[str]) -> str:
    rendered = "\n".join(commands)
    return "\n".join(
        [
            "## Reproducibility Guide",
            "",
            "Run the validation and report smoke checks from the `inventory/` project root.",
            "",
            "```bash",
            rendered,
            "```",
        ]
    )


def _default_assumptions() -> list[str]:
    return [
        "This synthetic demo exercises the full report path without requiring local M5 files.",
        "M5 demand data is the intended demand source for real runs.",
        "M5 does not provide real inventory logs, true replenishment lead times, or "
        "stockout penalties.",
        "Inventory costs, lead times, and service-level targets are scenario assumptions.",
        "Current quantile columns may be heuristic envelopes unless supplied by a "
        "calibrated model.",
    ]


def _default_limitations() -> list[str]:
    return [
        "Local M5 CSV paths are not configured in this workspace.",
        "The committed report artifact is a synthetic demo, not a final empirical M5 result.",
        "LightGBM, conformal intervals, and calibrated probabilistic forecasts are deferred.",
        "Backorder simulation is deferred; the simulator currently uses lost sales.",
    ]


def _default_repro_commands() -> list[str]:
    return [
        "python3 -m pytest",
        "python3 -m ruff check .",
        "python3 -m ruff format --check .",
        "python3 -m src.reports.report_builder --demo",
    ]


def _demo_main_result():
    dates = pd.date_range("2020-01-01", periods=14, freq="D")
    demand = pd.DataFrame(
        {
            "id": "demo_item",
            "date": dates,
            "demand": [10, 12, 11, 15, 9, 13, 14, 18, 16, 15, 20, 19, 21, 17],
        }
    )
    cutoff = pd.Timestamp("2020-01-10")
    horizon = 4
    forecasts = build_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        moving_average_window=3,
    )
    evaluation_demand = demand[
        (demand["date"] > cutoff) & (demand["date"] <= cutoff + pd.Timedelta(days=horizon))
    ]
    return run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        scenario_names=["balanced", "high_stockout_penalty"],
        initial_inventory=20.0,
        lead_time_days=1,
    )


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    formatted = frame.copy()
    for column in formatted.select_dtypes(include="number").columns:
        formatted[column] = formatted[column].map(lambda value: f"{value:.3f}")
    columns = [str(column) for column in formatted.columns]
    rows = [
        [str(value) for value in row]
        for row in formatted.astype(object).itertuples(index=False, name=None)
    ]
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header, separator, *body])


def _validate_tables(tables: Mapping[str, pd.DataFrame]) -> None:
    missing = REQUIRED_REPORT_TABLES - set(tables)
    if missing:
        raise ValueError(f"missing report tables: {sorted(missing)}")
    empty = [name for name in REQUIRED_REPORT_TABLES if tables[name].empty]
    if empty:
        raise ValueError(f"empty report tables: {sorted(empty)}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build the O1 final Markdown report.")
    parser.add_argument("--demo", action="store_true", help="Render a synthetic demo report.")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path for writing the rendered demo report.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    if args.output is None:
        print(build_demo_report().markdown)
        return

    write_demo_report(args.output)
    print(args.output)


if __name__ == "__main__":
    main()
