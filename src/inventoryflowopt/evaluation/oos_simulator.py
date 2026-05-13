"""Out-of-sample evaluation for non-solver heuristic plans."""

from __future__ import annotations

from collections import defaultdict

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.evaluation.metrics import OosMetrics
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.heuristics import cheapest_eligible_warehouse_by_region
from inventoryflowopt.policies.schema import PolicyPlan


def evaluate_policy_oos(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    plan: PolicyPlan,
) -> OosMetrics:
    """Evaluate a static placement plan on held-out OOS scenario paths."""
    region_to_warehouse = cheapest_eligible_warehouse_by_region(network)
    sku_cost = {sku.sku_id: (sku.holding_cost, sku.stockout_penalty) for sku in network.skus}
    initial_inventory = {
        (row.sku_id, row.warehouse_id): row.quantity for row in plan.placement_rows
    }
    replenishment = defaultdict(float)
    for row in plan.replenishment_rows:
        replenishment[(row.sku_id, row.warehouse_id, row.day)] += row.quantity

    total_demand = 0.0
    fulfilled_units = 0.0
    shortage_units = 0.0
    holding_cost = 0.0
    stockout_cost = 0.0
    scenario_ids = [header.scenario_id for header in scenarios.oos_scenarios]

    for scenario_id in scenario_ids:
        inventory = defaultdict(float, initial_inventory)
        rows_by_period = _oos_rows_by_period(scenarios, scenario_id)
        for period in sorted(rows_by_period):
            for (sku_id, warehouse_id, day), quantity in replenishment.items():
                if day == period:
                    inventory[(sku_id, warehouse_id)] += quantity
            for row in rows_by_period[period]:
                warehouse_id = region_to_warehouse[row.region_id]
                key = (row.sku_id, warehouse_id)
                demand = row.demand
                fulfilled = min(inventory[key], demand)
                shortage = demand - fulfilled
                inventory[key] -= fulfilled
                total_demand += demand
                fulfilled_units += fulfilled
                shortage_units += shortage
                _holding_unit_cost, stockout_unit_cost = sku_cost[row.sku_id]
                stockout_cost += shortage * stockout_unit_cost
        holding_cost += sum(
            quantity * sku_cost[sku_id][0]
            for (sku_id, _warehouse_id), quantity in inventory.items()
        )

    fill_rate = 1.0 if total_demand == 0 else fulfilled_units / total_demand
    return OosMetrics(
        policy_name=plan.policy_name,
        oos_scenarios=len(scenario_ids),
        total_demand=round(total_demand, 4),
        fulfilled_units=round(fulfilled_units, 4),
        shortage_units=round(shortage_units, 4),
        fill_rate=round(fill_rate, 6),
        holding_cost=round(holding_cost, 4),
        stockout_cost=round(stockout_cost, 4),
        total_cost=round(holding_cost + stockout_cost, 4),
    )


def _oos_rows_by_period(scenarios: DemandScenarioBundle, scenario_id: str):
    rows_by_period = defaultdict(list)
    for row in scenarios.demand_rows:
        if row.set_name == "oos" and row.scenario_id == scenario_id:
            rows_by_period[row.period].append(row)
    for rows in rows_by_period.values():
        rows.sort(key=lambda row: (row.sku_id, row.region_id))
    return rows_by_period
