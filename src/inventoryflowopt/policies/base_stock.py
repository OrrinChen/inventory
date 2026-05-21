"""Base-stock heuristic policy."""

from __future__ import annotations

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.heuristics import (
    build_plan_from_targets,
    quantile,
    train_scenario_demand_by_sku_warehouse,
)
from inventoryflowopt.policies.schema import PolicyPlan


def build_base_stock_policy(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    service_quantile: float = 0.8,
) -> PolicyPlan:
    """Build a simple base-stock policy from train scenario demand quantiles."""
    demand_by_pair = train_scenario_demand_by_sku_warehouse(network, scenarios)
    targets = {pair: quantile(values, service_quantile) for pair, values in demand_by_pair.items()}
    return build_plan_from_targets("base_stock", network, targets)
