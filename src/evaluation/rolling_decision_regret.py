from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.data.hierarchy import DataSubsetConfig
from src.data.m5_loader import (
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
from src.inventory.cost_model import CostConfig


@dataclass(frozen=True)
class RollingDecisionRegretArtifact:
    """Markdown plus source tables for the Phase 10B rolling decision-regret report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


@dataclass(frozen=True)
class RollingDecisionRegretConfig:
    """Configuration for a two-window validation/test decision-regret run."""

    horizon_days: int = 28
    validation_cutoff: pd.Timestamp | None = None
    test_cutoff: pd.Timestamp | None = None
    lead_time_days: int = 1
    max_items: int = 20
    categories: tuple[str, ...] = ("FOODS",)
    departments: tuple[str, ...] = ("FOODS_1",)
    stores: tuple[str, ...] = ("CA_1", "CA_2", "CA_3")
    cost_scenarios: Mapping[str, CostConfig] | None = None
    scenario_names: tuple[str, ...] = ("balanced", "high_stockout_penalty")
    seasonal_period: int = 7
    moving_average_window: int = 28
    calibration_window_days: int = 28
    initial_inventory: float = 20.0
    data_config_path: Path = Path("configs/data_subset.yaml")


ROLLING_GROUP_COLUMNS = ("rolling_window_id", "max_items", "lead_time_days", "scenario")
ROLLING_CANDIDATE_COLUMNS = ("model", "forecast_uncertainty_source", "policy")
ROLLING_OUTPUT_COLUMNS = [
    "rolling_window_id",
    "max_items",
    "lead_time_days",
    "scenario",
    "validation_window",
    "test_window",
    "selection_strategy",
    "selected_forecast_model",
    "selected_uncertainty_source",
    "selected_policy",
    "validation_rmse",
    "validation_pinball_loss",
    "validation_calibration_error",
    "validation_inventory_cost",
    "test_total_inventory_cost",
    "test_holding_cost",
    "test_stockout_cost",
    "test_fill_rate",
    "oracle_best_test_cost",
    "regret_vs_oracle",
    "regret_reduction_vs_rmse_selection",
]


def build_rolling_decision_regret_table(
    validation_table: pd.DataFrame,
    test_table: pd.DataFrame,
    group_columns: Iterable[str] | None = None,
    candidate_columns: Iterable[str] | None = None,
    objective_column: str = "total_cost",
    rmse_column: str = "rmse",
    pinball_column: str = "pinball_loss_q_0.80",
    calibration_column: str = "calibration_error_q_0.80",
) -> pd.DataFrame:
    """Select candidates on validation rows and evaluate each selected candidate on test rows."""
    groups = list(group_columns or _default_group_columns(validation_table, test_table))
    candidates = list(candidate_columns or ROLLING_CANDIDATE_COLUMNS)
    required_validation = set(groups + candidates) | {
        objective_column,
        rmse_column,
        pinball_column,
        calibration_column,
    }
    required_test = set(groups + candidates) | {
        objective_column,
        "holding_cost",
        "stockout_cost",
        "fill_rate",
    }
    _validate_columns(validation_table, required_validation, "validation_table")
    _validate_columns(test_table, required_test, "test_table")

    records = []
    for group_values, validation_group in validation_table.groupby(groups, sort=True, dropna=False):
        group_values = _as_tuple(group_values)
        test_group = _matching_group(test_table, groups, group_values)
        if test_group.empty:
            raise ValueError(f"missing test group for {dict(zip(groups, group_values))}")

        oracle_test_row = _first_sorted(test_group, [objective_column] + candidates)
        rmse_validation_row = _first_sorted(
            validation_group,
            [rmse_column, objective_column] + candidates,
        )
        rmse_test_row = _test_row_for_candidate(test_group, rmse_validation_row, candidates)
        rmse_test_cost = float(rmse_test_row[objective_column])
        oracle_cost = float(oracle_test_row[objective_column])

        strategy_rows = [
            (
                "select_by_rmse",
                rmse_validation_row,
                rmse_test_row,
            ),
            (
                "select_by_pinball_loss",
                _first_sorted(validation_group, [pinball_column, objective_column] + candidates),
                None,
            ),
            (
                "select_by_quantile_calibration_error",
                _first_sorted(
                    validation_group,
                    [calibration_column, objective_column] + candidates,
                ),
                None,
            ),
            (
                "select_by_validation_inventory_cost",
                _first_sorted(validation_group, [objective_column] + candidates),
                None,
            ),
            (
                "oracle_best_test_cost",
                _validation_row_for_candidate(validation_group, oracle_test_row, candidates),
                oracle_test_row,
            ),
        ]
        for strategy, validation_row, maybe_test_row in strategy_rows:
            test_row = (
                maybe_test_row
                if maybe_test_row is not None
                else _test_row_for_candidate(test_group, validation_row, candidates)
            )
            record: dict[str, object] = dict(zip(groups, group_values))
            record.update(
                _rolling_selection_record(
                    strategy=strategy,
                    validation_row=validation_row,
                    test_row=test_row,
                    candidates=candidates,
                    objective_column=objective_column,
                    rmse_column=rmse_column,
                    pinball_column=pinball_column,
                    calibration_column=calibration_column,
                    oracle_cost=oracle_cost,
                    rmse_test_cost=rmse_test_cost,
                )
            )
            records.append(record)

    table = pd.DataFrame(records)
    for column in ROLLING_OUTPUT_COLUMNS:
        if column not in table.columns:
            table[column] = pd.NA
    return (
        table[ROLLING_OUTPUT_COLUMNS]
        .sort_values(
            [
                column
                for column in [
                    "rolling_window_id",
                    "max_items",
                    "lead_time_days",
                    "scenario",
                    "selection_strategy",
                ]
                if column in table.columns
            ]
        )
        .reset_index(drop=True)
    )


def build_rolling_decision_regret_artifact_from_demand(
    demand: pd.DataFrame,
    config: RollingDecisionRegretConfig | None = None,
    data_source_note: str = (
        "Synthetic demand fixture. This path exists so CI can validate the rolling "
        "validation/test method without raw M5 CSVs."
    ),
    reproducibility_command: str = (
        "python3 -m src.evaluation.rolling_decision_regret --demo "
        "--report-output reports/rolling_decision_regret_report.md "
        "--table-output reports/tables/rolling_decision_regret.csv"
    ),
) -> RollingDecisionRegretArtifact:
    """Run forecast -> policy simulation for validation and test windows, then compute regret."""
    config = config or RollingDecisionRegretConfig()
    demand = demand.copy()
    demand["date"] = pd.to_datetime(demand["date"])
    validation_cutoff, test_cutoff = _resolve_cutoffs(demand, config)
    validation_evidence = _window_evidence_table(
        demand=demand,
        cutoff=validation_cutoff,
        window_label="validation",
        config=config,
    )
    test_evidence = _window_evidence_table(
        demand=demand,
        cutoff=test_cutoff,
        window_label="test",
        config=config,
    )
    table = build_rolling_decision_regret_table(validation_evidence, test_evidence)
    tables = {
        "rolling_decision_regret": table,
        "rolling_validation_evidence": validation_evidence,
        "rolling_test_evidence": test_evidence,
    }
    markdown = render_rolling_decision_regret_report(
        tables,
        data_source_note=data_source_note,
        reproducibility_command=reproducibility_command,
    )
    return RollingDecisionRegretArtifact(markdown=markdown, tables=tables)


def build_demo_rolling_decision_regret_artifact() -> RollingDecisionRegretArtifact:
    """Build a no-data rolling validation/test report using synthetic demand."""
    config = RollingDecisionRegretConfig(
        horizon_days=7,
        validation_cutoff=pd.Timestamp("2026-03-25"),
        test_cutoff=pd.Timestamp("2026-04-01"),
        lead_time_days=1,
        max_items=3,
        scenario_names=("balanced", "high_stockout_penalty"),
        cost_scenarios={
            "balanced": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=3.0),
            "high_stockout_penalty": CostConfig(
                holding_cost_per_unit=1.0,
                stockout_cost_per_unit=10.0,
            ),
        },
        moving_average_window=14,
        calibration_window_days=14,
        initial_inventory=16.0,
    )
    return build_rolling_decision_regret_artifact_from_demand(_demo_demand(), config)


def build_real_m5_rolling_decision_regret_artifact(
    config: RollingDecisionRegretConfig | None = None,
) -> RollingDecisionRegretArtifact:
    """Build a rolling validation/test decision-regret artifact from local ignored M5 CSVs."""
    config = config or RollingDecisionRegretConfig()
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
    )
    return build_rolling_decision_regret_artifact_from_demand(
        demand,
        config,
        data_source_note=(
            f"Local ignored M5 CSVs with max_items={config.max_items}. Selection uses the "
            "validation window and evaluation uses the later test window; inventory costs "
            "remain simulated scenario outcomes."
        ),
        reproducibility_command=(
            "python3 -m src.evaluation.rolling_decision_regret --real-m5 "
            f"--max-items {config.max_items} --lead-time-days {config.lead_time_days} "
            "--report-output reports/rolling_decision_regret_report.md "
            "--table-output reports/tables/rolling_decision_regret.csv"
        ),
    )


def render_rolling_decision_regret_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: Rolling Validation/Test Decision Regret",
    data_source_note: str = (
        "Synthetic demand fixture. This path exists so CI can validate the rolling "
        "validation/test method without raw M5 CSVs."
    ),
    reproducibility_command: str = (
        "python3 -m src.evaluation.rolling_decision_regret --demo "
        "--report-output reports/rolling_decision_regret_report.md "
        "--table-output reports/tables/rolling_decision_regret.csv"
    ),
) -> str:
    """Render the Phase 10B rolling validation/test decision-regret report."""
    if "rolling_decision_regret" not in tables:
        raise ValueError("tables must include rolling_decision_regret")
    table = tables["rolling_decision_regret"]
    if table.empty:
        raise ValueError("rolling_decision_regret table must not be empty")

    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        "## Data Source\n\n" + data_source_note,
        (
            "## Methodology Boundary\n\n"
            "The existing same-surface decision regret report selects and evaluates candidates "
            "on one refreshed decision-evidence surface when an independent split is not "
            "available. This Phase 10B artifact is rolling validation/test decision regret: "
            "forecast-policy candidates are selected using validation-window rows and evaluated "
            "only on a later test window."
        ),
        "## Rolling Validation/Test Selection Regret\n\n" + _markdown_table(table),
        (
            "## Interpretation\n\n"
            "`select_by_rmse`, `select_by_pinball_loss`, "
            "`select_by_quantile_calibration_error`, and "
            "`select_by_validation_inventory_cost` are validation-only selectors. "
            "`oracle_best_test_cost` is a retrospective test-window benchmark used only to "
            "compute regret; it is not a deployable selection strategy."
        ),
        (
            "## Known Limitations\n\n"
            "- The synthetic `--demo` path exists so CI does not require raw M5 CSVs.\n"
            "- Local real-M5 execution still uses simulated lead time and cost assumptions, not "
            "true Walmart replenishment logs.\n"
            "- The oracle uses test outcomes only as a benchmark comparison, not for selection."
        ),
        f"## Reproducibility\n\n```bash\n{reproducibility_command}\n```",
    ]
    return "\n\n".join(sections).strip() + "\n"


def write_rolling_decision_regret_artifacts(
    artifact: RollingDecisionRegretArtifact,
    report_output: Path,
    table_output: Path,
) -> None:
    """Write rolling decision-regret report and primary source table."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    table_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["rolling_decision_regret"].to_csv(table_output, index=False)


def _window_evidence_table(
    demand: pd.DataFrame,
    cutoff: pd.Timestamp,
    window_label: str,
    config: RollingDecisionRegretConfig,
) -> pd.DataFrame:
    evaluation_end = cutoff + pd.Timedelta(days=config.horizon_days)
    evaluation_demand = demand[(demand["date"] > cutoff) & (demand["date"] <= evaluation_end)]
    forecasts = _build_all_uncertainty_baselines(demand, cutoff, config)
    result = run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        cost_scenarios=config.cost_scenarios,
        scenario_names=config.scenario_names,
        initial_inventory=config.initial_inventory,
        lead_time_days=config.lead_time_days,
        summary_only=True,
    )
    evidence = result.main_table.copy()
    evidence["rolling_window_id"] = "w0"
    evidence["window_role"] = window_label
    evidence["window_cutoff"] = str(cutoff.date())
    evidence["window_start"] = str((cutoff + pd.Timedelta(days=1)).date())
    evidence["window_end"] = str(evaluation_end.date())
    evidence["max_items"] = config.max_items
    evidence["lead_time_days"] = config.lead_time_days
    return evidence


def _build_all_uncertainty_baselines(
    demand: pd.DataFrame,
    cutoff: pd.Timestamp,
    config: RollingDecisionRegretConfig,
) -> pd.DataFrame:
    frames = [
        build_baseline_forecast_set(
            demand=demand,
            cutoff_date=cutoff,
            horizon=config.horizon_days,
            seasonal_period=config.seasonal_period,
            moving_average_window=config.moving_average_window,
        ),
        build_calibrated_baseline_forecast_set(
            demand=demand,
            cutoff_date=cutoff,
            horizon=config.horizon_days,
            calibration_window_days=config.calibration_window_days,
            seasonal_period=config.seasonal_period,
            moving_average_window=config.moving_average_window,
        ),
        build_conformal_baseline_forecast_set(
            demand=demand,
            cutoff_date=cutoff,
            horizon=config.horizon_days,
            calibration_window_days=config.calibration_window_days,
            seasonal_period=config.seasonal_period,
            moving_average_window=config.moving_average_window,
        ),
    ]
    return pd.concat(frames, ignore_index=True)


def _resolve_cutoffs(
    demand: pd.DataFrame,
    config: RollingDecisionRegretConfig,
) -> tuple[pd.Timestamp, pd.Timestamp]:
    if config.validation_cutoff is not None and config.test_cutoff is not None:
        validation_cutoff = pd.Timestamp(config.validation_cutoff)
        test_cutoff = pd.Timestamp(config.test_cutoff)
    else:
        last_date = pd.Timestamp(demand["date"].max())
        test_cutoff = last_date - pd.Timedelta(days=config.horizon_days)
        validation_cutoff = test_cutoff - pd.Timedelta(days=config.horizon_days)
    if validation_cutoff >= test_cutoff:
        raise ValueError("validation_cutoff must be before test_cutoff")
    return validation_cutoff, test_cutoff


def _rolling_selection_record(
    strategy: str,
    validation_row: pd.Series,
    test_row: pd.Series,
    candidates: list[str],
    objective_column: str,
    rmse_column: str,
    pinball_column: str,
    calibration_column: str,
    oracle_cost: float,
    rmse_test_cost: float,
) -> dict[str, object]:
    return {
        "validation_window": _window_label(validation_row),
        "test_window": _window_label(test_row),
        "selection_strategy": strategy,
        "selected_forecast_model": validation_row[candidates[0]],
        "selected_uncertainty_source": validation_row[candidates[1]],
        "selected_policy": validation_row[candidates[2]],
        "validation_rmse": float(validation_row[rmse_column]),
        "validation_pinball_loss": float(validation_row[pinball_column]),
        "validation_calibration_error": float(validation_row[calibration_column]),
        "validation_inventory_cost": float(validation_row[objective_column]),
        "test_total_inventory_cost": float(test_row[objective_column]),
        "test_holding_cost": float(test_row["holding_cost"]),
        "test_stockout_cost": float(test_row["stockout_cost"]),
        "test_fill_rate": float(test_row["fill_rate"]),
        "oracle_best_test_cost": oracle_cost,
        "regret_vs_oracle": float(test_row[objective_column]) - oracle_cost,
        "regret_reduction_vs_rmse_selection": rmse_test_cost - float(test_row[objective_column]),
    }


def _window_label(row: pd.Series) -> str:
    if "window_start" in row.index and "window_end" in row.index:
        return f"{row['window_start']} to {row['window_end']}"
    if "window_role" in row.index:
        return str(row["window_role"])
    return ""


def _default_group_columns(validation_table: pd.DataFrame, test_table: pd.DataFrame) -> list[str]:
    shared_columns = set(validation_table.columns) & set(test_table.columns)
    return [column for column in ROLLING_GROUP_COLUMNS if column in shared_columns] or ["scenario"]


def _matching_group(
    frame: pd.DataFrame,
    group_columns: list[str],
    values: tuple[object, ...],
) -> pd.DataFrame:
    mask = pd.Series(True, index=frame.index)
    for column, value in zip(group_columns, values):
        mask &= frame[column].eq(value)
    return frame[mask].copy()


def _test_row_for_candidate(
    test_group: pd.DataFrame,
    validation_row: pd.Series,
    candidate_columns: list[str],
) -> pd.Series:
    mask = pd.Series(True, index=test_group.index)
    for column in candidate_columns:
        mask &= test_group[column].eq(validation_row[column])
    matches = test_group[mask]
    if matches.empty:
        candidate = {column: validation_row[column] for column in candidate_columns}
        raise ValueError(f"missing test row for selected validation candidate: {candidate}")
    return _first_sorted(matches, candidate_columns)


def _validation_row_for_candidate(
    validation_group: pd.DataFrame,
    test_row: pd.Series,
    candidate_columns: list[str],
) -> pd.Series:
    mask = pd.Series(True, index=validation_group.index)
    for column in candidate_columns:
        mask &= validation_group[column].eq(test_row[column])
    matches = validation_group[mask]
    if matches.empty:
        empty = test_row.copy()
        for column in ["rmse", "pinball_loss_q_0.80", "calibration_error_q_0.80"]:
            empty[column] = float("nan")
        return empty
    return _first_sorted(matches, candidate_columns)


def _first_sorted(frame: pd.DataFrame, columns: list[str]) -> pd.Series:
    sortable = frame.copy()
    sort_columns = [column for column in columns if column in sortable.columns]
    for column in sort_columns:
        if pd.api.types.is_numeric_dtype(sortable[column]):
            sortable = sortable[sortable[column].notna()]
    if sortable.empty:
        raise ValueError(f"no rows with non-null values for sort columns: {sort_columns}")
    return sortable.sort_values(sort_columns).iloc[0]


def _validate_columns(frame: pd.DataFrame, required: set[str], frame_name: str) -> None:
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{frame_name} missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError(f"{frame_name} must not be empty")


def _as_tuple(value: object) -> tuple[object, ...]:
    if isinstance(value, tuple):
        return value
    return (value,)


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_demand() -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=105, freq="D")
    rows = []
    for item_index, item_id in enumerate(["sku_A", "sku_B", "sku_C"]):
        for day_index, date in enumerate(dates):
            weekly = 2 if date.dayofweek in {4, 5} else 0
            regime = 5 if day_index >= 88 and item_id != "sku_C" else 0
            demand = 8 + item_index * 2 + weekly + regime + (day_index % 5)
            rows.append({"id": item_id, "date": date, "demand": float(demand)})
    return pd.DataFrame(rows)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build Phase 10B rolling validation/test decision-regret artifacts."
    )
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument("--real-m5", action="store_true", help="Run on local ignored M5 CSVs.")
    parser.add_argument("--config", type=Path, default=Path("configs/data_subset.yaml"))
    parser.add_argument("--max-items", type=int, default=20)
    parser.add_argument("--horizon-days", type=int, default=28)
    parser.add_argument("--lead-time-days", type=int, default=1)
    parser.add_argument("--validation-cutoff", type=str, default=None)
    parser.add_argument("--test-cutoff", type=str, default=None)
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/rolling_decision_regret_report.md"),
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=Path("reports/tables/rolling_decision_regret.csv"),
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
    if args.demo:
        artifact = build_demo_rolling_decision_regret_artifact()
    else:
        artifact = build_real_m5_rolling_decision_regret_artifact(
            RollingDecisionRegretConfig(
                horizon_days=args.horizon_days,
                validation_cutoff=(
                    pd.Timestamp(args.validation_cutoff) if args.validation_cutoff else None
                ),
                test_cutoff=pd.Timestamp(args.test_cutoff) if args.test_cutoff else None,
                lead_time_days=args.lead_time_days,
                max_items=args.max_items,
                data_config_path=args.config,
            )
        )
    write_rolling_decision_regret_artifacts(
        artifact=artifact,
        report_output=args.report_output,
        table_output=args.table_output,
    )
    print(f"wrote {args.report_output}")
    print(f"wrote {args.table_output}")


if __name__ == "__main__":
    main()
