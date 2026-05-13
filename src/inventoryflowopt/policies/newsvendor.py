"""Newsvendor-style heuristic policy."""

from __future__ import annotations

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.heuristics import (
    build_plan_from_targets,
    quantile,
    sku_cost_lookup,
    train_scenario_demand_by_sku_warehouse,
)
from inventoryflowopt.policies.schema import PolicyPlan


def build_newsvendor_policy(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
) -> PolicyPlan:
    """Build a newsvendor-style policy using SKU-level critical ratios."""
    demand_by_pair = train_scenario_demand_by_sku_warehouse(network, scenarios)
    sku_costs = sku_cost_lookup(network)
    targets = {}
    for pair, values in demand_by_pair.items():
        sku_id, _warehouse_id = pair
        holding_cost, stockout_penalty = sku_costs[sku_id]
        critical_ratio = stockout_penalty / (stockout_penalty + holding_cost)
        targets[pair] = quantile(values, critical_ratio)
    return build_plan_from_targets("newsvendor", network, targets)
