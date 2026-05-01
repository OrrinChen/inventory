from __future__ import annotations

import pandas as pd

from src.evaluation.main_experiment import MainExperimentResult


def build_report_tables(
    result: MainExperimentResult,
    selection_report: pd.DataFrame,
    quantile_selection: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Build the canonical table bundle used by the final report."""
    tables = {
        "forecast_metrics": _forecast_metrics_table(result.forecast_metrics),
        "rmse_vs_inventory_cost": _rmse_vs_cost_table(result.main_table),
        "model_policy_cost": _model_policy_cost_table(result.main_table),
        "cost_frontier": _cost_frontier_table(result.main_table),
        "decision_selection": selection_report.copy(),
        "quantile_selection": quantile_selection.copy(),
    }
    _validate_report_tables(tables)
    return tables


def _forecast_metrics_table(metrics: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "model",
        "rmse",
        "rmse_rank",
        "wape",
        "mae",
        "smape",
        "pinball_loss_q_0.50",
        "pinball_loss_q_0.80",
        "pinball_loss_q_0.90",
        "pinball_loss_q_0.95",
        "coverage_q_0.50",
        "coverage_q_0.80",
        "coverage_q_0.90",
        "coverage_q_0.95",
        "calibration_error_q_0.50",
        "calibration_error_q_0.80",
        "calibration_error_q_0.90",
        "calibration_error_q_0.95",
        "interval_coverage_0.50",
        "interval_coverage_0.80",
        "interval_coverage_0.90",
        "interval_coverage_0.95",
        "interval_width_0.50",
        "interval_width_0.80",
        "interval_width_0.90",
        "interval_width_0.95",
        "forecast_uncertainty_source",
    ]
    return (
        _select_existing(metrics, columns)
        .sort_values(["rmse_rank", "model"])
        .reset_index(drop=True)
    )


def _rmse_vs_cost_table(main_table: pd.DataFrame) -> pd.DataFrame:
    columns = [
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
    ]
    return _select_existing(main_table, columns).sort_values(
        ["scenario", "policy", "inventory_cost_rank", "rmse_rank", "model"]
    )


def _model_policy_cost_table(main_table: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "scenario",
        "policy",
        "model",
        "total_cost",
        "holding_cost",
        "stockout_cost",
        "ordering_cost",
        "fill_rate",
        "service_level",
        "tail_shortage_risk",
        "cvar_shortage_cost",
    ]
    return _select_existing(main_table, columns).sort_values(
        ["scenario", "policy", "total_cost", "model"]
    )


def _cost_frontier_table(main_table: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "scenario",
        "policy",
        "model",
        "holding_cost",
        "stockout_cost",
        "total_cost",
        "fill_rate",
        "service_level",
        "policy_stability",
    ]
    return _select_existing(main_table, columns).sort_values(
        ["scenario", "policy", "total_cost", "model"]
    )


def _select_existing(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    existing = [column for column in columns if column in frame.columns]
    if not existing:
        raise ValueError("none of the requested report columns exist")
    return frame[existing].copy()


def _validate_report_tables(tables: dict[str, pd.DataFrame]) -> None:
    required_tables = {
        "forecast_metrics",
        "rmse_vs_inventory_cost",
        "model_policy_cost",
        "cost_frontier",
        "decision_selection",
        "quantile_selection",
    }
    missing = required_tables - set(tables)
    if missing:
        raise ValueError(f"missing report tables: {sorted(missing)}")
    for name, table in tables.items():
        if table.empty:
            raise ValueError(f"report table is empty: {name}")
