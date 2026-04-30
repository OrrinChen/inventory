from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.main_experiment import (
    add_heuristic_uncertainty_columns,
    build_baseline_forecast_set,
    run_main_experiment,
)
from src.inventory.cost_model import CostConfig
from src.inventory.policies import ForecastOrderUpToPolicy


def _demand(values: list[float], start: str = "2020-01-01") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "demand": values,
        }
    )


def _forecast(model: str, values: list[float], start: str = "2020-01-01") -> pd.DataFrame:
    dates = pd.date_range(start, periods=len(values), freq="D")
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": dates,
            "horizon": list(range(1, len(values) + 1)),
            "forecast": values,
            "model": model,
        }
    )


def test_main_experiment_builds_rmse_vs_inventory_cost_rank_table() -> None:
    demand = _demand([10.0, 10.0, 10.0, 10.0])
    lower_rmse = _forecast("lower_rmse_understock", [9.0, 9.0, 9.0, 9.0])
    higher_rmse = _forecast("higher_rmse_buffered", [15.0, 15.0, 15.0, 15.0])
    forecasts = pd.concat([lower_rmse, higher_rmse], ignore_index=True)
    policies = [ForecastOrderUpToPolicy(name="point", forecast_window_days=1)]

    result = run_main_experiment(
        demand=demand,
        forecasts=forecasts,
        policies=policies,
        scenario_path=Path("configs/cost_scenarios.yaml"),
        scenario_names=["high_stockout_penalty"],
        initial_inventory=10.0,
        lead_time_days=1,
    )
    table = result.main_table.set_index(["scenario", "policy", "model"])

    assert set(result.main_table.columns) >= {
        "scenario",
        "policy",
        "model",
        "rmse",
        "wape",
        "pinball_loss_q_0.50",
        "total_cost",
        "holding_cost",
        "stockout_cost",
        "fill_rate",
        "service_level",
        "rmse_rank",
        "inventory_cost_rank",
        "rank_gap",
    }
    assert (
        table.loc[("high_stockout_penalty", "point", "lower_rmse_understock"), "rmse_rank"] == 1.0
    )
    assert (
        table.loc[
            ("high_stockout_penalty", "point", "lower_rmse_understock"),
            "inventory_cost_rank",
        ]
        == 2.0
    )
    assert table.loc[("high_stockout_penalty", "point", "higher_rmse_buffered"), "rmse_rank"] == 2.0
    assert (
        table.loc[
            ("high_stockout_penalty", "point", "higher_rmse_buffered"),
            "inventory_cost_rank",
        ]
        == 1.0
    )


def test_default_policy_factory_compares_all_policy_families_by_cost_scenario() -> None:
    demand = _demand([0.0, 10.0, 10.0, 0.0])
    forecast = add_heuristic_uncertainty_columns(_forecast("point_model", [8.0, 8.0, 8.0, 8.0]))

    result = run_main_experiment(
        demand=demand,
        forecasts=forecast,
        scenario_path=Path("configs/cost_scenarios.yaml"),
        scenario_names=["balanced", "high_stockout_penalty"],
        initial_inventory=0.0,
        lead_time_days=1,
    )

    assert set(result.main_table["scenario"]) == {"balanced", "high_stockout_penalty"}
    assert set(result.main_table["policy"]) == {
        "point_safety_stock",
        "newsvendor",
        "service_level_90",
        "cvar_robust",
    }
    assert result.main_table["model"].unique().tolist() == ["point_model"]
    assert result.main_table["forecast_uncertainty_source"].eq("heuristic_point_envelope").all()


def test_build_baseline_forecast_set_outputs_policy_ready_baselines() -> None:
    demand = _demand(
        [
            10.0,
            12.0,
            14.0,
            16.0,
            18.0,
            20.0,
            22.0,
            24.0,
            26.0,
            28.0,
        ]
    )

    forecasts = build_baseline_forecast_set(
        demand=demand,
        cutoff_date="2020-01-07",
        horizon=3,
        moving_average_window=3,
        seasonal_period=7,
    )

    assert set(forecasts["model"]) == {"naive", "seasonal_naive_7", "moving_average_3"}
    assert forecasts.groupby("model")["horizon"].nunique().to_dict() == {
        "moving_average_3": 3,
        "naive": 3,
        "seasonal_naive_7": 3,
    }
    assert set(forecasts.columns) >= {
        "forecast_std",
        "q_0.50",
        "q_0.80",
        "q_0.90",
        "q_0.95",
        "forecast_uncertainty_source",
    }
    assert forecasts["forecast_uncertainty_source"].eq("heuristic_point_envelope").all()


def test_main_experiment_accepts_cost_config_mapping_without_yaml() -> None:
    demand = _demand([10.0, 10.0, 10.0])
    forecasts = _forecast("point_model", [10.0, 10.0, 10.0])

    result = run_main_experiment(
        demand=demand,
        forecasts=forecasts,
        policies=[ForecastOrderUpToPolicy(name="point", forecast_window_days=1)],
        cost_scenarios={
            "balanced": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=3.0)
        },
        initial_inventory=10.0,
        lead_time_days=1,
    )

    assert result.main_table["scenario"].tolist() == ["balanced"]
    assert result.forecast_metrics["model"].tolist() == ["point_model"]
