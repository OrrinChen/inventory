from __future__ import annotations

import argparse
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml


@dataclass(frozen=True)
class RollingSplitConfig:
    """Rolling split lengths in calendar days."""

    train_days: int
    validation_days: int
    test_days: int
    step_days: int
    date_column: str = "date"


@dataclass(frozen=True)
class SplitWindow:
    """One train / validation / test window."""

    train_start: pd.Timestamp
    train_end: pd.Timestamp
    validation_start: pd.Timestamp
    validation_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def make_rolling_splits(
    dates_or_frame: pd.DataFrame | Sequence[pd.Timestamp] | Iterable[pd.Timestamp],
    config: RollingSplitConfig,
) -> list[SplitWindow]:
    """Create deterministic non-overlapping rolling train / validation / test windows."""
    dates = _extract_dates(dates_or_frame, config.date_column)
    if dates.empty:
        return []

    _validate_config(config)
    unique_dates = (
        pd.Series(pd.to_datetime(dates).dropna().unique()).sort_values().reset_index(drop=True)
    )
    total_days = config.train_days + config.validation_days + config.test_days
    windows: list[SplitWindow] = []
    start = 0

    while start + total_days <= len(unique_dates):
        train_start_idx = start
        train_end_idx = start + config.train_days - 1
        validation_start_idx = train_end_idx + 1
        validation_end_idx = validation_start_idx + config.validation_days - 1
        test_start_idx = validation_end_idx + 1
        test_end_idx = test_start_idx + config.test_days - 1

        windows.append(
            SplitWindow(
                train_start=pd.Timestamp(unique_dates.iloc[train_start_idx]),
                train_end=pd.Timestamp(unique_dates.iloc[train_end_idx]),
                validation_start=pd.Timestamp(unique_dates.iloc[validation_start_idx]),
                validation_end=pd.Timestamp(unique_dates.iloc[validation_end_idx]),
                test_start=pd.Timestamp(unique_dates.iloc[test_start_idx]),
                test_end=pd.Timestamp(unique_dates.iloc[test_end_idx]),
            )
        )
        start += config.step_days

    return windows


def assign_split_labels(
    frame: pd.DataFrame,
    window: SplitWindow,
    date_column: str = "date",
) -> pd.DataFrame:
    """Return a copy with split labels for one rolling window."""
    if date_column not in frame.columns:
        raise ValueError(f"frame is missing date column: {date_column}")

    output = frame.copy()
    dates = pd.to_datetime(output[date_column])
    output["split"] = pd.NA
    output.loc[(dates >= window.train_start) & (dates <= window.train_end), "split"] = "train"
    output.loc[
        (dates >= window.validation_start) & (dates <= window.validation_end),
        "split",
    ] = "validation"
    output.loc[(dates >= window.test_start) & (dates <= window.test_end), "split"] = "test"
    return output


def config_from_yaml(path: Path) -> RollingSplitConfig:
    """Load rolling split config from the O1 data subset YAML."""
    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    rolling = config["forecast"]["rolling_split"]
    return RollingSplitConfig(
        train_days=int(rolling["train_days"]),
        validation_days=int(rolling["validation_days"]),
        test_days=int(rolling["test_days"]),
        step_days=int(rolling["step_days"]),
    )


def _extract_dates(
    dates_or_frame: pd.DataFrame | Sequence[pd.Timestamp] | Iterable[pd.Timestamp],
    date_column: str,
) -> pd.Series:
    if isinstance(dates_or_frame, pd.DataFrame):
        if date_column not in dates_or_frame.columns:
            raise ValueError(f"frame is missing date column: {date_column}")
        return pd.Series(dates_or_frame[date_column])
    return pd.Series(list(dates_or_frame))


def _validate_config(config: RollingSplitConfig) -> None:
    for field_name in ["train_days", "validation_days", "test_days", "step_days"]:
        value = getattr(config, field_name)
        if value <= 0:
            raise ValueError(f"{field_name} must be positive")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Preview rolling train/validation/test splits.")
    parser.add_argument("--config", type=Path, default=Path("configs/data_subset.yaml"))
    parser.add_argument("--start-date", default="2011-01-29")
    parser.add_argument("--days", type=int, default=1200)
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    config = config_from_yaml(args.config)
    dates = pd.date_range(args.start_date, periods=args.days, freq="D")
    windows = make_rolling_splits(dates, config)
    for index, window in enumerate(windows[:5], start=1):
        print(f"{index}: {window}")


if __name__ == "__main__":
    main()
