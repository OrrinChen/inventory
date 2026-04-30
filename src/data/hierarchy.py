from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DataSubsetConfig:
    """Config for selecting a deterministic M5 subset."""

    items: Sequence[str] | None = None
    departments: Sequence[str] | None = None
    categories: Sequence[str] | None = None
    stores: Sequence[str] | None = None
    states: Sequence[str] | None = None
    max_items: int | None = None


def filter_sales_subset(sales: pd.DataFrame, subset: DataSubsetConfig | None) -> pd.DataFrame:
    """Filter wide M5 sales rows to the configured subset."""
    if subset is None:
        return sales.copy()

    filtered = sales.copy()
    filters = {
        "item_id": subset.items,
        "dept_id": subset.departments,
        "cat_id": subset.categories,
        "store_id": subset.stores,
        "state_id": subset.states,
    }

    for column, allowed_values in filters.items():
        if allowed_values is not None:
            if column not in filtered.columns:
                raise ValueError(f"sales is missing required subset column: {column}")
            filtered = filtered[filtered[column].isin(list(allowed_values))]

    if subset.max_items is not None:
        selected_items = sorted(filtered["item_id"].drop_duplicates())[: subset.max_items]
        filtered = filtered[filtered["item_id"].isin(selected_items)]

    return filtered.reset_index(drop=True)


def aggregate_demand(demand: pd.DataFrame, group_by: Iterable[str]) -> pd.DataFrame:
    """Aggregate demand by hierarchy columns and day."""
    group_columns: list[str] = list(group_by)
    required = set(group_columns + ["date", "d", "demand"])
    missing = required - set(demand.columns)
    if missing:
        raise ValueError(f"demand is missing required columns: {sorted(missing)}")

    return (
        demand.groupby(group_columns + ["date", "d"], as_index=False, dropna=False)["demand"]
        .sum()
        .sort_values(group_columns + ["date"])
        .reset_index(drop=True)
    )
