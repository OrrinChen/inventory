from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping, Sequence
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
from src.evaluation.main_experiment import (
    build_baseline_forecast_set,
    build_calibrated_baseline_forecast_set,
    build_conformal_baseline_forecast_set,
    run_main_experiment,
)


@dataclass(frozen=True)
class ScaleRunMetadata:
    """Metadata attached to one scale/lead-time main experiment table."""

    max_items: int
    item_count: int
    item_store_count: int
    store_count: int
    horizon_days: int
    lead_time_days: int
    date_min: str | None = None
    date_max: str | None = None
    forecast_cutoff: str | None = None


@dataclass(frozen=True)
class ScaleStabilityConfig:
    """Configuration for Phase 8 local M5 scale-stability report generation."""

    data_config_path: Path = Path("configs/data_subset.yaml")
    cost_scenario_path: Path = Path("configs/cost_scenarios.yaml")
    categories: tuple[str, ...] = ("FOODS",)
    departments: tuple[str, ...] = ("FOODS_1",)
    stores: tuple[str, ...] = ("CA_1", "CA_2", "CA_3")
    max_items_values: tuple[int, ...] = (100, 250, 500)
    lead_time_days_values: tuple[int, ...] = (1, 3, 7)
    scenario_names: tuple[str, ...] = (
        "balanced",
        "high_stockout_penalty",
        "high_overstock_penalty",
    )
    horizon_days: int = 28
    initial_inventory: float = 0.0
    moving_average_window: int = 28
    seasonal_period: int = 7
    calibration_window_days: int = 28
    conformal_confidence_levels: tuple[float, ...] = (0.50, 0.80, 0.90, 0.95)


@dataclass(frozen=True)
class ScaleStabilityArtifact:
    """Markdown plus source tables for the Phase 8 scale-stability report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def annotate_scale_run_table(
    main_table: pd.DataFrame,
    metadata: ScaleRunMetadata,
) -> pd.DataFrame:
    """Add Phase 8 scale-stability fields to one main experiment table."""
    _validate_main_table(main_table)
    frame = main_table.copy()
    frame["max_items"] = int(metadata.max_items)
    frame["item_count"] = int(metadata.item_count)
    frame["item_store_count"] = int(metadata.item_store_count)
    frame["store_count"] = int(metadata.store_count)
    frame["horizon_days"] = int(metadata.horizon_days)
    frame["lead_time_days"] = int(metadata.lead_time_days)
    frame["date_min"] = metadata.date_min or "unknown"
    frame["date_max"] = metadata.date_max or "unknown"
    frame["forecast_cutoff"] = metadata.forecast_cutoff or "unknown"
    frame["rank_disagreement_flag"] = frame["rank_gap"].astype(float).abs() > 0
    frame["calibration_error"] = _rowwise_min_metric(frame, "calibration_error_q_")
    frame["coverage_error"] = _coverage_error(frame).round(12)

    group_columns = ["scenario", "policy"]
    for _, index in frame.groupby(group_columns, sort=False).groups.items():
        group = frame.loc[index]
        best_cost_index = group["total_cost"].astype(float).idxmin()
        best_rmse_index = group["rmse"].astype(float).idxmin()
        best_cost = float(frame.loc[best_cost_index, "total_cost"])
        best_rmse_fill_rate = float(frame.loc[best_rmse_index, "fill_rate"])
        best_rmse_stockout_cost = float(frame.loc[best_rmse_index, "stockout_cost"])

        frame.loc[index, "cost_regret_vs_best"] = (
            frame.loc[index, "total_cost"].astype(float) - best_cost
        )
        frame.loc[index, "best_rmse_model"] = str(frame.loc[best_rmse_index, "model"])
        frame.loc[index, "best_inventory_cost_model"] = str(frame.loc[best_cost_index, "model"])
        frame.loc[index, "fill_rate_delta"] = (
            frame.loc[index, "fill_rate"].astype(float) - best_rmse_fill_rate
        ).round(12)
        frame.loc[index, "stockout_cost_reduction"] = (
            best_rmse_stockout_cost - frame.loc[index, "stockout_cost"].astype(float)
        ).round(12)

    return frame.sort_values(
        [
            "max_items",
            "lead_time_days",
            "scenario",
            "policy",
            "inventory_cost_rank",
            "rmse_rank",
            "model",
        ]
    ).reset_index(drop=True)


def build_scale_stability_tables(
    annotated_runs: Iterable[pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """Build the Phase 8 full table and rank-disagreement summary tables."""
    frames = [frame.copy() for frame in annotated_runs]
    if not frames:
        raise ValueError("annotated_runs must not be empty")
    full = pd.concat(frames, ignore_index=True)
    _validate_annotated_table(full)

    tables = {
        "m5_scale_stability": _scale_stability_table(full),
        "rank_disagreement_by_lead_time": _rank_disagreement_summary(
            full,
            group_columns=["lead_time_days"],
        ),
        "rank_disagreement_by_cost_scenario": _rank_disagreement_summary(
            full,
            group_columns=["scenario"],
        ),
    }
    return tables


def render_scale_stability_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: M5 Scale Stability Report",
    assumptions: Sequence[str] | None = None,
    limitations: Sequence[str] | None = None,
    reproducibility_commands: Sequence[str] | None = None,
) -> str:
    """Render a Markdown report for Phase 8 scale-stability evidence."""
    _validate_scale_tables(tables)
    assumptions = list(assumptions or _default_assumptions())
    limitations = list(limitations or _default_limitations())
    reproducibility_commands = list(reproducibility_commands or _default_repro_commands())

    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        _list_section("Dataset and Simulation Assumptions", assumptions),
        _table_section(
            "Rank Disagreement by Lead Time",
            tables["rank_disagreement_by_lead_time"],
        ),
        _table_section(
            "Rank Disagreement by Cost Scenario",
            tables["rank_disagreement_by_cost_scenario"],
        ),
        _table_section("Scale Stability Detail", tables["m5_scale_stability"].head(20)),
        _list_section("Known Limitations", limitations),
        _reproducibility_section(reproducibility_commands),
    ]
    return "\n\n".join(sections).strip() + "\n"


def write_scale_stability_artifacts(
    tables: Mapping[str, pd.DataFrame],
    markdown: str,
    report_path: Path,
    table_dir: Path,
) -> None:
    """Write the Phase 8 Markdown report and its source CSV tables."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    table_dir.mkdir(parents=True, exist_ok=True)
    report_path.write_text(markdown, encoding="utf-8")
    for name, table in tables.items():
        table.to_csv(table_dir / f"{name}.csv", index=False)


def build_demo_scale_stability_artifact() -> ScaleStabilityArtifact:
    """Build a synthetic no-data Phase 8 report artifact for CLI smoke checks."""
    annotated = annotate_scale_run_table(
        _demo_main_table(),
        ScaleRunMetadata(
            max_items=3,
            item_count=3,
            item_store_count=3,
            store_count=1,
            horizon_days=4,
            lead_time_days=1,
        ),
    )
    tables = build_scale_stability_tables([annotated])
    markdown = render_scale_stability_report(
        tables,
        title="Decision-Focused Inventory Optimization: Synthetic Scale Stability Demo",
        assumptions=[
            "This synthetic demo exercises the Phase 8 report path without local M5 files.",
            "Inventory costs are simulated scenario outcomes.",
        ],
        limitations=["This demo is not an empirical M5 scale run."],
        reproducibility_commands=["python3 -m src.evaluation.scale_stability --demo"],
    )
    return ScaleStabilityArtifact(markdown=markdown, tables=tables)


def build_real_m5_scale_stability_artifact(
    config: ScaleStabilityConfig | None = None,
) -> ScaleStabilityArtifact:
    """Build Phase 8 scale-stability tables from local ignored M5 CSV inputs."""
    config = config or ScaleStabilityConfig()
    _validate_scale_stability_config(config)
    subset_config = load_subset_config(config.data_config_path)
    paths = data_paths_from_config(subset_config)
    frames = load_m5_frames(paths)

    annotated_runs = []
    for max_items in config.max_items_values:
        demand = build_item_store_demand(
            sales=frames.sales,
            calendar=frames.calendar,
            prices=frames.prices,
            subset=DataSubsetConfig(
                categories=config.categories,
                departments=config.departments,
                stores=config.stores,
                max_items=max_items,
            ),
            intermittent_lookback_days=_intermittent_lookback_days(subset_config),
        )
        demand["date"] = pd.to_datetime(demand["date"])
        last_date = pd.Timestamp(demand["date"].max())
        cutoff = last_date - pd.Timedelta(days=config.horizon_days)
        evaluation_demand = demand[(demand["date"] > cutoff) & (demand["date"] <= last_date)].copy()
        forecasts = _build_all_uncertainty_baselines(demand, cutoff, config)
        metadata_base = {
            "max_items": max_items,
            "item_count": int(demand["item_id"].nunique()) if "item_id" in demand else max_items,
            "item_store_count": int(demand["id"].nunique()),
            "store_count": int(demand["store_id"].nunique()) if "store_id" in demand else 0,
            "horizon_days": config.horizon_days,
            "date_min": str(pd.Timestamp(demand["date"].min()).date()),
            "date_max": str(pd.Timestamp(last_date).date()),
            "forecast_cutoff": str(pd.Timestamp(cutoff).date()),
        }
        for lead_time_days in config.lead_time_days_values:
            result = run_main_experiment(
                demand=evaluation_demand,
                forecasts=forecasts,
                scenario_path=config.cost_scenario_path,
                scenario_names=config.scenario_names,
                initial_inventory=config.initial_inventory,
                lead_time_days=lead_time_days,
            )
            annotated_runs.append(
                annotate_scale_run_table(
                    result.main_table,
                    ScaleRunMetadata(
                        lead_time_days=lead_time_days,
                        **metadata_base,
                    ),
                )
            )

    tables = build_scale_stability_tables(annotated_runs)
    markdown = render_scale_stability_report(
        tables,
        assumptions=_real_m5_assumptions(config),
        limitations=_real_m5_limitations(config),
        reproducibility_commands=_real_m5_repro_commands(config),
    )
    return ScaleStabilityArtifact(markdown=markdown, tables=tables)


def _scale_stability_table(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "max_items",
        "item_count",
        "item_store_count",
        "store_count",
        "date_min",
        "date_max",
        "forecast_cutoff",
        "horizon_days",
        "lead_time_days",
        "scenario",
        "policy",
        "model",
        "forecast_uncertainty_source",
        "rmse",
        "rmse_rank",
        "inventory_cost_rank",
        "rank_disagreement_flag",
        "rank_disagreement_rate",
        "cost_regret_vs_best",
        "best_rmse_model",
        "best_inventory_cost_model",
        "total_cost",
        "fill_rate",
        "fill_rate_delta",
        "stockout_cost",
        "stockout_cost_reduction",
        "holding_cost",
        "coverage_error",
        "calibration_error",
    ]
    columns.extend(_metric_columns(frame, "pinball_loss_q_"))
    columns.extend(_metric_columns(frame, "coverage_q_"))
    columns.extend(_metric_columns(frame, "interval_coverage_"))
    columns.extend(_metric_columns(frame, "interval_width_"))
    output = frame.copy()
    output["rank_disagreement_rate"] = output["rank_disagreement_flag"].astype(float)
    existing = [column for column in columns if column in output.columns]
    return output[existing].sort_values(
        ["max_items", "lead_time_days", "scenario", "policy", "inventory_cost_rank", "model"]
    )


def _metric_columns(frame: pd.DataFrame, prefix: str) -> list[str]:
    return sorted(column for column in frame.columns if column.startswith(prefix))


def _rank_disagreement_summary(frame: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    grouped = frame.groupby(group_columns, dropna=False)
    summary = grouped.agg(
        rows=("model", "size"),
        rank_disagreement_rate=("rank_disagreement_flag", "mean"),
        mean_cost_regret_vs_best=("cost_regret_vs_best", "mean"),
        mean_fill_rate=("fill_rate", "mean"),
        mean_stockout_cost=("stockout_cost", "mean"),
        mean_holding_cost=("holding_cost", "mean"),
        mean_total_cost=("total_cost", "mean"),
        mean_coverage_error=("coverage_error", "mean"),
        mean_calibration_error=("calibration_error", "mean"),
    )
    return summary.reset_index().sort_values(group_columns).reset_index(drop=True)


def _rowwise_min_metric(frame: pd.DataFrame, prefix: str) -> pd.Series:
    columns = [column for column in frame.columns if column.startswith(prefix)]
    if not columns:
        return pd.Series([float("nan")] * len(frame), index=frame.index)
    return frame[columns].astype(float).min(axis=1, skipna=True)


def _coverage_error(frame: pd.DataFrame) -> pd.Series:
    candidates = []
    for column in frame.columns:
        if column.startswith("interval_coverage_"):
            target = _level_from_column(column, "interval_coverage_")
        elif column.startswith("coverage_q_"):
            target = _level_from_column(column, "coverage_q_")
        else:
            continue
        if target is None:
            continue
        candidates.append((frame[column].astype(float) - target).abs())
    if not candidates:
        return _rowwise_min_metric(frame, "calibration_error_q_")
    return pd.concat(candidates, axis=1).min(axis=1, skipna=True)


def _level_from_column(column: str, prefix: str) -> float | None:
    try:
        return float(column.removeprefix(prefix))
    except ValueError:
        return None


def _build_all_uncertainty_baselines(
    demand: pd.DataFrame,
    cutoff: pd.Timestamp,
    config: ScaleStabilityConfig,
) -> pd.DataFrame:
    heuristic = build_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        seasonal_period=config.seasonal_period,
        moving_average_window=config.moving_average_window,
    )
    calibrated = build_calibrated_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        calibration_window_days=config.calibration_window_days,
        seasonal_period=config.seasonal_period,
        moving_average_window=config.moving_average_window,
    )
    conformal = build_conformal_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        calibration_window_days=config.calibration_window_days,
        confidence_levels=config.conformal_confidence_levels,
        seasonal_period=config.seasonal_period,
        moving_average_window=config.moving_average_window,
    )
    return pd.concat([heuristic, calibrated, conformal], ignore_index=True)


def _demo_main_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "moving_average_demo",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 120.0,
                "inventory_cost_rank": 2.0,
                "rank_gap": 1.0,
                "fill_rate": 0.86,
                "stockout_cost": 35.0,
                "holding_cost": 85.0,
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "coverage_q_0.80": 0.72,
                "calibration_error_q_0.80": 0.08,
            },
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "moving_average_demo_split_conformal",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 100.0,
                "inventory_cost_rank": 1.0,
                "rank_gap": 0.0,
                "fill_rate": 0.91,
                "stockout_cost": 10.0,
                "holding_cost": 90.0,
                "forecast_uncertainty_source": "split_conformal_interval",
                "interval_coverage_0.80": 0.81,
                "interval_width_0.80": 3.5,
            },
        ]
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


def _table_section(title: str, frame: pd.DataFrame) -> str:
    return "\n\n".join([f"## {title}", _markdown_table(frame)])


def _list_section(title: str, values: Sequence[str]) -> str:
    return "\n".join([f"## {title}", "", *[f"- {value}" for value in values]])


def _reproducibility_section(commands: Sequence[str]) -> str:
    return "\n".join(
        [
            "## Reproducibility Guide",
            "",
            "```bash",
            *commands,
            "```",
        ]
    )


def _default_assumptions() -> list[str]:
    return [
        "M5 demand data is the intended demand source for real scale-stability runs.",
        "Inventory costs, lead times, and service levels are simulation assumptions.",
        "The report compares forecast-error ranks against downstream inventory-cost ranks.",
    ]


def _default_limitations() -> list[str]:
    return [
        "This report must not be described as real Walmart inventory-cost evidence.",
        "Raw M5 CSV files are local ignored inputs and are not committed.",
    ]


def _default_repro_commands() -> list[str]:
    return [
        "python3 -m pytest -q",
        "python3 -m ruff check .",
        "python3 -m ruff format --check .",
        "python3 -m src.evaluation.scale_stability --demo",
    ]


def _real_m5_assumptions(config: ScaleStabilityConfig) -> list[str]:
    return [
        "This report uses local ignored M5 CSVs as demand, calendar, and price inputs.",
        f"Configured max_items values: {list(config.max_items_values)}.",
        f"Configured lead_time_days values: {list(config.lead_time_days_values)}.",
        f"Configured cost scenarios: {list(config.scenario_names)}.",
        (
            f"Subset filters: categories={list(config.categories)}, "
            f"departments={list(config.departments)}, stores={list(config.stores)}."
        ),
        "Each detail row records date_min, date_max, forecast_cutoff, horizon_days, and "
        "lead_time_days for the exact run slice.",
        "Future demand is used only as held-out evaluation demand.",
        "Inventory costs are simulated outcomes based on explicit scenario assumptions.",
    ]


def _real_m5_limitations(config: ScaleStabilityConfig) -> list[str]:
    return [
        "This is bounded subset evidence, not a full M5 leaderboard or full-scale study.",
        "M5 does not provide true inventory states, replenishment logs, or stockout penalties.",
        "Large configurations such as 250 or 500 items can be slow because they run the full "
        "forecast-to-simulation loop for every lead-time and scenario slice.",
        f"This run records configured max_items values exactly: {list(config.max_items_values)}.",
    ]


def _real_m5_repro_commands(config: ScaleStabilityConfig) -> list[str]:
    return [
        "python3 -m pytest -q",
        "python3 -m ruff check .",
        "python3 -m ruff format --check .",
        _real_m5_cli_command(config),
    ]


def _real_m5_cli_command(config: ScaleStabilityConfig) -> str:
    return " ".join(
        [
            "python3 -m src.evaluation.scale_stability --real-m5",
            f"--config {config.data_config_path}",
            f"--cost-scenarios {config.cost_scenario_path}",
            *_repeat_args("--max-items", config.max_items_values),
            *_repeat_args("--lead-time-days", config.lead_time_days_values),
            *_repeat_args("--scenario", config.scenario_names),
            *_repeat_args("--category", config.categories),
            *_repeat_args("--department", config.departments),
            *_repeat_args("--store", config.stores),
            "--report-output reports/m5_scale_stability_report.md",
            "--table-dir reports/tables",
        ]
    )


def _repeat_args(flag: str, values: Sequence[object]) -> list[str]:
    rendered = []
    for value in values:
        rendered.extend([flag, str(value)])
    return rendered


def _intermittent_lookback_days(config: Mapping[str, object]) -> int:
    feature_policy = config.get("feature_policy", {})
    if not isinstance(feature_policy, Mapping):
        return 28
    return int(feature_policy.get("intermittent_lookback_days", 28))


def _validate_main_table(frame: pd.DataFrame) -> None:
    required = {
        "scenario",
        "policy",
        "model",
        "rmse",
        "rmse_rank",
        "total_cost",
        "inventory_cost_rank",
        "rank_gap",
        "fill_rate",
        "stockout_cost",
        "holding_cost",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"main_table missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("main_table must not be empty")


def _validate_annotated_table(frame: pd.DataFrame) -> None:
    required = {
        "max_items",
        "lead_time_days",
        "scenario",
        "policy",
        "model",
        "rank_disagreement_flag",
        "cost_regret_vs_best",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"annotated scale table missing required columns: {sorted(missing)}")


def _validate_scale_tables(tables: Mapping[str, pd.DataFrame]) -> None:
    required = {
        "m5_scale_stability",
        "rank_disagreement_by_lead_time",
        "rank_disagreement_by_cost_scenario",
    }
    missing = required - set(tables)
    if missing:
        raise ValueError(f"missing scale stability tables: {sorted(missing)}")
    empty = [name for name in required if tables[name].empty]
    if empty:
        raise ValueError(f"empty scale stability tables: {sorted(empty)}")


def _validate_scale_stability_config(config: ScaleStabilityConfig) -> None:
    if not config.max_items_values:
        raise ValueError("max_items_values must not be empty")
    if not config.lead_time_days_values:
        raise ValueError("lead_time_days_values must not be empty")
    if not config.scenario_names:
        raise ValueError("scenario_names must not be empty")
    for value in config.max_items_values:
        if value <= 0:
            raise ValueError("max_items values must be positive")
    for value in config.lead_time_days_values:
        if value <= 0:
            raise ValueError("lead_time_days values must be positive")
    if config.horizon_days <= 0:
        raise ValueError("horizon_days must be positive")
    if config.calibration_window_days <= 0:
        raise ValueError("calibration_window_days must be positive")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build O1 M5 scale-stability evidence.")
    parser.add_argument("--demo", action="store_true", help="Render a synthetic no-data demo.")
    parser.add_argument("--real-m5", action="store_true", help="Run local-M5 scale stability.")
    parser.add_argument("--config", type=Path, default=Path("configs/data_subset.yaml"))
    parser.add_argument("--cost-scenarios", type=Path, default=Path("configs/cost_scenarios.yaml"))
    parser.add_argument("--category", action="append", dest="categories", default=None)
    parser.add_argument("--department", action="append", dest="departments", default=None)
    parser.add_argument("--store", action="append", dest="stores", default=None)
    parser.add_argument("--scenario", action="append", dest="scenarios", default=None)
    parser.add_argument("--max-items", action="append", type=int, dest="max_items", default=None)
    parser.add_argument(
        "--lead-time-days",
        action="append",
        type=int,
        dest="lead_time_days",
        default=None,
    )
    parser.add_argument("--horizon-days", type=int, default=28)
    parser.add_argument("--calibration-window-days", type=int, default=28)
    parser.add_argument("--initial-inventory", type=float, default=0.0)
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/m5_scale_stability_report.md"),
    )
    parser.add_argument("--table-dir", type=Path, default=Path("reports/tables"))
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if args.demo and args.real_m5:
        parser.error("choose only one of --demo or --real-m5")
    if not args.demo and not args.real_m5:
        parser.print_help()
        return

    artifact = (
        build_demo_scale_stability_artifact()
        if args.demo
        else build_real_m5_scale_stability_artifact(
            ScaleStabilityConfig(
                data_config_path=args.config,
                cost_scenario_path=args.cost_scenarios,
                categories=tuple(args.categories or ("FOODS",)),
                departments=tuple(args.departments or ("FOODS_1",)),
                stores=tuple(args.stores or ("CA_1", "CA_2", "CA_3")),
                max_items_values=tuple(args.max_items or (100, 250, 500)),
                lead_time_days_values=tuple(args.lead_time_days or (1, 3, 7)),
                scenario_names=tuple(
                    args.scenarios
                    or ("balanced", "high_stockout_penalty", "high_overstock_penalty")
                ),
                horizon_days=args.horizon_days,
                calibration_window_days=args.calibration_window_days,
                initial_inventory=args.initial_inventory,
            )
        )
    )
    write_scale_stability_artifacts(
        artifact.tables,
        artifact.markdown,
        args.report_output,
        args.table_dir,
    )
    print(args.report_output)


if __name__ == "__main__":
    main()
