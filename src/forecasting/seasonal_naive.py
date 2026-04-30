from __future__ import annotations

import argparse

import pandas as pd

from src.forecasting.common import (
    attach_model_name,
    future_skeleton,
    observed_history,
    validate_forecast_inputs,
)


def seasonal_naive_forecast(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    seasonal_period: int = 7,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Use the same-season lag value, recursively repeating forecasts beyond one season."""
    if seasonal_period <= 0:
        raise ValueError("seasonal_period must be positive")

    cutoff = validate_forecast_inputs(
        demand, cutoff_date, horizon, group_column, date_column, value_column
    )
    history = observed_history(demand, cutoff, group_column, date_column)
    future = future_skeleton(history, cutoff, horizon, group_column, date_column)

    forecasts = []
    for group_id, group_history in history.groupby(group_column, sort=False):
        value_by_date = {
            pd.Timestamp(row[date_column]): float(row[value_column])
            for _, row in group_history.iterrows()
        }
        last_observed = float(group_history.iloc[-1][value_column])
        group_future = future[future[group_column] == group_id].sort_values("horizon")

        predicted_by_date: dict[pd.Timestamp, float] = {}
        for _, future_row in group_future.iterrows():
            forecast_date = pd.Timestamp(future_row[date_column])
            source_date = forecast_date - pd.Timedelta(days=seasonal_period)
            prediction = value_by_date.get(
                source_date,
                predicted_by_date.get(source_date, last_observed),
            )
            predicted_by_date[forecast_date] = prediction
            forecasts.append((group_id, forecast_date, prediction))

    forecast_values = pd.DataFrame(forecasts, columns=[group_column, date_column, "forecast"])
    output = future.merge(forecast_values, on=[group_column, date_column], how="left")
    return attach_model_name(output, f"seasonal_naive_{seasonal_period}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Seasonal naive demand forecast baseline.")
    parser.add_argument("--seasonal-period", type=int, default=7)
    return parser


def main() -> None:
    _build_parser().parse_args()


if __name__ == "__main__":
    main()
