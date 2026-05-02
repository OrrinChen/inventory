from __future__ import annotations

import pandas as pd

from src.inventory.backorder_simulator import (
    BackorderCostConfig,
    BackorderSimulationConfig,
    build_demo_backorder_artifact,
    compare_fulfillment_modes,
    render_backorder_comparison_report,
    simulate_backorders,
)
from src.inventory.cost_model import CostConfig
from src.inventory.policies import ForecastOrderUpToPolicy


def _demand(values: list[float], item_id: str = "item_A") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": item_id,
            "date": pd.date_range("2020-01-01", periods=len(values), freq="D"),
            "demand": values,
        }
    )


def _forecast(values: list[float], item_id: str = "item_A") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": item_id,
            "date": pd.date_range("2020-01-01", periods=len(values), freq="D"),
            "horizon": list(range(1, len(values) + 1)),
            "forecast": values,
            "model": "zero_forecast",
        }
    )


def test_backorder_simulation_carries_unmet_demand_and_clears_with_delay() -> None:
    demand = _demand([5.0, 0.0, 0.0])
    forecast = _forecast([0.0, 0.0, 0.0])
    policy = ForecastOrderUpToPolicy(name="reactive", forecast_window_days=1)
    config = BackorderSimulationConfig(initial_inventory=0.0, lead_time_days=1)
    costs = BackorderCostConfig(
        holding_cost_per_unit=1.0,
        backorder_penalty_per_unit_day=2.0,
        delay_penalty_per_unit_day=3.0,
    )

    result = simulate_backorders(demand, forecast, policy=policy, config=config, costs=costs)
    daily = result.daily.sort_values("date").reset_index(drop=True)

    assert list(daily["new_backlog_units"]) == [5.0, 0.0, 0.0]
    assert list(daily["backlog_fulfilled_demand"]) == [0.0, 5.0, 0.0]
    assert list(daily["ending_backlog_units"]) == [5.0, 0.0, 0.0]
    assert list(daily["order_quantity"]) == [5.0, 0.0, 0.0]
    assert result.summary["on_time_fill_rate"] == 0.0
    assert result.summary["eventual_fill_rate"] == 1.0
    assert result.summary["backlog_units"] == 0.0
    assert result.summary["backlog_clearance_rate"] == 1.0
    assert result.summary["average_delay_days"] == 1.0
    assert result.summary["total_cost"] == 25.0


def test_same_policy_can_run_under_lost_sales_and_backorder_modes() -> None:
    demand = _demand([5.0, 0.0, 0.0])
    forecast = _forecast([0.0, 0.0, 0.0])
    policies = [ForecastOrderUpToPolicy(name="reactive", forecast_window_days=1)]

    comparison = compare_fulfillment_modes(
        demand=demand,
        forecast=forecast,
        policies=policies,
        backorder_config=BackorderSimulationConfig(initial_inventory=0.0, lead_time_days=1),
        lost_sales_costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        backorder_costs=BackorderCostConfig(
            holding_cost_per_unit=1.0,
            backorder_penalty_per_unit_day=2.0,
            delay_penalty_per_unit_day=3.0,
        ),
    )
    summary = comparison.summary.set_index("fulfillment_mode")

    assert set(summary.index) == {"lost_sales", "backorder"}
    assert summary.loc["lost_sales", "lost_sales"] == 5.0
    assert summary.loc["lost_sales", "eventual_fill_rate"] == 0.0
    assert summary.loc["backorder", "lost_sales"] == 0.0
    assert summary.loc["backorder", "eventual_fill_rate"] == 1.0
    assert "total_cost_rank" in comparison.summary.columns


def test_policy_rankings_can_change_between_fulfillment_modes() -> None:
    demand = _demand([0.0, 5.0, 0.0, 0.0])
    forecast = _forecast([0.0, 0.0, 0.0, 0.0])
    policies = [
        ForecastOrderUpToPolicy(name="reactive", forecast_window_days=1),
        ForecastOrderUpToPolicy(
            name="buffered",
            forecast_window_days=1,
            safety_stock_units=10.0,
        ),
    ]

    comparison = compare_fulfillment_modes(
        demand=demand,
        forecast=forecast,
        policies=policies,
        backorder_config=BackorderSimulationConfig(initial_inventory=0.0, lead_time_days=1),
        lost_sales_costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        backorder_costs=BackorderCostConfig(
            holding_cost_per_unit=1.0,
            backorder_penalty_per_unit_day=1.0,
            delay_penalty_per_unit_day=1.0,
        ),
    )
    best_by_mode = (
        comparison.summary.sort_values(["fulfillment_mode", "total_cost_rank"])
        .groupby("fulfillment_mode")["policy"]
        .first()
        .to_dict()
    )

    assert best_by_mode["lost_sales"] == "buffered"
    assert best_by_mode["backorder"] == "reactive"


def test_backorder_report_states_mode_comparison_and_limitations() -> None:
    artifact = build_demo_backorder_artifact()
    markdown = render_backorder_comparison_report(artifact.tables)

    assert "forecast accuracy != decision quality" in markdown
    assert "lost_sales" in markdown
    assert "backorder" in markdown
    assert "average_delay_days" in markdown
    assert "simulated scenario outcomes" in markdown


def test_demo_backorder_artifact_contains_summary_table() -> None:
    artifact = build_demo_backorder_artifact()

    assert set(artifact.tables) == {"fulfillment_mode_comparison"}
    assert not artifact.tables["fulfillment_mode_comparison"].empty
    assert "backlog_clearance_rate" in artifact.tables["fulfillment_mode_comparison"].columns
