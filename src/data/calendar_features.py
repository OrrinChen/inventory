from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

REQUIRED_CALENDAR_COLUMNS = {"d", "date", "wm_yr_wk"}


def prepare_calendar_features(calendar: pd.DataFrame) -> pd.DataFrame:
    """Return calendar features that are known for the current demand date."""
    missing = REQUIRED_CALENDAR_COLUMNS - set(calendar.columns)
    if missing:
        raise ValueError(f"calendar is missing required columns: {sorted(missing)}")

    features = calendar.copy()
    features["date"] = pd.to_datetime(features["date"])

    for column in ["event_name_1", "event_type_1", "event_name_2", "event_type_2"]:
        if column not in features.columns:
            features[column] = pd.NA

    event_columns = [column for column in ["event_name_1", "event_name_2"] if column in features]
    features["is_event_day"] = features[event_columns].notna().any(axis=1).astype(object)

    return features


def known_calendar_columns(calendar: pd.DataFrame) -> list[str]:
    """List calendar columns that are safe to join by current date."""
    excluded = {"weekday"}
    return [column for column in calendar.columns if column not in excluded]


def calendar_day_columns(columns: Iterable[str]) -> list[str]:
    """Return M5 demand day columns sorted by day number."""
    day_columns = [column for column in columns if column.startswith("d_")]
    return sorted(day_columns, key=lambda column: int(column.split("_", 1)[1]))
