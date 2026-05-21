"""Train/OOS split helpers for demand scenario sampling."""

from __future__ import annotations

from dataclasses import dataclass

from inventoryflowopt.data.demand_transform import DemandObservation


@dataclass(frozen=True)
class ScenarioSplit:
    """Non-overlapping source-day windows for train and OOS scenario sampling."""

    min_day: int
    max_day: int
    train_start_day: int
    train_end_day: int
    oos_start_day: int
    oos_end_day: int
    horizon_days: int


def build_scenario_split(
    observations: list[DemandObservation],
    *,
    horizon_days: int,
    train_fraction: float = 0.67,
) -> ScenarioSplit:
    """Build a simple chronological split with non-overlapping train/OOS windows."""
    if not observations:
        raise ValueError("cannot split empty demand observations")
    min_day = min(row.day_index for row in observations)
    max_day = max(row.day_index for row in observations)
    day_count = max_day - min_day + 1
    if day_count < horizon_days * 2:
        raise ValueError("need at least two full horizons for train/OOS scenario split")

    train_end_day = min_day + int(day_count * train_fraction) - 1
    train_end_day = max(train_end_day, min_day + horizon_days - 1)
    train_end_day = min(train_end_day, max_day - horizon_days)
    oos_start_day = train_end_day + 1
    return ScenarioSplit(
        min_day=min_day,
        max_day=max_day,
        train_start_day=min_day,
        train_end_day=train_end_day,
        oos_start_day=oos_start_day,
        oos_end_day=max_day,
        horizon_days=horizon_days,
    )
