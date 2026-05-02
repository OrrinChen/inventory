from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.forecasting.calibration import calibrate_quantile_forecasts
from src.forecasting.common import DEFAULT_IDENTITY_COLUMNS, validate_forecast_inputs
from src.forecasting.conformal_intervals import build_split_conformal_intervals

ModelFactory = Callable[..., object]


@dataclass(frozen=True)
class LightGbmFeatureFrames:
    """Supervised training rows and future prediction rows for direct-horizon LightGBM."""

    training: pd.DataFrame
    future: pd.DataFrame
    feature_columns: list[str]


def build_lightgbm_feature_frames(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    lag_days: Iterable[int] = (1, 7, 28),
    rolling_windows: Iterable[int] = (7, 28),
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> LightGbmFeatureFrames:
    """Build leakage-safe direct-horizon LightGBM features.

    Each training row represents an origin date and a forecast horizon. Features use only demand
    observed at or before the origin date, while the supervised target must be observed no later
    than `cutoff_date`. Future rows use the latest observed row at `cutoff_date` or earlier and
    contain no future demand-derived values.
    """
    cutoff = validate_forecast_inputs(
        demand=demand,
        cutoff_date=cutoff_date,
        horizon=horizon,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    lags = _validate_positive_ints(lag_days, "lag_days")
    windows = _validate_positive_ints(rolling_windows, "rolling_windows")

    frame = demand.copy()
    frame[date_column] = pd.to_datetime(frame[date_column])
    history = frame[frame[date_column] <= cutoff].copy()
    if history.empty:
        raise ValueError("cutoff_date leaves no LightGBM training history")

    base = _build_origin_feature_base(
        history=history,
        lag_days=lags,
        rolling_windows=windows,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    feature_columns = _feature_columns(base, lags, windows, group_column)
    training = _build_supervised_training_rows(
        base=base,
        horizon=horizon,
        cutoff=cutoff,
        feature_columns=feature_columns,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    future = _build_future_prediction_rows(
        base=base,
        cutoff=cutoff,
        horizon=horizon,
        feature_columns=feature_columns,
        group_column=group_column,
        date_column=date_column,
    )
    if training.empty:
        raise ValueError("LightGBM training frame is empty after lag and target filtering")
    if future.empty:
        raise ValueError("LightGBM future frame is empty after lag filtering")
    return LightGbmFeatureFrames(training=training, future=future, feature_columns=feature_columns)


def lightgbm_point_forecast(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    lag_days: Iterable[int] = (1, 7, 28),
    rolling_windows: Iterable[int] = (7, 28),
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
    model_name: str = "lightgbm_point",
    model_factory: ModelFactory | None = None,
    model_params: Mapping[str, object] | None = None,
) -> pd.DataFrame:
    """Fit a direct-horizon LightGBM point model and forecast the requested horizon."""
    frames = build_lightgbm_feature_frames(
        demand=demand,
        cutoff_date=cutoff_date,
        horizon=horizon,
        lag_days=lag_days,
        rolling_windows=rolling_windows,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    model = _build_regressor(
        objective="regression",
        model_factory=model_factory,
        model_params=model_params,
    )
    _fit(model, frames.training[frames.feature_columns], frames.training["target"])
    forecast_values = _predict(model, frames.future[frames.feature_columns])
    output = _forecast_output_frame(
        frames.future,
        forecast_values=forecast_values,
        model_name=model_name,
        uncertainty_source="lightgbm_point",
        group_column=group_column,
        date_column=date_column,
    )
    return output


def lightgbm_quantile_forecast(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    quantiles: Iterable[float] = (0.50, 0.80, 0.90, 0.95),
    lag_days: Iterable[int] = (1, 7, 28),
    rolling_windows: Iterable[int] = (7, 28),
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
    model_name: str = "lightgbm_quantile",
    model_factory: ModelFactory | None = None,
    model_params: Mapping[str, object] | None = None,
) -> pd.DataFrame:
    """Fit separate LightGBM quantile models and return policy-ready quantile columns."""
    quantile_values = _validate_quantiles(quantiles)
    frames = build_lightgbm_feature_frames(
        demand=demand,
        cutoff_date=cutoff_date,
        horizon=horizon,
        lag_days=lag_days,
        rolling_windows=rolling_windows,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )

    quantile_predictions = {}
    for quantile in quantile_values:
        model = _build_regressor(
            objective="quantile",
            alpha=quantile,
            model_factory=model_factory,
            model_params=model_params,
        )
        _fit(model, frames.training[frames.feature_columns], frames.training["target"])
        quantile_predictions[quantile] = _predict(model, frames.future[frames.feature_columns])

    monotone_predictions = _monotone_quantile_predictions(quantile_predictions)
    forecast_quantile = 0.50 if 0.50 in monotone_predictions else quantile_values[0]
    output = _forecast_output_frame(
        frames.future,
        forecast_values=monotone_predictions[forecast_quantile],
        model_name=model_name,
        uncertainty_source="lightgbm_quantile",
        group_column=group_column,
        date_column=date_column,
    )
    for quantile in quantile_values:
        output[f"q_{quantile:.2f}"] = monotone_predictions[quantile]
    return output


def build_lightgbm_forecast_set(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    calibration_window_days: int = 28,
    quantiles: Iterable[float] = (0.50, 0.80, 0.90, 0.95),
    conformal_confidence_levels: Iterable[float] = (0.50, 0.80, 0.90, 0.95),
    lag_days: Iterable[int] = (1, 7, 28),
    rolling_windows: Iterable[int] = (7, 28),
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
    model_factory: ModelFactory | None = None,
    model_params: Mapping[str, object] | None = None,
) -> pd.DataFrame:
    """Build LightGBM point, quantile, residual-calibrated, and conformal forecast rows."""
    if calibration_window_days <= 0:
        raise ValueError("calibration_window_days must be positive")
    cutoff = pd.Timestamp(cutoff_date)
    calibration_cutoff = cutoff - pd.Timedelta(days=calibration_window_days)

    target_point = lightgbm_point_forecast(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        lag_days=lag_days,
        rolling_windows=rolling_windows,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
        model_factory=model_factory,
        model_params=model_params,
    )
    target_quantile = lightgbm_quantile_forecast(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        quantiles=quantiles,
        lag_days=lag_days,
        rolling_windows=rolling_windows,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
        model_factory=model_factory,
        model_params=model_params,
    )
    calibration_point = lightgbm_point_forecast(
        demand=demand,
        cutoff_date=calibration_cutoff,
        horizon=calibration_window_days,
        lag_days=lag_days,
        rolling_windows=rolling_windows,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
        model_factory=model_factory,
        model_params=model_params,
    )
    calibrated = calibrate_quantile_forecasts(
        forecasts=target_point,
        calibration_actuals=demand,
        calibration_forecasts=calibration_point,
        quantiles=quantiles,
        group_column=group_column,
        date_column=date_column,
        actual_column=value_column,
    )
    conformal = build_split_conformal_intervals(
        forecasts=target_point,
        calibration_actuals=demand,
        calibration_forecasts=calibration_point,
        confidence_levels=conformal_confidence_levels,
        group_column=group_column,
        date_column=date_column,
        actual_column=value_column,
    )
    return pd.concat([target_point, target_quantile, calibrated, conformal], ignore_index=True)


def _build_origin_feature_base(
    history: pd.DataFrame,
    lag_days: list[int],
    rolling_windows: list[int],
    group_column: str,
    date_column: str,
    value_column: str,
) -> pd.DataFrame:
    base = history.sort_values([group_column, date_column]).reset_index(drop=True).copy()
    grouped = base.groupby(group_column, sort=False)[value_column]
    base["origin_date"] = base[date_column]
    base["current_demand"] = base[value_column].astype(float)
    for lag in lag_days:
        base[f"lag_{lag}"] = grouped.shift(lag).astype(float)
    for window in rolling_windows:
        base[f"rolling_mean_{window}"] = (
            grouped.rolling(window=window, min_periods=1).mean().reset_index(level=0, drop=True)
        )
    base = _add_date_features(base, "origin_date", "origin")
    for column in _identity_columns(base, group_column):
        base[f"{column}_code"] = _encode_categorical(base[column])
    return base


def _build_supervised_training_rows(
    base: pd.DataFrame,
    horizon: int,
    cutoff: pd.Timestamp,
    feature_columns: list[str],
    group_column: str,
    date_column: str,
    value_column: str,
) -> pd.DataFrame:
    training_frames = []
    for forecast_horizon in range(1, horizon + 1):
        frame = base.copy()
        grouped = frame.groupby(group_column, sort=False)
        frame["horizon"] = forecast_horizon
        frame["target"] = grouped[value_column].shift(-forecast_horizon)
        frame["target_date"] = grouped[date_column].shift(-forecast_horizon)
        frame[date_column] = frame["target_date"]
        frame = _add_date_features(frame, "target_date", "target")
        frame = frame[frame["target_date"] <= cutoff]
        training_frames.append(frame)

    training = pd.concat(training_frames, ignore_index=True)
    required = feature_columns + ["target", "target_date"]
    return (
        training.dropna(subset=required)
        .sort_values([group_column, "target_date", "horizon"])
        .reset_index(drop=True)
    )


def _build_future_prediction_rows(
    base: pd.DataFrame,
    cutoff: pd.Timestamp,
    horizon: int,
    feature_columns: list[str],
    group_column: str,
    date_column: str,
) -> pd.DataFrame:
    last_rows = (
        base.sort_values([group_column, date_column])
        .groupby(group_column, as_index=False, sort=False)
        .tail(1)
    )
    rows = []
    for _, origin in last_rows.iterrows():
        for forecast_horizon in range(1, horizon + 1):
            target_date = cutoff + pd.Timedelta(days=forecast_horizon)
            row = origin.to_dict()
            row["horizon"] = forecast_horizon
            row[date_column] = target_date
            row["target_date"] = target_date
            rows.append(row)
    future = pd.DataFrame(rows)
    future = _add_date_features(future, "target_date", "target")
    return (
        future.dropna(subset=feature_columns)
        .sort_values([group_column, date_column])
        .reset_index(drop=True)
    )


def _add_date_features(frame: pd.DataFrame, date_column: str, prefix: str) -> pd.DataFrame:
    output = frame.copy()
    dates = pd.to_datetime(output[date_column])
    output[f"{prefix}_dayofweek"] = dates.dt.dayofweek.astype(float)
    output[f"{prefix}_dayofmonth"] = dates.dt.day.astype(float)
    output[f"{prefix}_month"] = dates.dt.month.astype(float)
    return output


def _feature_columns(
    base: pd.DataFrame,
    lag_days: list[int],
    rolling_windows: list[int],
    group_column: str,
) -> list[str]:
    columns = ["horizon", "current_demand"]
    columns.extend(f"lag_{lag}" for lag in lag_days)
    columns.extend(f"rolling_mean_{window}" for window in rolling_windows)
    columns.extend(
        [
            "origin_dayofweek",
            "origin_dayofmonth",
            "origin_month",
            "target_dayofweek",
            "target_dayofmonth",
            "target_month",
        ]
    )
    columns.extend(f"{column}_code" for column in _identity_columns(base, group_column))
    return columns


def _identity_columns(frame: pd.DataFrame, group_column: str) -> list[str]:
    columns = [column for column in DEFAULT_IDENTITY_COLUMNS if column in frame.columns]
    if group_column not in columns:
        columns.insert(0, group_column)
    return columns


def _encode_categorical(values: pd.Series) -> pd.Series:
    categories = {value: code for code, value in enumerate(sorted(values.astype(str).unique()))}
    return values.astype(str).map(categories).astype(float)


def _build_regressor(
    objective: str,
    alpha: float | None = None,
    model_factory: ModelFactory | None = None,
    model_params: Mapping[str, object] | None = None,
) -> object:
    params = dict(model_params or {})
    params.setdefault("objective", objective)
    if alpha is not None:
        params.setdefault("alpha", float(alpha))
    if model_factory is not None:
        return model_factory(**params)

    try:
        from lightgbm import LGBMRegressor
    except (ImportError, OSError) as exc:
        raise ImportError(
            "LightGBM is an optional forecast dependency. Install it with "
            "`python3 -m pip install 'lightgbm>=4.0'` or `pip install .[forecast]`. "
            "On macOS, the LightGBM wheel may also require the OpenMP runtime `libomp`."
        ) from exc

    params.setdefault("n_estimators", 80)
    params.setdefault("learning_rate", 0.05)
    params.setdefault("num_leaves", 15)
    params.setdefault("min_child_samples", 5)
    params.setdefault("random_state", 42)
    params.setdefault("n_jobs", 1)
    params.setdefault("verbosity", -1)
    return LGBMRegressor(**params)


def _fit(model: object, features: pd.DataFrame, target: pd.Series) -> None:
    model.fit(features, target.astype(float))


def _predict(model: object, features: pd.DataFrame) -> np.ndarray:
    return np.asarray(model.predict(features), dtype=float).clip(min=0.0)


def _forecast_output_frame(
    future: pd.DataFrame,
    forecast_values: np.ndarray,
    model_name: str,
    uncertainty_source: str,
    group_column: str,
    date_column: str,
) -> pd.DataFrame:
    columns = [column for column in _identity_columns(future, group_column) if column in future]
    for required in [group_column, date_column, "horizon"]:
        if required not in columns:
            columns.append(required)
    output = future[columns].copy()
    output["forecast"] = forecast_values
    output["model"] = model_name
    output["forecast_uncertainty_source"] = uncertainty_source
    return output.sort_values([group_column, date_column]).reset_index(drop=True)


def _monotone_quantile_predictions(
    predictions: Mapping[float, np.ndarray],
) -> dict[float, np.ndarray]:
    quantiles = sorted(predictions)
    matrix = np.vstack([predictions[quantile] for quantile in quantiles]).T
    matrix = np.maximum.accumulate(matrix, axis=1)
    return {quantile: matrix[:, index] for index, quantile in enumerate(quantiles)}


def _validate_quantiles(quantiles: Iterable[float]) -> list[float]:
    values = sorted(float(quantile) for quantile in quantiles)
    if not values:
        raise ValueError("quantiles must not be empty")
    for quantile in values:
        if quantile <= 0 or quantile >= 1:
            raise ValueError("quantiles must be between 0 and 1")
    return values


def _validate_positive_ints(values: Iterable[int], field_name: str) -> list[int]:
    output = [int(value) for value in values]
    if not output:
        raise ValueError(f"{field_name} must not be empty")
    for value in output:
        if value <= 0:
            raise ValueError(f"{field_name} values must be positive")
    return sorted(set(output))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LightGBM point and quantile forecast utilities.")
    parser.add_argument(
        "--check-dependency",
        action="store_true",
        help="Verify that the optional lightgbm package can be imported.",
    )
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    if args.check_dependency:
        try:
            _build_regressor(objective="regression")
        except ImportError as exc:
            raise SystemExit(str(exc)) from exc
        print("lightgbm dependency is available")


if __name__ == "__main__":
    main()
