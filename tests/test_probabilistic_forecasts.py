from __future__ import annotations

import pandas as pd

from src.evaluation.forecast_metrics import (
    interval_coverage,
    mean_interval_width,
    quantile_calibration_error,
    quantile_coverage,
)
from src.evaluation.main_experiment import (
    build_calibrated_baseline_forecast_set,
    build_conformal_baseline_forecast_set,
    evaluate_forecast_models,
)
from src.forecasting.calibration import calibrate_quantile_forecasts
from src.forecasting.conformal_intervals import build_split_conformal_intervals


def _demand(values: list[float], start: str = "2020-01-01") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "demand": values,
        }
    )


def _forecast(
    model: str,
    values: list[float],
    start: str = "2020-01-01",
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "horizon": list(range(1, len(values) + 1)),
            "forecast": values,
            "model": model,
        }
    )


def test_calibrate_quantile_forecasts_uses_historical_residual_quantiles() -> None:
    calibration_actuals = _demand([11.0, 13.0, 16.0, 20.0])
    calibration_forecasts = _forecast("naive", [10.0, 10.0, 10.0, 10.0])
    target_forecasts = _forecast("naive", [20.0, 20.0], start="2020-01-05")

    calibrated = calibrate_quantile_forecasts(
        forecasts=target_forecasts,
        calibration_actuals=calibration_actuals,
        calibration_forecasts=calibration_forecasts,
        quantiles=[0.5, 0.8],
        model_suffix="_calibrated",
    )

    assert calibrated["model"].unique().tolist() == ["naive_calibrated"]
    assert calibrated["forecast_uncertainty_source"].unique().tolist() == [
        "residual_calibrated_quantile"
    ]
    assert calibrated["calibration_residual_count"].unique().tolist() == [4]
    assert list(calibrated["q_0.50"]) == [24.5, 24.5]
    assert list(calibrated["q_0.80"]) == [27.6, 27.6]


def test_quantile_coverage_and_calibration_error_measure_empirical_reliability() -> None:
    actual = pd.Series([1.0, 2.0, 3.0, 4.0])
    forecast_quantile = pd.Series([1.5, 1.5, 3.5, 3.5])

    coverage = quantile_coverage(actual, forecast_quantile)

    assert coverage == 0.5
    assert quantile_calibration_error(actual, forecast_quantile, quantile=0.8) == 0.3


def test_split_conformal_intervals_use_pre_cutoff_absolute_residuals() -> None:
    calibration_actuals = _demand([9.0, 11.0, 14.0, 18.0])
    calibration_forecasts = _forecast("naive", [10.0, 10.0, 10.0, 10.0])
    target_forecasts = _forecast("naive", [20.0, 20.0], start="2020-01-05")

    conformal = build_split_conformal_intervals(
        forecasts=target_forecasts,
        calibration_actuals=calibration_actuals,
        calibration_forecasts=calibration_forecasts,
        confidence_levels=[0.80],
        model_suffix="_conformal",
    )

    assert conformal["model"].unique().tolist() == ["naive_conformal"]
    assert conformal["forecast_uncertainty_source"].unique().tolist() == [
        "split_conformal_interval"
    ]
    assert conformal["calibration_residual_count"].unique().tolist() == [4]
    assert conformal["interval_0.80_lower"].round(6).tolist() == [14.4, 14.4]
    assert conformal["interval_0.80_upper"].round(6).tolist() == [25.6, 25.6]
    assert conformal["q_0.80"].round(6).tolist() == [25.6, 25.6]


def test_interval_coverage_and_width_measure_two_sided_interval_quality() -> None:
    actual = pd.Series([1.0, 2.0, 5.0, 8.0])
    lower = pd.Series([0.0, 1.0, 4.0, 9.0])
    upper = pd.Series([2.0, 3.0, 6.0, 10.0])

    assert interval_coverage(actual, lower, upper) == 0.75
    assert mean_interval_width(lower, upper) == 1.75


def test_evaluate_forecast_models_reports_quantile_coverage_and_calibration_error() -> None:
    actuals = _demand([10.0, 20.0, 30.0, 40.0])
    forecasts = _forecast("calibrated", [10.0, 20.0, 30.0, 40.0])
    forecasts["q_0.80"] = [12.0, 22.0, 28.0, 38.0]
    forecasts["forecast_uncertainty_source"] = "residual_calibrated_quantile"

    metrics = evaluate_forecast_models(actuals, forecasts)
    row = metrics.set_index("model").loc["calibrated"]

    assert row["coverage_q_0.80"] == 0.5
    assert row["calibration_error_q_0.80"] == 0.3
    assert row["forecast_uncertainty_source"] == "residual_calibrated_quantile"


def test_evaluate_forecast_models_reports_interval_coverage_and_width() -> None:
    actuals = _demand([10.0, 20.0, 30.0, 40.0])
    forecasts = _forecast("split_conformal", [10.0, 20.0, 30.0, 40.0])
    forecasts["interval_0.80_lower"] = [8.0, 18.0, 31.0, 39.0]
    forecasts["interval_0.80_upper"] = [12.0, 22.0, 35.0, 41.0]
    forecasts["q_0.80"] = forecasts["interval_0.80_upper"]
    forecasts["forecast_uncertainty_source"] = "split_conformal_interval"

    metrics = evaluate_forecast_models(actuals, forecasts)
    row = metrics.set_index("model").loc["split_conformal"]

    assert row["interval_coverage_0.80"] == 0.75
    assert row["interval_width_0.80"] == 3.5
    assert row["coverage_q_0.80"] == 1.0


def test_build_calibrated_baseline_forecast_set_uses_pre_cutoff_calibration_window() -> None:
    demand = _demand(
        [
            10.0,
            12.0,
            11.0,
            13.0,
            12.0,
            14.0,
            13.0,
            15.0,
            20.0,
            19.0,
            21.0,
            22.0,
        ]
    )

    forecasts = build_calibrated_baseline_forecast_set(
        demand=demand,
        cutoff_date="2020-01-10",
        horizon=2,
        calibration_window_days=4,
        moving_average_window=3,
        seasonal_period=7,
        quantiles=[0.50, 0.80, 0.90],
    )

    assert set(forecasts["model"]) == {
        "naive_residual_calibrated",
        "seasonal_naive_7_residual_calibrated",
        "moving_average_3_residual_calibrated",
    }
    assert forecasts.groupby("model")["horizon"].nunique().eq(2).all()
    assert set(forecasts.columns) >= {
        "q_0.50",
        "q_0.80",
        "q_0.90",
        "calibration_residual_count",
        "forecast_uncertainty_source",
    }
    assert forecasts["forecast_uncertainty_source"].eq("residual_calibrated_quantile").all()


def test_build_conformal_baseline_forecast_set_uses_pre_cutoff_calibration_window() -> None:
    demand = _demand(
        [
            10.0,
            12.0,
            11.0,
            13.0,
            12.0,
            14.0,
            13.0,
            15.0,
            20.0,
            19.0,
            21.0,
            22.0,
        ]
    )

    forecasts = build_conformal_baseline_forecast_set(
        demand=demand,
        cutoff_date="2020-01-10",
        horizon=2,
        calibration_window_days=4,
        moving_average_window=3,
        seasonal_period=7,
        confidence_levels=[0.80, 0.90],
    )

    assert set(forecasts["model"]) == {
        "naive_split_conformal",
        "seasonal_naive_7_split_conformal",
        "moving_average_3_split_conformal",
    }
    assert forecasts.groupby("model")["horizon"].nunique().eq(2).all()
    assert set(forecasts.columns) >= {
        "interval_0.80_lower",
        "interval_0.80_upper",
        "interval_0.90_lower",
        "interval_0.90_upper",
        "q_0.80",
        "q_0.90",
        "calibration_residual_count",
        "forecast_uncertainty_source",
    }
    assert forecasts["forecast_uncertainty_source"].eq("split_conformal_interval").all()
