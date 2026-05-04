from __future__ import annotations

import pandas as pd

from src.inventory.cost_model import CostConfig
from src.inventory.lead_time import OrderPipeline
from src.inventory.policies import ForecastOrderUpToPolicy
from src.inventory.simulator import (
    InventorySimulationConfig,
    simulate_lost_sales,
    simulate_lost_sales_summary_only,
    simulate_policy_set,
    simulate_policy_set_summary_only,
)


def _demand(
    values: list[float],
    start: str = "2020-01-01",
    item_id: str = "item_A",
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": item_id,
            "item_id": item_id,
            "store_id": "CA_1",
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "demand": values,
        }
    )


def _forecast(
    values: list[float],
    start: str = "2020-01-02",
    item_id: str = "item_A",
    model: str = "naive",
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": item_id,
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "horizon": list(range(1, len(values) + 1)),
            "forecast": values,
            "model": model,
        }
    )


def _ending_inventory_from_trace(daily: pd.DataFrame, policy: str) -> float:
    policy_daily = daily[daily["policy"].eq(policy)]
    return float(policy_daily.groupby("id", sort=True).tail(1)["ending_on_hand"].sum())


def test_order_pipeline_receives_only_orders_scheduled_for_the_current_date() -> None:
    pipeline = OrderPipeline()
    pipeline.place(
        order_date=pd.Timestamp("2020-01-01"),
        arrival_date=pd.Timestamp("2020-01-03"),
        quantity=5,
    )
    pipeline.place(
        order_date=pd.Timestamp("2020-01-02"),
        arrival_date=pd.Timestamp("2020-01-03"),
        quantity=2,
    )
    pipeline.place(
        order_date=pd.Timestamp("2020-01-02"),
        arrival_date=pd.Timestamp("2020-01-04"),
        quantity=7,
    )

    assert pipeline.pending_quantity() == 14
    assert pipeline.receive(pd.Timestamp("2020-01-02")) == 0
    assert pipeline.receive(pd.Timestamp("2020-01-03")) == 7
    assert pipeline.pending_quantity() == 7
    assert pipeline.receive(pd.Timestamp("2020-01-04")) == 7
    assert pipeline.pending_quantity() == 0


def test_lost_sales_simulation_tracks_daily_state_and_cost_components() -> None:
    demand = _demand([5, 3, 6, 2])
    forecast = _forecast([4, 4, 4])
    policy = ForecastOrderUpToPolicy(name="base", forecast_window_days=1)
    config = InventorySimulationConfig(initial_inventory=5, lead_time_days=1)
    costs = CostConfig(holding_cost_per_unit=1, stockout_cost_per_unit=10)

    result = simulate_lost_sales(demand, forecast, policy=policy, config=config, costs=costs)
    daily = result.daily.sort_values("date").reset_index(drop=True)

    assert list(daily["incoming_order_units"]) == [0.0, 4.0, 3.0, 4.0]
    assert list(daily["on_hand_available"]) == [5.0, 4.0, 4.0, 4.0]
    assert list(daily["fulfilled_demand"]) == [5.0, 3.0, 4.0, 2.0]
    assert list(daily["lost_sales"]) == [0.0, 0.0, 2.0, 0.0]
    assert list(daily["ending_on_hand"]) == [0.0, 1.0, 0.0, 2.0]
    assert list(daily["order_quantity"]) == [4.0, 3.0, 4.0, 0.0]
    assert list(daily["holding_cost"]) == [0.0, 1.0, 0.0, 2.0]
    assert list(daily["stockout_cost"]) == [0.0, 0.0, 20.0, 0.0]
    assert list(daily["total_cost"]) == [0.0, 1.0, 20.0, 2.0]

    assert result.summary["total_demand"] == 16.0
    assert result.summary["fulfilled_demand"] == 14.0
    assert result.summary["lost_sales"] == 2.0
    assert result.summary["fill_rate"] == 0.875
    assert result.summary["total_cost"] == 23.0


def test_simulation_can_run_ninety_day_horizon() -> None:
    demand = _demand([1.0] * 90)
    forecast = _forecast([1.0] * 90)
    policy = ForecastOrderUpToPolicy(name="base", forecast_window_days=1)
    config = InventorySimulationConfig(initial_inventory=1, lead_time_days=1)
    costs = CostConfig(holding_cost_per_unit=1, stockout_cost_per_unit=10)

    result = simulate_lost_sales(demand, forecast, policy=policy, config=config, costs=costs)

    assert len(result.daily) == 90
    assert result.summary["total_demand"] == 90.0
    assert result.summary["lost_sales"] == 0.0
    assert result.summary["fill_rate"] == 1.0


def test_same_forecast_can_compare_multiple_policy_settings() -> None:
    demand = _demand([0.0, 10.0, 0.0])
    forecast = _forecast([2.0, 2.0, 2.0])
    config = InventorySimulationConfig(initial_inventory=0, lead_time_days=1)
    costs = CostConfig(holding_cost_per_unit=1, stockout_cost_per_unit=10)
    policies = [
        ForecastOrderUpToPolicy(name="low_stock", forecast_window_days=1),
        ForecastOrderUpToPolicy(name="buffered", forecast_window_days=1, safety_stock_units=8),
    ]

    comparison = simulate_policy_set(
        demand,
        forecast,
        policies=policies,
        config=config,
        costs=costs,
    )
    summary = comparison.summary.set_index("policy")

    assert list(comparison.daily["policy"].drop_duplicates()) == ["low_stock", "buffered"]
    assert summary.loc["low_stock", "lost_sales"] == 8.0
    assert summary.loc["buffered", "lost_sales"] == 0.0
    assert summary.loc["buffered", "holding_cost"] > summary.loc["low_stock", "holding_cost"]


def test_summary_only_simulation_matches_trace_summary_for_core_metrics() -> None:
    demand = pd.concat(
        [
            _demand([5, 3, 6, 2], item_id="item_A"),
            _demand([2, 7, 1, 4], item_id="item_B"),
        ],
        ignore_index=True,
    )
    forecast = pd.concat(
        [
            _forecast([4, 4, 4, 4], item_id="item_A"),
            _forecast([3, 3, 3, 3], item_id="item_B"),
        ],
        ignore_index=True,
    )
    policy = ForecastOrderUpToPolicy(name="base", forecast_window_days=1)
    config = InventorySimulationConfig(initial_inventory=5, lead_time_days=2)
    costs = CostConfig(holding_cost_per_unit=1, stockout_cost_per_unit=10)

    traced = simulate_lost_sales(demand, forecast, policy=policy, config=config, costs=costs)
    summary_only = simulate_lost_sales_summary_only(
        demand,
        forecast,
        policy=policy,
        config=config,
        costs=costs,
    )

    for metric in [
        "total_cost",
        "holding_cost",
        "stockout_cost",
        "fill_rate",
    ]:
        assert summary_only.summary[metric] == traced.summary[metric]
    assert summary_only.summary["lost_sales_units"] == traced.summary["lost_sales"]
    assert summary_only.summary["ending_inventory"] == _ending_inventory_from_trace(
        traced.daily,
        "base",
    )
    assert summary_only.daily.empty


def test_summary_only_policy_set_keeps_policy_level_rows() -> None:
    demand = _demand([0.0, 10.0, 0.0])
    forecast = _forecast([2.0, 2.0, 2.0])
    config = InventorySimulationConfig(initial_inventory=0, lead_time_days=1)
    costs = CostConfig(holding_cost_per_unit=1, stockout_cost_per_unit=10)
    policies = [
        ForecastOrderUpToPolicy(name="low_stock", forecast_window_days=1),
        ForecastOrderUpToPolicy(name="buffered", forecast_window_days=1, safety_stock_units=8),
    ]

    traced = simulate_policy_set(demand, forecast, policies=policies, config=config, costs=costs)
    summary_only = simulate_policy_set_summary_only(
        demand,
        forecast,
        policies=policies,
        config=config,
        costs=costs,
    )

    traced_by_policy = traced.summary.set_index("policy")
    summary_by_policy = summary_only.summary.set_index("policy")
    for policy in ["low_stock", "buffered"]:
        for metric in [
            "total_cost",
            "holding_cost",
            "stockout_cost",
            "fill_rate",
            "lost_sales",
        ]:
            assert summary_by_policy.loc[policy, metric] == traced_by_policy.loc[policy, metric]
        assert (
            summary_by_policy.loc[policy, "lost_sales_units"]
            == traced_by_policy.loc[
                policy,
                "lost_sales",
            ]
        )
        assert summary_by_policy.loc[policy, "ending_inventory"] == _ending_inventory_from_trace(
            traced.daily,
            policy,
        )
    assert summary_only.daily.empty
