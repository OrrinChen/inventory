"""Schema definitions for generated synthetic fulfillment networks."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Sku:
    """Synthetic SKU attributes."""

    sku_id: str
    volume: float
    holding_cost: float
    stockout_penalty: float
    demand_weight: float
    long_tail: bool


@dataclass(frozen=True)
class FulfillmentCenter:
    """Central fulfillment center capacity."""

    fc_id: str
    daily_supply_capacity: float


@dataclass(frozen=True)
class Warehouse:
    """Regional warehouse storage capacity."""

    warehouse_id: str
    storage_capacity: float


@dataclass(frozen=True)
class Region:
    """Synthetic demand region attributes."""

    region_id: str
    demand_multiplier: float


@dataclass(frozen=True)
class WarehouseRegion:
    """Warehouse-to-region fulfillment arc and SLA attributes."""

    warehouse_id: str
    region_id: str
    eligible: int
    fulfillment_cost: float
    sla_penalty: float


@dataclass(frozen=True)
class ReplenishmentLane:
    """Planned replenishment lane from a central FC to a regional warehouse."""

    fc_id: str
    warehouse_id: str
    day: int
    replenishment_cost: float
    daily_replenishment_capacity: float


@dataclass(frozen=True)
class SyntheticNetwork:
    """Generated two-echelon network tables."""

    skus: list[Sku]
    fcs: list[FulfillmentCenter]
    warehouses: list[Warehouse]
    regions: list[Region]
    warehouse_regions: list[WarehouseRegion]
    replenishment_lanes: list[ReplenishmentLane]

    def to_table_rows(self) -> dict[str, list[dict[str, Any]]]:
        """Return stable row dictionaries keyed by output table name."""
        return {
            "skus": [asdict(row) for row in self.skus],
            "fcs": [asdict(row) for row in self.fcs],
            "warehouses": [asdict(row) for row in self.warehouses],
            "regions": [asdict(row) for row in self.regions],
            "warehouse_regions": [asdict(row) for row in self.warehouse_regions],
            "replenishment_lanes": [asdict(row) for row in self.replenishment_lanes],
        }
