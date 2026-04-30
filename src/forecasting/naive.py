from __future__ import annotations

import argparse

import pandas as pd

from src.forecasting.common import (
    attach_model_name,
    future_skeleton,
    observed_history,
    validate_forecast_inputs,
)


def naive_forecast(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Repeat the last observed demand value for every future horizon."""
    cutoff = validate_forecast_inputs(
        demand, cutoff_date, horizon, group_column, date_column, value_column
    )
    history = observed_history(demand, cutoff, group_column, date_column)
    future = future_skeleton(history, cutoff, horizon, group_column, date_column)

    last_values = (
        history.groupby(group_column, sort=False)
        .tail(1)
        .set_index(group_column)[value_column]
        .astype(float)
    )
    future["forecast"] = future[group_column].map(last_values).astype(float)
    return attach_model_name(future, "naive")


def _build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(description="Naive demand forecast baseline.")


def main() -> None:
    _build_parser().parse_args()


if __name__ == "__main__":
    main()
