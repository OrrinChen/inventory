from __future__ import annotations

import argparse
from collections.abc import Iterable

import pandas as pd


def build_split_conformal_intervals(
    forecasts: pd.DataFrame,
    calibration_actuals: pd.DataFrame,
    calibration_forecasts: pd.DataFrame,
    confidence_levels: Iterable[float],
    group_column: str = "id",
    date_column: str = "date",
    actual_column: str = "demand",
    forecast_column: str = "forecast",
    model_column: str = "model",
    model_suffix: str = "_split_conformal",
) -> pd.DataFrame:
    """Add split conformal two-sided interval columns to future forecasts.

    The interval radius is the empirical quantile of absolute pre-cutoff forecast residuals for
    each deterministic baseline model. The upper interval bound is also exposed as `q_<level>` so
    the existing newsvendor, service-level, and CVaR-style inventory policies can consume the
    forecast without special casing conformal rows.
    """
    levels = _validate_confidence_levels(confidence_levels)
    _validate_required_columns(
        forecasts,
        {group_column, date_column, forecast_column, model_column},
        "forecasts",
    )
    _validate_required_columns(
        calibration_actuals,
        {group_column, date_column, actual_column},
        "calibration_actuals",
    )
    _validate_required_columns(
        calibration_forecasts,
        {group_column, date_column, forecast_column, model_column},
        "calibration_forecasts",
    )

    residuals = _absolute_calibration_residuals(
        actuals=calibration_actuals,
        forecasts=calibration_forecasts,
        group_column=group_column,
        date_column=date_column,
        actual_column=actual_column,
        forecast_column=forecast_column,
        model_column=model_column,
    )
    output_frames = []
    for model_name, model_forecast in forecasts.groupby(model_column, sort=True):
        model_scores = residuals[residuals[model_column] == model_name]["absolute_residual"]
        if model_scores.empty:
            raise ValueError(f"no calibration residuals for model: {model_name}")

        conformal = model_forecast.copy()
        conformal[model_column] = f"{model_name}{model_suffix}"
        forecast_values = conformal[forecast_column].astype(float)
        for level in levels:
            radius = float(model_scores.quantile(level))
            lower_column = f"interval_{level:.2f}_lower"
            upper_column = f"interval_{level:.2f}_upper"
            conformal[lower_column] = (forecast_values - radius).clip(lower=0.0)
            conformal[upper_column] = (forecast_values + radius).clip(lower=0.0)
            conformal[f"q_{level:.2f}"] = conformal[upper_column]

        conformal["calibration_residual_count"] = int(len(model_scores))
        conformal["forecast_uncertainty_source"] = "split_conformal_interval"
        output_frames.append(conformal)

    return pd.concat(output_frames, ignore_index=True)


def _absolute_calibration_residuals(
    actuals: pd.DataFrame,
    forecasts: pd.DataFrame,
    group_column: str,
    date_column: str,
    actual_column: str,
    forecast_column: str,
    model_column: str,
) -> pd.DataFrame:
    actual_frame = actuals[[group_column, date_column, actual_column]].copy()
    forecast_frame = forecasts[[group_column, date_column, forecast_column, model_column]].copy()
    actual_frame[date_column] = pd.to_datetime(actual_frame[date_column])
    forecast_frame[date_column] = pd.to_datetime(forecast_frame[date_column])
    joined = forecast_frame.merge(
        actual_frame,
        on=[group_column, date_column],
        how="left",
        validate="many_to_one",
    )
    if joined[actual_column].isna().any():
        missing_count = int(joined[actual_column].isna().sum())
        raise ValueError(f"calibration forecasts have {missing_count} missing actual rows")
    joined["absolute_residual"] = (
        joined[actual_column].astype(float) - joined[forecast_column].astype(float)
    ).abs()
    return joined


def _validate_confidence_levels(confidence_levels: Iterable[float]) -> list[float]:
    values = sorted(float(level) for level in confidence_levels)
    if not values:
        raise ValueError("confidence_levels must not be empty")
    for level in values:
        if level <= 0 or level >= 1:
            raise ValueError("confidence levels must be between 0 and 1")
    return values


def _validate_required_columns(frame: pd.DataFrame, required: set[str], frame_name: str) -> None:
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{frame_name} missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError(f"{frame_name} must not be empty")


def _build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(description="Split conformal interval forecast utilities.")


def main() -> None:
    _build_parser().parse_args()


if __name__ == "__main__":
    main()
