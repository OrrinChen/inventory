"""Transforms from M5 item-store sales into SKU-region demand rows."""

from __future__ import annotations

from dataclasses import dataclass

from inventoryflowopt.data.m5_loader import M5DailySale


@dataclass(frozen=True)
class DemandObservation:
    """One SKU-region-day demand observation used by the scenario sampler."""

    sku_id: str
    region_id: str
    day_index: int
    demand: float
    source_item_id: str
    source_store_id: str


def transform_sales_to_demand(
    rows: list[M5DailySale],
    *,
    max_skus: int | None = None,
    max_regions: int | None = None,
) -> list[DemandObservation]:
    """Map M5 item-store-day rows to synthetic SKU-region-day demand observations."""
    item_ids = _limit(sorted({row.item_id for row in rows}), max_skus)
    store_ids = _limit(sorted({row.store_id for row in rows}), max_regions)
    item_to_sku = {item_id: f"SKU_{index + 1:04d}" for index, item_id in enumerate(item_ids)}
    store_to_region = {store_id: f"R_{index + 1:02d}" for index, store_id in enumerate(store_ids)}

    aggregated: dict[tuple[str, str, int], float] = {}
    source_lookup: dict[tuple[str, str, int], tuple[str, str]] = {}
    for row in rows:
        if row.item_id not in item_to_sku or row.store_id not in store_to_region:
            continue
        key = (item_to_sku[row.item_id], store_to_region[row.store_id], row.day_index)
        aggregated[key] = aggregated.get(key, 0.0) + row.demand
        source_lookup[key] = (row.item_id, row.store_id)

    observations: list[DemandObservation] = []
    for sku_id, region_id, day_index in sorted(aggregated):
        source_item_id, source_store_id = source_lookup[(sku_id, region_id, day_index)]
        observations.append(
            DemandObservation(
                sku_id=sku_id,
                region_id=region_id,
                day_index=day_index,
                demand=round(aggregated[(sku_id, region_id, day_index)], 4),
                source_item_id=source_item_id,
                source_store_id=source_store_id,
            )
        )
    return observations


def _limit(values: list[str], limit: int | None) -> list[str]:
    return values if limit is None else values[:limit]
