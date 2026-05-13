"""Synthetic two-echelon fulfillment network generation."""

from __future__ import annotations

import csv
import random
from pathlib import Path
from typing import Any

from inventoryflowopt.config import InventoryFlowOptConfig
from inventoryflowopt.network.schema import (
    FulfillmentCenter,
    Region,
    ReplenishmentLane,
    Sku,
    SyntheticNetwork,
    Warehouse,
    WarehouseRegion,
)

TABLE_ORDER = (
    "skus",
    "fcs",
    "warehouses",
    "regions",
    "warehouse_regions",
    "replenishment_lanes",
)


def generate_network(config: InventoryFlowOptConfig) -> SyntheticNetwork:
    """Generate a deterministic synthetic fulfillment network from config."""
    rng = random.Random(config.experiment.seed)
    skus = _generate_skus(config, rng)
    fcs = _generate_fcs(config, rng)
    warehouses = _generate_warehouses(config, rng)
    regions = _generate_regions(config)
    warehouse_regions = _generate_warehouse_regions(config, rng)
    replenishment_lanes = _generate_replenishment_lanes(config, warehouses, rng)
    return SyntheticNetwork(
        skus=skus,
        fcs=fcs,
        warehouses=warehouses,
        regions=regions,
        warehouse_regions=warehouse_regions,
        replenishment_lanes=replenishment_lanes,
    )


def write_network_tables(network: SyntheticNetwork, output_dir: str | Path) -> list[Path]:
    """Write generated network tables as CSV files and return paths written."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)

    rows_by_table = network.to_table_rows()
    written: list[Path] = []
    for table_name in TABLE_ORDER:
        path = target / f"{table_name}.csv"
        _write_csv(path, rows_by_table[table_name])
        written.append(path)
    return written


def network_summary(network: SyntheticNetwork, output_dir: str | Path) -> dict[str, Any]:
    """Return a stable generation summary for CLI output."""
    rows_by_table = network.to_table_rows()
    return {
        "output_dir": str(output_dir),
        "tables_written": len(TABLE_ORDER),
        "row_counts": {table_name: len(rows_by_table[table_name]) for table_name in TABLE_ORDER},
    }


def _generate_skus(config: InventoryFlowOptConfig, rng: random.Random) -> list[Sku]:
    long_tail_count = round(config.network.num_skus * config.stress.long_tail_sku_ratio)
    long_tail_start = config.network.num_skus - long_tail_count
    skus: list[Sku] = []
    for index in range(config.network.num_skus):
        is_long_tail = index >= long_tail_start
        demand_weight = rng.uniform(0.15, 0.45) if is_long_tail else rng.uniform(0.8, 1.4)
        volume = rng.uniform(0.2, 3.0)
        holding_cost = volume * rng.uniform(0.05, 0.25)
        stockout_penalty = rng.uniform(3.0, 18.0) * config.stress.stockout_penalty_scale
        skus.append(
            Sku(
                sku_id=f"SKU_{index + 1:04d}",
                volume=_round(volume),
                holding_cost=_round(holding_cost),
                stockout_penalty=_round(stockout_penalty),
                demand_weight=_round(demand_weight),
                long_tail=is_long_tail,
            )
        )
    return skus


def _generate_fcs(config: InventoryFlowOptConfig, rng: random.Random) -> list[FulfillmentCenter]:
    base_supply = (
        config.network.num_skus
        * config.network.num_regions
        * config.stress.demand_scale
        / config.network.num_fcs
    )
    return [
        FulfillmentCenter(
            fc_id=f"FC_{index + 1:02d}",
            daily_supply_capacity=_round(base_supply * rng.uniform(1.1, 1.6)),
        )
        for index in range(config.network.num_fcs)
    ]


def _generate_warehouses(config: InventoryFlowOptConfig, rng: random.Random) -> list[Warehouse]:
    base_capacity = (
        config.network.num_skus
        * config.network.horizon_days
        * config.stress.demand_scale
        / config.network.num_warehouses
    )
    capacity_multiplier = max(config.stress.capacity_tightness, 0.05)
    return [
        Warehouse(
            warehouse_id=f"W_{index + 1:02d}",
            storage_capacity=_round(base_capacity * capacity_multiplier * rng.uniform(1.0, 1.8)),
        )
        for index in range(config.network.num_warehouses)
    ]


def _generate_regions(config: InventoryFlowOptConfig) -> list[Region]:
    regions: list[Region] = []
    for index in range(config.network.num_regions):
        skew_position = 1 - (index / max(config.network.num_regions - 1, 1))
        multiplier = config.stress.demand_scale * (1 + config.stress.regional_skew * skew_position)
        regions.append(Region(region_id=f"R_{index + 1:02d}", demand_multiplier=_round(multiplier)))
    return regions


def _generate_warehouse_regions(
    config: InventoryFlowOptConfig, rng: random.Random
) -> list[WarehouseRegion]:
    rows: list[WarehouseRegion] = []
    warehouse_ids = [f"W_{index + 1:02d}" for index in range(config.network.num_warehouses)]
    eligible_count = max(
        1,
        min(
            config.network.num_warehouses,
            round(config.network.num_warehouses / max(config.stress.sla_tightness, 0.1)),
        ),
    )

    for region_index in range(config.network.num_regions):
        region_id = f"R_{region_index + 1:02d}"
        distances = {warehouse_id: rng.uniform(1.0, 10.0) for warehouse_id in warehouse_ids}
        eligible_warehouses = set(
            sorted(warehouse_ids, key=lambda warehouse_id: distances[warehouse_id])[:eligible_count]
        )
        for warehouse_id in warehouse_ids:
            distance = distances[warehouse_id]
            eligible = int(warehouse_id in eligible_warehouses)
            fulfillment_cost = distance * rng.uniform(0.8, 1.3)
            sla_penalty = 0.0 if eligible else distance * config.stress.sla_tightness
            rows.append(
                WarehouseRegion(
                    warehouse_id=warehouse_id,
                    region_id=region_id,
                    eligible=eligible,
                    fulfillment_cost=_round(fulfillment_cost),
                    sla_penalty=_round(sla_penalty),
                )
            )
    return rows


def _generate_replenishment_lanes(
    config: InventoryFlowOptConfig,
    warehouses: list[Warehouse],
    rng: random.Random,
) -> list[ReplenishmentLane]:
    lanes: list[ReplenishmentLane] = []
    for fc_index in range(config.network.num_fcs):
        fc_id = f"FC_{fc_index + 1:02d}"
        for warehouse in warehouses:
            for day in range(1, config.network.horizon_days + 1):
                lanes.append(
                    ReplenishmentLane(
                        fc_id=fc_id,
                        warehouse_id=warehouse.warehouse_id,
                        day=day,
                        replenishment_cost=_round(rng.uniform(0.2, 2.0)),
                        daily_replenishment_capacity=_round(
                            warehouse.storage_capacity * rng.uniform(0.15, 0.4)
                        ),
                    )
                )
    return lanes


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty table: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _round(value: float) -> float:
    return round(float(value), 4)
