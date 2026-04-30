from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

DEFAULT_IDENTITY_COLUMNS = ["id", "item_id", "store_id", "dept_id", "cat_id", "state_id"]


def validate_forecast_inputs(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    group_column: str,
    date_column: str,
    value_column: str,
) -> pd.Timestamp:
    """Validate shared forecast inputs and return a normalized cutoff timestamp."""
    missing = {group_column, date_column, value_column} - set(demand.columns)
    if missing:
        raise ValueError(f"demand is missing required columns: {sorted(missing)}")
    if horizon <= 0:
        raise ValueError("horizon must be positive")

    cutoff = pd.Timestamp(cutoff_date)
    if pd.to_datetime(demand[date_column]).le(cutoff).sum() == 0:
        raise ValueError("cutoff_date leaves no observed history")
    return cutoff


def observed_history(
    demand: pd.DataFrame,
    cutoff_date: pd.Timestamp,
    group_column: str,
    date_column: str,
) -> pd.DataFrame:
    """Return observed rows up to and including cutoff date."""
    history = demand.copy()
    history[date_column] = pd.to_datetime(history[date_column])
    history = history[history[date_column] <= cutoff_date]
    if history.empty:
        raise ValueError("forecast history is empty")
    return history.sort_values([group_column, date_column]).reset_index(drop=True)


def future_skeleton(
    history: pd.DataFrame,
    cutoff_date: pd.Timestamp,
    horizon: int,
    group_column: str = "id",
    date_column: str = "date",
    identity_columns: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Create one future row per group and horizon while preserving static identity columns."""
    columns = list(identity_columns or DEFAULT_IDENTITY_COLUMNS)
    columns = [column for column in columns if column in history.columns]
    if group_column not in columns:
        columns.insert(0, group_column)

    identity = (
        history.sort_values([group_column, date_column])
        .groupby(group_column, as_index=False, sort=False)
        .tail(1)[columns]
        .sort_values(group_column)
        .reset_index(drop=True)
    )

    future_dates = pd.date_range(cutoff_date + pd.Timedelta(days=1), periods=horizon, freq="D")
    rows = []
    for _, identity_row in identity.iterrows():
        base = identity_row.to_dict()
        for offset, forecast_date in enumerate(future_dates, start=1):
            rows.append({**base, date_column: forecast_date, "horizon": offset})

    return pd.DataFrame(rows)


def attach_model_name(forecast: pd.DataFrame, model_name: str) -> pd.DataFrame:
    """Return a forecast frame with a stable model name column."""
    output = forecast.copy()
    output["model"] = model_name
    sort_columns = [column for column in ["id", "date"] if column in output.columns]
    return output.sort_values(sort_columns).reset_index(drop=True)
