from __future__ import annotations

import pandas as pd

from src.evaluation.decision_focused_learning import (
    build_quantile_selection_table,
    compare_model_selection_strategies,
    tune_policy_parameter_grid,
)
from src.inventory.cost_model import CostConfig


def _main_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 120.0,
                "inventory_cost_rank": 3.0,
                "fill_rate": 0.80,
                "stockout_cost": 100.0,
                "holding_cost": 20.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "buffered_forecast",
                "rmse": 4.0,
                "rmse_rank": 2.0,
                "total_cost": 70.0,
                "inventory_cost_rank": 1.0,
                "fill_rate": 1.00,
                "stockout_cost": 0.0,
                "holding_cost": 70.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "overstocked",
                "rmse": 6.0,
                "rmse_rank": 3.0,
                "total_cost": 90.0,
                "inventory_cost_rank": 2.0,
                "fill_rate": 1.00,
                "stockout_cost": 0.0,
                "holding_cost": 90.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 30.0,
                "inventory_cost_rank": 1.0,
                "fill_rate": 0.95,
                "stockout_cost": 10.0,
                "holding_cost": 20.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "buffered_forecast",
                "rmse": 4.0,
                "rmse_rank": 2.0,
                "total_cost": 60.0,
                "inventory_cost_rank": 2.0,
                "fill_rate": 1.00,
                "stockout_cost": 0.0,
                "holding_cost": 60.0,
            },
        ]
    )


def test_compare_model_selection_strategies_reports_decision_cost_savings() -> None:
    report = compare_model_selection_strategies(_main_table())
    indexed = report.set_index(["scenario", "policy"])

    high_stockout = indexed.loc[("high_stockout", "point_safety_stock")]
    assert high_stockout["rmse_selected_model"] == "lowest_rmse"
    assert high_stockout["decision_selected_model"] == "buffered_forecast"
    assert high_stockout["selection_changed"] is True
    assert high_stockout["rmse_selected_total_cost"] == 120.0
    assert high_stockout["decision_selected_total_cost"] == 70.0
    assert high_stockout["decision_cost_savings"] == 50.0
    assert high_stockout["decision_selected_rmse_rank"] == 2.0

    balanced = indexed.loc[("balanced", "point_safety_stock")]
    assert balanced["rmse_selected_model"] == "lowest_rmse"
    assert balanced["decision_selected_model"] == "lowest_rmse"
    assert balanced["selection_changed"] is False
    assert balanced["decision_cost_savings"] == 0.0


def test_quantile_selection_uses_cost_ratio_and_available_forecast_columns() -> None:
    table = build_quantile_selection_table(
        {
            "balanced": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=3.0),
            "high_stockout": CostConfig(
                holding_cost_per_unit=1.0,
                stockout_cost_per_unit=10.0,
            ),
            "high_holding": CostConfig(holding_cost_per_unit=3.0, stockout_cost_per_unit=2.0),
        },
        available_quantiles=[0.50, 0.80, 0.90, 0.95],
    ).set_index("scenario")

    assert table.loc["balanced", "critical_ratio"] == 0.75
    assert table.loc["balanced", "selected_quantile"] == 0.80
    assert round(table.loc["high_stockout", "critical_ratio"], 3) == 0.909
    assert table.loc["high_stockout", "selected_quantile"] == 0.95
    assert round(table.loc["high_holding", "critical_ratio"], 3) == 0.400
    assert table.loc["high_holding", "selected_quantile"] == 0.50


def test_tune_policy_parameter_grid_selects_lowest_validation_cost_per_group() -> None:
    candidates = pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "model": "seasonal_naive_7",
                "policy_family": "point_safety_stock",
                "safety_factor": 0.0,
                "total_cost": 100.0,
                "fill_rate": 0.80,
            },
            {
                "scenario": "high_stockout",
                "model": "seasonal_naive_7",
                "policy_family": "point_safety_stock",
                "safety_factor": 1.0,
                "total_cost": 40.0,
                "fill_rate": 0.98,
            },
            {
                "scenario": "high_stockout",
                "model": "seasonal_naive_7",
                "policy_family": "point_safety_stock",
                "safety_factor": 2.0,
                "total_cost": 55.0,
                "fill_rate": 1.00,
            },
            {
                "scenario": "high_holding",
                "model": "seasonal_naive_7",
                "policy_family": "point_safety_stock",
                "safety_factor": 0.0,
                "total_cost": 20.0,
                "fill_rate": 0.90,
            },
            {
                "scenario": "high_holding",
                "model": "seasonal_naive_7",
                "policy_family": "point_safety_stock",
                "safety_factor": 1.0,
                "total_cost": 35.0,
                "fill_rate": 0.99,
            },
        ]
    )

    tuned = tune_policy_parameter_grid(
        candidates,
        group_columns=["scenario", "model", "policy_family"],
        parameter_columns=["safety_factor"],
    ).set_index(["scenario", "model", "policy_family"])

    high_stockout = ("high_stockout", "seasonal_naive_7", "point_safety_stock")
    high_holding = ("high_holding", "seasonal_naive_7", "point_safety_stock")

    assert tuned.loc[high_stockout, "safety_factor"] == 1.0
    assert tuned.loc[high_stockout, "total_cost"] == 40.0
    assert tuned.loc[high_stockout, "objective_rank"] == 1.0
    assert tuned.loc[high_holding, "safety_factor"] == 0.0
