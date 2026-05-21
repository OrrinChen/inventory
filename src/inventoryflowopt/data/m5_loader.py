"""M5-style wide sales loading utilities."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class M5DailySale:
    """One item-store-day demand observation from an M5 wide sales file."""

    item_id: str
    store_id: str
    state_id: str
    day_index: int
    demand: float


def load_m5_sales_wide(
    path: str | Path,
    *,
    max_items: int | None = None,
    max_stores: int | None = None,
) -> list[M5DailySale]:
    """Load an M5-style sales file with `d_<n>` daily demand columns.

    The real M5 files are not distributed with this project. This function also supports tiny
    fixture CSVs with the same key columns for public tests and demos.
    """
    source = Path(path)
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"empty sales file: {source}")
        day_columns = _day_columns(reader.fieldnames)
        if not day_columns:
            raise ValueError(f"sales file has no d_<n> columns: {source}")

        rows: list[M5DailySale] = []
        selected_items: set[str] = set()
        selected_stores: set[str] = set()
        for raw in reader:
            item_id = str(raw["item_id"])
            store_id = str(raw["store_id"])
            if (
                max_items is not None
                and item_id not in selected_items
                and len(selected_items) >= max_items
            ):
                continue
            if (
                max_stores is not None
                and store_id not in selected_stores
                and len(selected_stores) >= max_stores
            ):
                continue

            selected_items.add(item_id)
            selected_stores.add(store_id)
            state_id = str(raw.get("state_id", ""))
            for column in day_columns:
                demand = float(raw[column])
                if demand < 0:
                    raise ValueError(f"negative demand in {source}: {item_id}/{store_id}/{column}")
                rows.append(
                    M5DailySale(
                        item_id=item_id,
                        store_id=store_id,
                        state_id=state_id,
                        day_index=_day_index(column),
                        demand=demand,
                    )
                )
    return rows


def _day_columns(fieldnames: list[str]) -> list[str]:
    return sorted((name for name in fieldnames if re.fullmatch(r"d_\d+", name)), key=_day_index)


def _day_index(column: str) -> int:
    return int(column.split("_", 1)[1])
