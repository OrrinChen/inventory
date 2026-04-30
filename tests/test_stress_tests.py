from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.stress_tests import (
    DemandShock,
    build_cost_ratio_sensitivity,
    load_cost_scenarios,
    run_cost_scenarios,
    run_demand_shock_tests,
    run_lead_time_sensitivity,
)
from src.inventory.policies import (
    PointForecastSafetyStockPolicy,
    ServiceLevelPolicy,
)


def _demand(values: list[float], start: str = "2020-01-01") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "demand": values,
        }
    )


def _forecast(values: list[float], start: str = "2020-01-02") -> pd.DataFrame:
    dates = pd.date_range(start, periods=len(values), freq="D")
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": dates,
            "horizon": list(range(1, len(values) + 1)),
            "forecast": values,
            "forecast_std": [2.0] * len(values),
            "q_0.50": [value * 0.9 for value in values],
            "q_0.80": [value * 1.1 for value in values],
            "q_0.90": [value * 1.25 for value in values],
            "q_0.95": [value * 1.5 for value in values],
        }
    )


def test_load_cost_scenarios_reads_named_cost_configs() -> None:
    scenarios = load_cost_scenarios(Path("configs/cost_scenarios.yaml"))

    assert set(scenarios) >= {"balanced", "high_stockout_penalty", "high_overstock_penalty"}
    assert scenarios["balanced"].holding_cost_per_unit == 1.0
    assert scenarios["balanced"].stockout_cost_per_unit == 3.0
    assert scenarios["high_stockout_penalty"].stockout_cost_per_unit == 10.0


def test_run_cost_scenarios_compares_policies_under_identical_forecasts() -> None:
    demand = _demand([0.0, 10.0, 0.0])
    forecast = _forecast([2.0, 2.0, 2.0])
    policies = [
        PointForecastSafetyStockPolicy(name="low_stock", forecast_window_days=1),
        ServiceLevelPolicy(name="service_90", forecast_window_days=1, target_service_level=0.9),
    ]

    result = run_cost_scenarios(
        demand=demand,
        forecast=forecast,
        policies=policies,
        scenario_path=Path("configs/cost_scenarios.yaml"),
        scenario_names=["balanced", "high_stockout_penalty"],
        initial_inventory=0.0,
        lead_time_days=1,
    )
    summary = result.summary.set_index(["scenario", "policy"])

    assert set(result.summary["scenario"]) == {"balanced", "high_stockout_penalty"}
    assert set(result.summary["policy"]) == {"low_stock", "service_90"}
    assert (
        summary.loc[("high_stockout_penalty", "low_stock"), "total_cost"]
        > summary.loc[
            ("balanced", "low_stock"),
            "total_cost",
        ]
    )
    assert set(result.summary.columns) >= {
        "scenario",
        "policy",
        "holding_cost",
        "stockout_cost",
        "fill_rate",
        "service_level",
    }


def test_lead_time_sensitivity_shows_longer_lead_time_can_increase_stockouts() -> None:
    demand = _demand([0.0, 10.0, 10.0, 10.0, 0.0])
    forecast = _forecast([10.0, 10.0, 10.0, 10.0, 0.0])
    policy = PointForecastSafetyStockPolicy(name="point", forecast_window_days=1)

    result = run_lead_time_sensitivity(
        demand=demand,
        forecast=forecast,
        policies=[policy],
        lead_time_days=[1, 3],
        initial_inventory=0.0,
        holding_cost_per_unit=1.0,
        stockout_cost_per_unit=10.0,
    )
    summary = result.summary.set_index("lead_time_days")

    assert set(summary.index) == {1, 3}
    assert summary.loc[3, "lost_sales"] > summary.loc[1, "lost_sales"]
    assert summary.loc[3, "stockout_cost"] > summary.loc[1, "stockout_cost"]


def test_demand_shock_runner_compares_baseline_and_shocked_demand() -> None:
    demand = _demand([4.0, 4.0, 4.0, 4.0])
    forecast = _forecast([4.0, 4.0, 4.0, 4.0])
    policy = PointForecastSafetyStockPolicy(name="point", forecast_window_days=1)
    shock = DemandShock(
        name="holiday_spike",
        start_date=pd.Timestamp("2020-01-02"),
        end_date=pd.Timestamp("2020-01-03"),
        multiplier=3.0,
    )

    result = run_demand_shock_tests(
        demand=demand,
        forecast=forecast,
        policies=[policy],
        shocks=[shock],
        initial_inventory=4.0,
        lead_time_days=1,
        holding_cost_per_unit=1.0,
        stockout_cost_per_unit=10.0,
    )
    summary = result.summary.set_index("stress_test")

    assert set(summary.index) == {"baseline", "holiday_spike"}
    assert summary.loc["holiday_spike", "total_demand"] > summary.loc["baseline", "total_demand"]
    assert summary.loc["holiday_spike", "lost_sales"] >= summary.loc["baseline", "lost_sales"]
    assert demand.loc[1, "demand"] == 4.0


def test_cost_ratio_sensitivity_is_plot_ready_and_records_critical_ratio() -> None:
    demand = _demand([0.0, 10.0, 0.0])
    forecast = _forecast([10.0, 10.0, 10.0])

    result = build_cost_ratio_sensitivity(
        demand=demand,
        forecast=forecast,
        holding_costs=[1.0, 3.0],
        stockout_costs=[2.0, 10.0],
        initial_inventory=0.0,
        lead_time_days=1,
    )

    assert len(result.summary) == 4
    assert set(result.summary.columns) >= {
        "holding_cost_per_unit",
        "stockout_cost_per_unit",
        "cost_ratio",
        "critical_ratio",
        "total_cost",
        "fill_rate",
    }
    assert result.summary["critical_ratio"].between(0, 1).all()
    assert result.summary["cost_ratio"].max() == 10.0
