from __future__ import annotations

import argparse
from collections.abc import Iterable

import pandas as pd


def calibrate_quantile_forecasts(
    forecasts: pd.DataFrame,
    calibration_actuals: pd.DataFrame,
    calibration_forecasts: pd.DataFrame,
    quantiles: Iterable[float],
    group_column: str = "id",
    date_column: str = "date",
    actual_column: str = "demand",
    forecast_column: str = "forecast",
    model_column: str = "model",
    model_suffix: str = "_residual_calibrated",
) -> pd.DataFrame:
    """Add empirical residual quantile columns to a future forecast table.

    Calibration residuals are computed only from rows where both calibration forecasts and
    historical actual demand are available. Quantile forecasts are therefore based on pre-cutoff
    forecast errors, not on future evaluation demand.
    """
    quantile_values = _validate_quantiles(quantiles)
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

    residuals = _calibration_residuals(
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
        model_residuals = residuals[residuals[model_column] == model_name]["residual"]
        if model_residuals.empty:
            raise ValueError(f"no calibration residuals for model: {model_name}")

        calibrated = model_forecast.copy()
        calibrated[model_column] = f"{model_name}{model_suffix}"
        for quantile in quantile_values:
            residual_quantile = float(model_residuals.quantile(quantile))
            calibrated[f"q_{quantile:.2f}"] = (
                calibrated[forecast_column].astype(float) + residual_quantile
            ).clip(lower=0.0)
        calibrated["calibration_residual_count"] = int(len(model_residuals))
        calibrated["forecast_uncertainty_source"] = "residual_calibrated_quantile"
        output_frames.append(calibrated)

    return pd.concat(output_frames, ignore_index=True)


def _calibration_residuals(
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
    joined["residual"] = joined[actual_column].astype(float) - joined[forecast_column].astype(float)
    return joined


def _validate_quantiles(quantiles: Iterable[float]) -> list[float]:
    values = sorted(float(quantile) for quantile in quantiles)
    if not values:
        raise ValueError("quantiles must not be empty")
    for quantile in values:
        if quantile <= 0 or quantile >= 1:
            raise ValueError("quantiles must be between 0 and 1")
    return values


def _validate_required_columns(frame: pd.DataFrame, required: set[str], frame_name: str) -> None:
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{frame_name} missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError(f"{frame_name} must not be empty")


def _build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(description="Residual-calibrated quantile forecast utilities.")


def main() -> None:
    _build_parser().parse_args()


if __name__ == "__main__":
    main()
