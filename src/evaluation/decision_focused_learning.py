from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping

import pandas as pd

from src.inventory.cost_model import CostConfig


def compare_model_selection_strategies(
    main_table: pd.DataFrame,
    group_columns: list[str] | None = None,
    objective_column: str = "total_cost",
) -> pd.DataFrame:
    """Compare forecast-error model selection against downstream decision-cost selection."""
    group_columns = group_columns or ["scenario", "policy"]
    required = set(group_columns) | {
        "model",
        "rmse",
        "rmse_rank",
        objective_column,
    }
    _validate_columns(main_table, required, "main_table")

    records = []
    for group_values, group in main_table.groupby(group_columns, dropna=False, sort=True):
        group_values = _as_tuple(group_values)
        rmse_row = _first_sorted(group, ["rmse_rank", objective_column, "model"])
        decision_row = _first_sorted(group, [objective_column, "rmse_rank", "model"])
        record = dict(zip(group_columns, group_values))
        record.update(
            {
                "rmse_selected_model": rmse_row["model"],
                "decision_selected_model": decision_row["model"],
                "selection_changed": bool(rmse_row["model"] != decision_row["model"]),
                "rmse_selected_rmse": float(rmse_row["rmse"]),
                "decision_selected_rmse": float(decision_row["rmse"]),
                "rmse_selected_rmse_rank": float(rmse_row["rmse_rank"]),
                "decision_selected_rmse_rank": float(decision_row["rmse_rank"]),
                f"rmse_selected_{objective_column}": float(rmse_row[objective_column]),
                f"decision_selected_{objective_column}": float(decision_row[objective_column]),
                "decision_cost_savings": float(
                    rmse_row[objective_column] - decision_row[objective_column]
                ),
            }
        )
        records.append(record)

    report = pd.DataFrame(records).sort_values(group_columns).reset_index(drop=True)
    if "selection_changed" in report.columns:
        report["selection_changed"] = report["selection_changed"].astype(object)
    return report


def build_quantile_selection_table(
    cost_scenarios: Mapping[str, CostConfig],
    available_quantiles: Iterable[float],
) -> pd.DataFrame:
    """Select the lowest available quantile that satisfies each scenario's critical ratio."""
    quantiles = _validate_quantiles(available_quantiles)
    records = []
    for scenario_name, costs in sorted(cost_scenarios.items()):
        critical_ratio = _critical_ratio(costs)
        selected_quantile = _select_quantile(critical_ratio, quantiles)
        records.append(
            {
                "scenario": str(scenario_name),
                "holding_cost_per_unit": costs.holding_cost_per_unit,
                "stockout_cost_per_unit": costs.stockout_cost_per_unit,
                "cost_ratio": _cost_ratio(costs),
                "critical_ratio": critical_ratio,
                "selected_quantile": selected_quantile,
                "selection_rule": "smallest_available_quantile_at_or_above_critical_ratio",
            }
        )
    return pd.DataFrame(records)


def tune_policy_parameter_grid(
    candidates: pd.DataFrame,
    group_columns: list[str],
    parameter_columns: list[str],
    objective_column: str = "total_cost",
) -> pd.DataFrame:
    """Pick policy parameters with the lowest validation decision cost per group."""
    if not group_columns:
        raise ValueError("group_columns must not be empty")
    if not parameter_columns:
        raise ValueError("parameter_columns must not be empty")
    required = set(group_columns) | set(parameter_columns) | {objective_column}
    _validate_columns(candidates, required, "candidates")

    ranked = candidates.copy()
    ranked["objective_rank"] = ranked.groupby(group_columns)[objective_column].rank(
        method="dense",
        ascending=True,
    )
    sort_columns = group_columns + [objective_column] + parameter_columns
    tuned = (
        ranked.sort_values(sort_columns)
        .groupby(group_columns, as_index=False, sort=False)
        .head(1)
        .copy()
    )
    tuned["selection_metric"] = objective_column
    return tuned.sort_values(group_columns).reset_index(drop=True)


def _critical_ratio(costs: CostConfig) -> float:
    denominator = costs.stockout_cost_per_unit + costs.holding_cost_per_unit
    if denominator <= 0:
        raise ValueError("holding and stockout costs cannot both be zero")
    return float(costs.stockout_cost_per_unit / denominator)


def _cost_ratio(costs: CostConfig) -> float:
    if costs.holding_cost_per_unit == 0:
        return float("inf")
    return float(costs.stockout_cost_per_unit / costs.holding_cost_per_unit)


def _select_quantile(critical_ratio: float, available_quantiles: list[float]) -> float:
    return next(
        (quantile for quantile in available_quantiles if quantile >= critical_ratio),
        available_quantiles[-1],
    )


def _validate_quantiles(available_quantiles: Iterable[float]) -> list[float]:
    quantiles = sorted(float(quantile) for quantile in available_quantiles)
    if not quantiles:
        raise ValueError("available_quantiles must not be empty")
    for quantile in quantiles:
        if quantile <= 0 or quantile >= 1:
            raise ValueError("available quantiles must be between 0 and 1")
    return quantiles


def _validate_columns(frame: pd.DataFrame, required: set[str], frame_name: str) -> None:
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{frame_name} missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError(f"{frame_name} must not be empty")


def _first_sorted(frame: pd.DataFrame, columns: list[str]) -> pd.Series:
    return frame.sort_values(columns).iloc[0]


def _as_tuple(value: object) -> tuple[object, ...]:
    if isinstance(value, tuple):
        return value
    return (value,)


def _demo_main_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 120.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "buffered_forecast",
                "rmse": 4.0,
                "rmse_rank": 2.0,
                "total_cost": 70.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 30.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "buffered_forecast",
                "rmse": 4.0,
                "rmse_rank": 2.0,
                "total_cost": 60.0,
            },
        ]
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Decision-focused selection utilities for O1.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic selection demo.")
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    selection = compare_model_selection_strategies(_demo_main_table())
    quantiles = build_quantile_selection_table(
        {
            "balanced": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=3.0),
            "high_stockout": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        },
        available_quantiles=[0.50, 0.80, 0.90, 0.95],
    )
    print("Model selection:")
    print(selection.to_string(index=False))
    print("\nQuantile selection:")
    print(quantiles.to_string(index=False))


if __name__ == "__main__":
    main()
