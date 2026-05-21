"""Shared helpers for heuristic inventory policies."""

from __future__ import annotations

from collections import defaultdict

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.schema import PlacementRow, PolicyPlan, ReplenishmentRow


def build_plan_from_targets(
    policy_name: str,
    network: SyntheticNetwork,
    targets: dict[tuple[str, str], float],
) -> PolicyPlan:
    """Build a capacity-feasible heuristic plan from SKU-warehouse target quantities."""
    projected_targets = _project_to_warehouse_capacity(network, targets)
    placement_rows = [
        PlacementRow(
            policy_name=policy_name,
            sku_id=sku_id,
            warehouse_id=warehouse_id,
            quantity=round(max(quantity, 0.0), 4),
        )
        for (sku_id, warehouse_id), quantity in sorted(projected_targets.items())
        if quantity > 0
    ]
    replenishment_rows = _replenishment_rows(policy_name, network, placement_rows)
    return PolicyPlan(
        policy_name=policy_name,
        placement_rows=placement_rows,
        replenishment_rows=replenishment_rows,
    )


def train_scenario_demand_by_sku_warehouse(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
) -> dict[tuple[str, str], list[float]]:
    """Aggregate train scenario demand to SKU-warehouse totals using cheapest eligible arcs."""
    region_to_warehouse = cheapest_eligible_warehouse_by_region(network)
    totals: dict[tuple[str, str, str], float] = defaultdict(float)
    for row in scenarios.demand_rows:
        if row.set_name != "train":
            continue
        warehouse_id = region_to_warehouse[row.region_id]
        totals[(row.scenario_id, row.sku_id, warehouse_id)] += row.demand

    scenario_ids = [header.scenario_id for header in scenarios.train_scenarios]
    sku_ids = sorted({row.sku_id for row in scenarios.demand_rows})
    warehouse_ids = [warehouse.warehouse_id for warehouse in network.warehouses]
    demand_by_pair: dict[tuple[str, str], list[float]] = {}
    for sku_id in sku_ids:
        for warehouse_id in warehouse_ids:
            demand_by_pair[(sku_id, warehouse_id)] = [
                totals.get((scenario_id, sku_id, warehouse_id), 0.0) for scenario_id in scenario_ids
            ]
    return demand_by_pair


def cheapest_eligible_warehouse_by_region(network: SyntheticNetwork) -> dict[str, str]:
    """Assign each region to its cheapest eligible warehouse."""
    candidates: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for row in network.warehouse_regions:
        if row.eligible:
            candidates[row.region_id].append(
                (row.fulfillment_cost + row.sla_penalty, row.warehouse_id)
            )

    assignments: dict[str, str] = {}
    for region in network.regions:
        region_candidates = sorted(candidates.get(region.region_id, []))
        if not region_candidates:
            raise ValueError(f"region has no eligible warehouse: {region.region_id}")
        assignments[region.region_id] = region_candidates[0][1]
    return assignments


def quantile(values: list[float], probability: float) -> float:
    """Nearest-rank quantile with deterministic behavior and bounded probability."""
    if not values:
        return 0.0
    bounded = min(max(probability, 0.0), 1.0)
    sorted_values = sorted(values)
    index = round((len(sorted_values) - 1) * bounded)
    return sorted_values[index]


def sku_cost_lookup(network: SyntheticNetwork) -> dict[str, tuple[float, float]]:
    """Return SKU holding and stockout costs keyed by SKU id."""
    return {sku.sku_id: (sku.holding_cost, sku.stockout_penalty) for sku in network.skus}


def _project_to_warehouse_capacity(
    network: SyntheticNetwork,
    targets: dict[tuple[str, str], float],
) -> dict[tuple[str, str], float]:
    sku_volume = {sku.sku_id: sku.volume for sku in network.skus}
    capacity = {
        warehouse.warehouse_id: warehouse.storage_capacity for warehouse in network.warehouses
    }
    used: dict[str, float] = defaultdict(float)
    for (sku_id, warehouse_id), quantity in targets.items():
        used[warehouse_id] += max(quantity, 0.0) * sku_volume[sku_id]

    projected: dict[tuple[str, str], float] = {}
    for (sku_id, warehouse_id), quantity in targets.items():
        positive_quantity = max(quantity, 0.0)
        warehouse_used = used[warehouse_id]
        if warehouse_used <= capacity[warehouse_id] or warehouse_used == 0:
            projected[(sku_id, warehouse_id)] = positive_quantity
            continue
        scale = capacity[warehouse_id] / warehouse_used
        projected[(sku_id, warehouse_id)] = positive_quantity * scale
    return projected


def _replenishment_rows(
    policy_name: str,
    network: SyntheticNetwork,
    placement_rows: list[PlacementRow],
) -> list[ReplenishmentRow]:
    cheapest_lane: dict[tuple[str, int], str] = {}
    for lane in sorted(network.replenishment_lanes, key=lambda row: row.replenishment_cost):
        cheapest_lane.setdefault((lane.warehouse_id, lane.day), lane.fc_id)

    horizon_days = max(lane.day for lane in network.replenishment_lanes)
    rows: list[ReplenishmentRow] = []
    for placement in placement_rows:
        daily_quantity = placement.quantity / horizon_days
        for day in range(1, horizon_days + 1):
            rows.append(
                ReplenishmentRow(
                    policy_name=policy_name,
                    sku_id=placement.sku_id,
                    fc_id=cheapest_lane[(placement.warehouse_id, day)],
                    warehouse_id=placement.warehouse_id,
                    day=day,
                    quantity=round(daily_quantity, 4),
                )
            )
    return rows
