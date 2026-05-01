from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.data.m5_loader import (
    DataSubsetConfig,
    build_item_store_demand,
    data_paths_from_config,
    load_m5_frames,
    load_subset_config,
)
from src.evaluation.decision_focused_learning import (
    build_quantile_selection_table,
    compare_model_selection_strategies,
)
from src.evaluation.main_experiment import (
    build_baseline_forecast_set,
    build_calibrated_baseline_forecast_set,
    build_conformal_baseline_forecast_set,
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


@dataclass(frozen=True)
class RealM5ReportConfig:
    """Configuration for a small empirical M5 subset report."""

    data_config_path: Path = Path("configs/data_subset.yaml")
    cost_scenario_path: Path = Path("configs/cost_scenarios.yaml")
    categories: tuple[str, ...] = ("FOODS",)
    departments: tuple[str, ...] = ("FOODS_1",)
    stores: tuple[str, ...] = ("CA_1", "CA_2", "CA_3")
    max_items: int = 20
    horizon_days: int = 28
    scenario_names: tuple[str, ...] = ("balanced", "high_stockout_penalty")
    lead_time_days: int = 1
    initial_inventory: float = 0.0
    moving_average_window: int = 28
    seasonal_period: int = 7
    calibration_window_days: int = 28
    conformal_confidence_levels: tuple[float, ...] = (0.50, 0.80, 0.90, 0.95)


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


def build_real_m5_report(config: RealM5ReportConfig | None = None) -> ReportArtifact:
    """Build an empirical report from a small local M5 item-store subset."""
    config = config or RealM5ReportConfig()
    _validate_real_m5_report_config(config)

    subset_config = load_subset_config(config.data_config_path)
    paths = data_paths_from_config(subset_config)
    frames = load_m5_frames(paths)
    demand = build_item_store_demand(
        sales=frames.sales,
        calendar=frames.calendar,
        prices=frames.prices,
        subset=DataSubsetConfig(
            categories=config.categories,
            departments=config.departments,
            stores=config.stores,
            max_items=config.max_items,
        ),
        intermittent_lookback_days=_intermittent_lookback_days(subset_config),
    )
    demand["date"] = pd.to_datetime(demand["date"])
    last_date = pd.Timestamp(demand["date"].max())
    cutoff = last_date - pd.Timedelta(days=config.horizon_days)
    evaluation_demand = demand[(demand["date"] > cutoff) & (demand["date"] <= last_date)].copy()

    heuristic_forecasts = build_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        seasonal_period=config.seasonal_period,
        moving_average_window=config.moving_average_window,
    )
    calibrated_forecasts = build_calibrated_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        calibration_window_days=config.calibration_window_days,
        seasonal_period=config.seasonal_period,
        moving_average_window=config.moving_average_window,
    )
    conformal_forecasts = build_conformal_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        calibration_window_days=config.calibration_window_days,
        confidence_levels=config.conformal_confidence_levels,
        seasonal_period=config.seasonal_period,
        moving_average_window=config.moving_average_window,
    )
    forecasts = pd.concat(
        [heuristic_forecasts, calibrated_forecasts, conformal_forecasts],
        ignore_index=True,
    )
    result = run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        scenario_path=config.cost_scenario_path,
        scenario_names=config.scenario_names,
        initial_inventory=config.initial_inventory,
        lead_time_days=config.lead_time_days,
    )
    scenarios = load_cost_scenarios(config.cost_scenario_path)
    selected_scenarios = {name: scenarios[name] for name in config.scenario_names}
    selection = compare_model_selection_strategies(result.main_table)
    quantiles = build_quantile_selection_table(
        selected_scenarios,
        available_quantiles=[0.50, 0.80, 0.90, 0.95],
    )
    tables = build_report_tables(result, selection, quantiles)
    markdown = build_markdown_report(
        tables=tables,
        title=("Decision-Focused Inventory Optimization under Uncertainty: Real M5 Subset Report"),
        assumptions=_real_m5_assumptions(demand, cutoff, last_date, config),
        limitations=_real_m5_limitations(),
        reproducibility_commands=_real_m5_repro_commands(config),
    )
    return ReportArtifact(markdown=markdown, tables=tables)


def write_real_m5_report(
    config: RealM5ReportConfig | None,
    output_path: Path,
) -> ReportArtifact:
    """Write an empirical local-M5 subset report to disk."""
    artifact = build_real_m5_report(config)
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
            "The report path supports deterministic point baselines, heuristic point-forecast "
            "envelopes, residual-calibrated quantile forecasts, and split conformal prediction "
            "intervals. Rows shown reflect the forecast set supplied to this report.",
            "",
            _markdown_table(forecast_metrics.head(12)),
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
    rank_disagreement = _rank_disagreement_rows(rmse_vs_cost)
    return "\n".join(
        [
            "## Main Experiment",
            "",
            "The main experiment joins forecast metrics to downstream decision metrics so "
            "forecast-error rankings can be compared with inventory-cost rankings.",
            "",
            _markdown_table(rmse_vs_cost.head(12)),
            "",
            "### Rank Disagreement Examples",
            "",
            "Rows below show cases where the inventory-cost rank differs from the RMSE rank.",
            "",
            _markdown_table(rank_disagreement.head(12)),
        ]
    )


def _stress_tests_section(cost_frontier: pd.DataFrame) -> str:
    return "\n".join(
        [
            "## Stress Tests",
            "",
            "Stress-test tables support lead-time, cost-ratio, and demand-shock analysis. "
            "The table below shows the cost frontier fields used for these plots.",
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
            "- Full-data conclusions remain blocked until the subset is scaled and validated.",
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


def _real_m5_assumptions(
    demand: pd.DataFrame,
    cutoff: pd.Timestamp,
    last_date: pd.Timestamp,
    config: RealM5ReportConfig,
) -> list[str]:
    item_store_count = demand["id"].nunique()
    item_count = demand["item_id"].nunique() if "item_id" in demand.columns else "unknown"
    store_count = demand["store_id"].nunique() if "store_id" in demand.columns else "unknown"
    date_min = pd.Timestamp(demand["date"].min()).date()
    date_max = pd.Timestamp(last_date).date()
    return [
        "This report uses local M5 CSVs as the demand, calendar, and price source.",
        (
            f"Real M5 subset: {item_store_count} item-store series, {item_count} items, "
            f"{store_count} stores, {len(demand)} daily rows, {date_min} to {date_max}."
        ),
        (
            f"Forecast cutoff is {cutoff.date()} with a {config.horizon_days}-day horizon; "
            "future demand is used only as held-out evaluation demand."
        ),
        (
            f"Subset filters: categories={list(config.categories)}, "
            f"departments={list(config.departments)}, stores={list(config.stores)}, "
            f"max_items={config.max_items}."
        ),
        "M5 does not provide real inventory logs, true replenishment lead times, or "
        "stockout penalties.",
        (
            "Inventory costs, lead time, initial inventory, and service-level targets are "
            "simulation assumptions, not Walmart operational records."
        ),
        (
            "Quantile columns include heuristic_point_envelope policy-support features and "
            "residual_calibrated_quantile forecasts calibrated on pre-cutoff residuals."
        ),
        (
            "Split conformal interval forecasts use pre-cutoff absolute residuals and expose "
            "their upper interval bounds as decision-compatible quantile columns."
        ),
    ]


def _real_m5_limitations() -> list[str]:
    return [
        "This is a small local M5 subset report, not a full-scale M5 empirical study.",
        "Raw M5 CSV files are local ignored inputs and are not committed to the repository.",
        "Residual calibration is nonparametric and depends on a short pre-cutoff window.",
        "Split conformal intervals are pooled by baseline model over the calibration window; "
        "they are interval forecasts, not trained distributional demand models.",
        "The current point forecast set is deterministic: naive, seasonal naive, and "
        "moving average.",
        "Backorder simulation and LightGBM remain deferred.",
    ]


def _real_m5_repro_commands(config: RealM5ReportConfig) -> list[str]:
    stores = _repeat_cli_arg("--store", config.stores)
    categories = _repeat_cli_arg("--category", config.categories)
    departments = _repeat_cli_arg("--department", config.departments)
    scenarios = _repeat_cli_arg("--scenario", config.scenario_names)
    conformal_levels = _repeat_cli_arg("--conformal-level", config.conformal_confidence_levels)
    return [
        "python3 -m pytest",
        "python3 -m ruff check .",
        "python3 -m ruff format --check .",
        (
            "python3 -m src.reports.report_builder --real-m5 "
            f"--config {config.data_config_path} "
            f"--cost-scenarios {config.cost_scenario_path} "
            f"--max-items {config.max_items} --horizon-days {config.horizon_days} "
            f"--calibration-window-days {config.calibration_window_days} "
            f"--lead-time-days {config.lead_time_days} "
            f"{categories} {departments} {stores} {scenarios} {conformal_levels} "
            "--output reports/m5_subset_report.md"
        ),
    ]


def _repeat_cli_arg(flag: str, values: Sequence[object]) -> str:
    return " ".join(f"{flag} {value}" for value in values)


def _intermittent_lookback_days(config: Mapping[str, object]) -> int:
    feature_policy = config.get("feature_policy", {})
    if not isinstance(feature_policy, Mapping):
        return 28
    return int(feature_policy.get("intermittent_lookback_days", 28))


def _validate_real_m5_report_config(config: RealM5ReportConfig) -> None:
    if config.max_items <= 0:
        raise ValueError("max_items must be positive")
    if config.horizon_days <= 0:
        raise ValueError("horizon_days must be positive")
    if config.lead_time_days <= 0:
        raise ValueError("lead_time_days must be positive")
    if config.moving_average_window <= 0:
        raise ValueError("moving_average_window must be positive")
    if config.seasonal_period <= 0:
        raise ValueError("seasonal_period must be positive")
    if config.calibration_window_days <= 0:
        raise ValueError("calibration_window_days must be positive")
    if not config.scenario_names:
        raise ValueError("scenario_names must not be empty")
    if not config.conformal_confidence_levels:
        raise ValueError("conformal_confidence_levels must not be empty")
    for level in config.conformal_confidence_levels:
        if level <= 0 or level >= 1:
            raise ValueError("conformal confidence levels must be between 0 and 1")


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
        formatted[column] = formatted[column].map(
            lambda value: "NA" if pd.isna(value) else f"{value:.3f}"
        )
    columns = [str(column) for column in formatted.columns]
    rows = [
        ["NA" if pd.isna(value) else str(value) for value in row]
        for row in formatted.astype(object).itertuples(index=False, name=None)
    ]
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header, separator, *body])


def _rank_disagreement_rows(frame: pd.DataFrame) -> pd.DataFrame:
    if "rank_gap" not in frame.columns:
        return frame.head(0).copy()
    disagreement = frame[frame["rank_gap"].astype(float).abs() > 0].copy()
    if disagreement.empty:
        return disagreement
    sort_columns = [
        column
        for column in ["scenario", "policy", "inventory_cost_rank", "rmse_rank", "model"]
        if column in disagreement.columns
    ]
    return disagreement.sort_values(sort_columns).reset_index(drop=True)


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
    parser.add_argument("--real-m5", action="store_true", help="Render a local M5 subset report.")
    parser.add_argument("--config", type=Path, default=Path("configs/data_subset.yaml"))
    parser.add_argument("--cost-scenarios", type=Path, default=Path("configs/cost_scenarios.yaml"))
    parser.add_argument("--category", action="append", dest="categories", default=None)
    parser.add_argument("--department", action="append", dest="departments", default=None)
    parser.add_argument("--store", action="append", dest="stores", default=None)
    parser.add_argument("--scenario", action="append", dest="scenarios", default=None)
    parser.add_argument("--max-items", type=int, default=20)
    parser.add_argument("--horizon-days", type=int, default=28)
    parser.add_argument("--calibration-window-days", type=int, default=28)
    parser.add_argument("--conformal-level", action="append", type=float, dest="conformal_levels")
    parser.add_argument("--lead-time-days", type=int, default=1)
    parser.add_argument("--initial-inventory", type=float, default=0.0)
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path for writing the rendered report.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if args.demo and args.real_m5:
        parser.error("choose only one of --demo or --real-m5")
    if not args.demo and not args.real_m5:
        parser.print_help()
        return

    if args.real_m5:
        config = RealM5ReportConfig(
            data_config_path=args.config,
            cost_scenario_path=args.cost_scenarios,
            categories=tuple(args.categories or ("FOODS",)),
            departments=tuple(args.departments or ("FOODS_1",)),
            stores=tuple(args.stores or ("CA_1", "CA_2", "CA_3")),
            max_items=args.max_items,
            horizon_days=args.horizon_days,
            calibration_window_days=args.calibration_window_days,
            conformal_confidence_levels=tuple(args.conformal_levels or (0.50, 0.80, 0.90, 0.95)),
            scenario_names=tuple(args.scenarios or ("balanced", "high_stockout_penalty")),
            lead_time_days=args.lead_time_days,
            initial_inventory=args.initial_inventory,
        )
        artifact = (
            build_real_m5_report(config)
            if args.output is None
            else write_real_m5_report(config, args.output)
        )
        if args.output is None:
            print(artifact.markdown)
        else:
            print(args.output)
        return

    artifact = build_demo_report() if args.output is None else write_demo_report(args.output)
    if args.output is None:
        print(artifact.markdown)
    else:
        print(args.output)


if __name__ == "__main__":
    main()
