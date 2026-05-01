from __future__ import annotations

import numpy as np
import pandas as pd


def root_mean_squared_error(actual: pd.Series, forecast: pd.Series) -> float:
    """Root mean squared forecast error."""
    actual_array, forecast_array = _aligned_arrays(actual, forecast)
    return float(np.sqrt(np.mean((actual_array - forecast_array) ** 2)))


def mean_absolute_error(actual: pd.Series, forecast: pd.Series) -> float:
    """Mean absolute forecast error."""
    actual_array, forecast_array = _aligned_arrays(actual, forecast)
    return float(np.mean(np.abs(actual_array - forecast_array)))


def weighted_absolute_percentage_error(actual: pd.Series, forecast: pd.Series) -> float:
    """WAPE: sum absolute error divided by sum absolute actual demand."""
    actual_array, forecast_array = _aligned_arrays(actual, forecast)
    denominator = np.sum(np.abs(actual_array))
    if denominator == 0:
        return float("nan")
    return float(np.sum(np.abs(actual_array - forecast_array)) / denominator)


def symmetric_mean_absolute_percentage_error(actual: pd.Series, forecast: pd.Series) -> float:
    """sMAPE using absolute error divided by the average absolute actual and forecast."""
    actual_array, forecast_array = _aligned_arrays(actual, forecast)
    denominator = (np.abs(actual_array) + np.abs(forecast_array)) / 2
    values = np.divide(
        np.abs(actual_array - forecast_array),
        denominator,
        out=np.zeros_like(actual_array, dtype=float),
        where=denominator != 0,
    )
    return float(np.mean(values))


def pinball_loss(actual: pd.Series, forecast: pd.Series, quantile: float) -> float:
    """Pinball loss for quantile forecasts."""
    if quantile <= 0 or quantile >= 1:
        raise ValueError("quantile must be between 0 and 1")

    actual_array, forecast_array = _aligned_arrays(actual, forecast)
    error = actual_array - forecast_array
    return float(np.mean(np.maximum(quantile * error, (quantile - 1) * error)))


def quantile_coverage(actual: pd.Series, forecast_quantile: pd.Series) -> float:
    """Empirical one-sided coverage for a forecast quantile."""
    actual_array, forecast_array = _aligned_arrays(actual, forecast_quantile)
    return float(np.mean(actual_array <= forecast_array))


def quantile_calibration_error(
    actual: pd.Series,
    forecast_quantile: pd.Series,
    quantile: float,
) -> float:
    """Absolute gap between empirical coverage and target quantile level."""
    if quantile <= 0 or quantile >= 1:
        raise ValueError("quantile must be between 0 and 1")
    return float(round(abs(quantile_coverage(actual, forecast_quantile) - quantile), 12))


def interval_coverage(actual: pd.Series, lower: pd.Series, upper: pd.Series) -> float:
    """Empirical two-sided coverage for a prediction interval."""
    actual_array, lower_array, upper_array = _aligned_interval_arrays(actual, lower, upper)
    return float(np.mean((actual_array >= lower_array) & (actual_array <= upper_array)))


def mean_interval_width(lower: pd.Series, upper: pd.Series) -> float:
    """Mean prediction interval width."""
    lower_array, upper_array = _aligned_arrays(lower, upper)
    width = upper_array - lower_array
    if (width < 0).any():
        raise ValueError("interval upper bound must be greater than or equal to lower bound")
    return float(np.mean(width))


def point_forecast_metrics(actual: pd.Series, forecast: pd.Series) -> dict[str, float]:
    """Return the standard point forecast metric bundle for baseline comparisons."""
    return {
        "rmse": root_mean_squared_error(actual, forecast),
        "mae": mean_absolute_error(actual, forecast),
        "wape": weighted_absolute_percentage_error(actual, forecast),
        "smape": symmetric_mean_absolute_percentage_error(actual, forecast),
    }


def evaluate_point_forecast(
    actuals: pd.DataFrame,
    forecasts: pd.DataFrame,
    group_column: str = "id",
    date_column: str = "date",
    actual_column: str = "demand",
    forecast_column: str = "forecast",
) -> dict[str, float]:
    """Compute point metrics after aligning actual and forecast rows by group and date."""
    actual_required = {group_column, date_column, actual_column}
    forecast_required = {group_column, date_column, forecast_column}
    actual_missing = actual_required - set(actuals.columns)
    forecast_missing = forecast_required - set(forecasts.columns)
    if actual_missing:
        raise ValueError(f"actuals missing required columns: {sorted(actual_missing)}")
    if forecast_missing:
        raise ValueError(f"forecasts missing required columns: {sorted(forecast_missing)}")

    actual_frame = actuals[[group_column, date_column, actual_column]].copy()
    forecast_frame = forecasts[[group_column, date_column, forecast_column]].copy()
    actual_frame[date_column] = pd.to_datetime(actual_frame[date_column])
    forecast_frame[date_column] = pd.to_datetime(forecast_frame[date_column])

    joined = forecast_frame.merge(
        actual_frame,
        on=[group_column, date_column],
        how="left",
        validate="one_to_one",
    )
    if joined[actual_column].isna().any():
        missing_count = int(joined[actual_column].isna().sum())
        raise ValueError(f"forecast has {missing_count} rows with missing actual demand")

    metrics = point_forecast_metrics(joined[actual_column], joined[forecast_column])
    metrics["n"] = float(len(joined))
    return metrics


def _aligned_arrays(actual: pd.Series, forecast: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    actual_array = pd.Series(actual).astype(float).to_numpy()
    forecast_array = pd.Series(forecast).astype(float).to_numpy()
    if actual_array.shape != forecast_array.shape:
        raise ValueError("actual and forecast must have the same shape")
    if np.isnan(actual_array).any() or np.isnan(forecast_array).any():
        raise ValueError("actual and forecast must not contain NaN values")
    return actual_array, forecast_array


def _aligned_interval_arrays(
    actual: pd.Series,
    lower: pd.Series,
    upper: pd.Series,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    actual_array = pd.Series(actual).astype(float).to_numpy()
    lower_array = pd.Series(lower).astype(float).to_numpy()
    upper_array = pd.Series(upper).astype(float).to_numpy()
    if actual_array.shape != lower_array.shape or actual_array.shape != upper_array.shape:
        raise ValueError("actual, lower, and upper interval values must have the same shape")
    if np.isnan(actual_array).any() or np.isnan(lower_array).any() or np.isnan(upper_array).any():
        raise ValueError("actual, lower, and upper interval values must not contain NaN values")
    if (upper_array < lower_array).any():
        raise ValueError("interval upper bound must be greater than or equal to lower bound")
    return actual_array, lower_array, upper_array
