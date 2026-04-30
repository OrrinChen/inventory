from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation.forecast_metrics import (
    evaluate_point_forecast,
    mean_absolute_error,
    pinball_loss,
    root_mean_squared_error,
    symmetric_mean_absolute_percentage_error,
    weighted_absolute_percentage_error,
)
from src.forecasting.moving_average import moving_average_forecast
from src.forecasting.naive import naive_forecast
from src.forecasting.seasonal_naive import seasonal_naive_forecast


def _demand_frame() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=12, freq="D")
    rows = []
    for item_id, values in {
        "item_A": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
        "item_B": [5, 0, 5, 0, 5, 0, 5, 0, 5, 0, 5, 0],
    }.items():
        for date, value in zip(dates, values):
            rows.append(
                {
                    "id": item_id,
                    "item_id": item_id,
                    "store_id": "CA_1",
                    "date": date,
                    "demand": value,
                }
            )
    return pd.DataFrame(rows)


def test_naive_forecast_repeats_last_observed_value_for_each_horizon() -> None:
    demand = _demand_frame()

    forecast = naive_forecast(demand, cutoff_date="2020-01-08", horizon=4)

    item_a = forecast[forecast["id"] == "item_A"].sort_values("horizon")
    item_b = forecast[forecast["id"] == "item_B"].sort_values("horizon")

    assert list(item_a["forecast"]) == [17.0, 17.0, 17.0, 17.0]
    assert list(item_b["forecast"]) == [0.0, 0.0, 0.0, 0.0]
    assert list(item_a["date"]) == list(pd.date_range("2020-01-09", periods=4, freq="D"))
    assert set(forecast.columns) >= {"id", "date", "horizon", "forecast", "model"}
    assert set(forecast["model"]) == {"naive"}


def test_seasonal_naive_uses_only_same_season_values_before_cutoff() -> None:
    demand = _demand_frame()

    forecast = seasonal_naive_forecast(
        demand,
        cutoff_date="2020-01-08",
        horizon=4,
        seasonal_period=7,
    )

    item_a = forecast[forecast["id"] == "item_A"].sort_values("horizon")
    item_b = forecast[forecast["id"] == "item_B"].sort_values("horizon")

    assert list(item_a["forecast"]) == [11.0, 12.0, 13.0, 14.0]
    assert list(item_b["forecast"]) == [0.0, 5.0, 0.0, 5.0]
    assert set(forecast["model"]) == {"seasonal_naive_7"}


def test_seasonal_naive_falls_back_to_last_observed_when_history_is_too_short() -> None:
    demand = _demand_frame()

    forecast = seasonal_naive_forecast(
        demand,
        cutoff_date="2020-01-03",
        horizon=2,
        seasonal_period=7,
    )

    item_a = forecast[forecast["id"] == "item_A"].sort_values("horizon")

    assert list(item_a["forecast"]) == [12.0, 12.0]


def test_moving_average_forecast_uses_lagged_window_before_cutoff() -> None:
    demand = _demand_frame()

    forecast = moving_average_forecast(
        demand,
        cutoff_date="2020-01-08",
        horizon=3,
        window=3,
    )

    item_a = forecast[forecast["id"] == "item_A"].sort_values("horizon")
    item_b = forecast[forecast["id"] == "item_B"].sort_values("horizon")

    assert list(item_a["forecast"]) == [16.0, 16.0, 16.0]
    assert list(item_b["forecast"]) == [5 / 3, 5 / 3, 5 / 3]
    assert set(forecast["model"]) == {"moving_average_3"}


def test_baselines_can_emit_twenty_eight_day_outputs() -> None:
    demand = _demand_frame()

    forecasts = [
        naive_forecast(demand, cutoff_date="2020-01-08", horizon=28),
        seasonal_naive_forecast(demand, cutoff_date="2020-01-08", horizon=28, seasonal_period=7),
        moving_average_forecast(demand, cutoff_date="2020-01-08", horizon=28, window=3),
    ]

    for forecast in forecasts:
        assert forecast.groupby("id")["horizon"].nunique().to_dict() == {
            "item_A": 28,
            "item_B": 28,
        }
        assert forecast["date"].min() == pd.Timestamp("2020-01-09")
        assert forecast["date"].max() == pd.Timestamp("2020-02-05")
        assert not forecast["forecast"].isna().any()


def test_forecast_metrics_use_matching_actual_and_forecast_rows() -> None:
    actual = pd.Series([10.0, 20.0, 0.0, 5.0])
    forecast = pd.Series([8.0, 22.0, 1.0, 5.0])

    assert root_mean_squared_error(actual, forecast) == 1.5
    assert mean_absolute_error(actual, forecast) == 1.25
    assert weighted_absolute_percentage_error(actual, forecast) == 1.25 / 8.75
    assert symmetric_mean_absolute_percentage_error(actual, forecast) == np.mean(
        [2 / 9, 2 / 21, 2 / 1, 0]
    )
    assert pinball_loss(actual, forecast, quantile=0.8) == np.mean([1.6, 0.4, 0.2, 0.0])


def test_evaluate_point_forecast_joins_actuals_and_forecasts_on_id_and_date() -> None:
    demand = _demand_frame()
    forecast = naive_forecast(demand, cutoff_date="2020-01-08", horizon=4)

    metrics = evaluate_point_forecast(demand, forecast)

    assert metrics["n"] == 8
    assert metrics["rmse"] > 0
    assert metrics["mae"] > 0
    assert metrics["wape"] > 0
    assert metrics["smape"] > 0


def test_evaluate_point_forecast_rejects_forecasts_without_matching_actuals() -> None:
    demand = _demand_frame()
    forecast = naive_forecast(demand, cutoff_date="2020-01-08", horizon=28)

    try:
        evaluate_point_forecast(demand, forecast)
    except ValueError as error:
        assert "missing actual demand" in str(error)
    else:
        raise AssertionError("expected missing actual demand error")
