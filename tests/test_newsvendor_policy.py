from __future__ import annotations

import pandas as pd

from src.inventory.cost_model import CostConfig
from src.inventory.policies import (
    CvarRobustPolicy,
    NewsvendorQuantilePolicy,
    PointForecastSafetyStockPolicy,
    ServiceLevelPolicy,
)
from src.inventory.simulator import InventorySimulationConfig, simulate_policy_set


def _forecast() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["item_A", "item_A", "item_A"],
            "date": pd.date_range("2020-01-02", periods=3, freq="D"),
            "forecast": [10.0, 20.0, 30.0],
            "forecast_std": [3.0, 4.0, 12.0],
            "q_0.50": [9.0, 18.0, 27.0],
            "q_0.80": [12.0, 24.0, 36.0],
            "q_0.90": [15.0, 30.0, 45.0],
            "q_0.95": [20.0, 40.0, 60.0],
        }
    )


def _demand() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["item_A", "item_A", "item_A"],
            "date": pd.date_range("2020-01-01", periods=3, freq="D"),
            "demand": [8.0, 12.0, 16.0],
        }
    )


def test_point_forecast_safety_stock_uses_forecast_std_over_window() -> None:
    policy = PointForecastSafetyStockPolicy(
        name="point_safety",
        forecast_window_days=2,
        safety_factor=1.0,
    )

    decision = policy.order_decision(
        current_date=pd.Timestamp("2020-01-01"),
        group_forecast=_forecast(),
        inventory_position=10.0,
    )

    assert decision.target_inventory_position == 35.0
    assert decision.safety_stock_units == 5.0
    assert decision.order_quantity == 25.0


def test_newsvendor_policy_uses_critical_ratio_quantile_from_costs() -> None:
    costs = CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=4.0)
    policy = NewsvendorQuantilePolicy(
        name="newsvendor",
        forecast_window_days=2,
        costs=costs,
    )

    decision = policy.order_decision(
        current_date=pd.Timestamp("2020-01-01"),
        group_forecast=_forecast(),
        inventory_position=5.0,
    )

    assert policy.critical_ratio == 0.8
    assert decision.selected_quantile == 0.8
    assert decision.target_inventory_position == 36.0
    assert decision.order_quantity == 31.0


def test_service_level_policy_uses_target_service_quantile() -> None:
    policy = ServiceLevelPolicy(
        name="service_90",
        forecast_window_days=2,
        target_service_level=0.9,
    )

    decision = policy.order_decision(
        current_date=pd.Timestamp("2020-01-01"),
        group_forecast=_forecast(),
        inventory_position=10.0,
    )

    assert decision.selected_quantile == 0.9
    assert decision.target_inventory_position == 45.0
    assert decision.order_quantity == 35.0


def test_cvar_policy_adds_tail_risk_buffer_from_upper_quantiles() -> None:
    policy = CvarRobustPolicy(
        name="cvar",
        forecast_window_days=1,
        base_quantile=0.8,
        tail_quantiles=[0.9, 0.95],
        tail_risk_weight=0.5,
    )

    decision = policy.order_decision(
        current_date=pd.Timestamp("2020-01-01"),
        group_forecast=_forecast(),
        inventory_position=0.0,
    )

    assert decision.selected_quantile == 0.8
    assert decision.target_inventory_position == 14.75
    assert decision.tail_shortage_risk == 5.5
    assert decision.order_quantity == 14.75


def test_policy_comparison_reports_tail_risk_and_cost_components() -> None:
    forecast = _forecast()
    demand = _demand()
    costs = CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=4.0)
    config = InventorySimulationConfig(initial_inventory=10.0, lead_time_days=1)
    policies = [
        PointForecastSafetyStockPolicy(
            name="point_safety",
            forecast_window_days=1,
            safety_factor=0.0,
        ),
        NewsvendorQuantilePolicy(
            name="newsvendor",
            forecast_window_days=1,
            costs=costs,
        ),
        ServiceLevelPolicy(
            name="service_90",
            forecast_window_days=1,
            target_service_level=0.9,
        ),
        CvarRobustPolicy(
            name="cvar",
            forecast_window_days=1,
            base_quantile=0.8,
            tail_quantiles=[0.9, 0.95],
            tail_risk_weight=0.5,
        ),
    ]

    comparison = simulate_policy_set(
        demand,
        forecast,
        policies=policies,
        config=config,
        costs=costs,
    )
    summary = comparison.summary.set_index("policy")

    assert set(summary.index) == {"point_safety", "newsvendor", "service_90", "cvar"}
    assert set(summary.columns) >= {
        "total_cost",
        "holding_cost",
        "stockout_cost",
        "fill_rate",
        "service_level",
        "tail_shortage_risk",
    }
    assert summary.loc["cvar", "tail_shortage_risk"] > 0
    assert summary.loc["point_safety", "tail_shortage_risk"] == 0
