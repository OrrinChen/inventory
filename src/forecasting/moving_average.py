from __future__ import annotations

import argparse

import pandas as pd

from src.forecasting.common import (
    attach_model_name,
    future_skeleton,
    observed_history,
    validate_forecast_inputs,
)


def moving_average_forecast(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    window: int = 7,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Repeat the lagged rolling average of the last `window` observations."""
    if window <= 0:
        raise ValueError("window must be positive")

    cutoff = validate_forecast_inputs(
        demand, cutoff_date, horizon, group_column, date_column, value_column
    )
    history = observed_history(demand, cutoff, group_column, date_column)
    future = future_skeleton(history, cutoff, horizon, group_column, date_column)

    averages = history.groupby(group_column, sort=False)[value_column].apply(
        lambda values: float(values.tail(window).mean())
    )
    future["forecast"] = future[group_column].map(averages).astype(float)
    return attach_model_name(future, f"moving_average_{window}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Moving-average demand forecast baseline.")
    parser.add_argument("--window", type=int, default=7)
    return parser


def main() -> None:
    _build_parser().parse_args()


if __name__ == "__main__":
    main()
