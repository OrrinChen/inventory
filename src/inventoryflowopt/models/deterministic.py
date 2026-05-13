"""Deterministic mean-demand Pyomo optimization baseline."""

from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass

import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers import Highs

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.evaluation.metrics import OosMetrics
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.models.model_stats import ModelStats
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.schema import PlacementRow, PolicyPlan, ReplenishmentRow


@dataclass(frozen=True)
class DeterministicModelData:
    """Built Pyomo model plus index metadata needed for extraction."""

    model: pyo.ConcreteModel
    demand: dict[tuple[str, str, int], float]
    eligible_arcs: list[tuple[str, str, str, int]]
    variable_count: int
    constraint_count: int


@dataclass(frozen=True)
class DeterministicResult:
    """Solved deterministic baseline result."""

    plan: PolicyPlan
    stats: ModelStats
    deterministic_metrics: OosMetrics
    oos_metrics: OosMetrics


def build_deterministic_model(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
) -> DeterministicModelData:
    """Build a deterministic mean-demand Pyomo model from train scenarios."""
    demand = _mean_train_demand(scenarios)
    sku_ids = sorted({sku_id for sku_id, _region_id, _period in demand})
    region_ids = sorted({region_id for _sku_id, region_id, _period in demand})
    warehouse_ids = [warehouse.warehouse_id for warehouse in network.warehouses]
    fc_ids = [fc.fc_id for fc in network.fcs]
    periods = sorted({period for _sku_id, _region_id, period in demand})
    eligible_by_region = _eligible_warehouses_by_region(network)
    eligible_arcs = [
        (sku_id, warehouse_id, region_id, period)
        for sku_id in sku_ids
        for region_id in region_ids
        for warehouse_id in eligible_by_region[region_id]
        for period in periods
    ]

    model = pyo.ConcreteModel("deterministic_mean_inventory")
    model.SKU = pyo.Set(initialize=sku_ids)
    model.WAREHOUSE = pyo.Set(initialize=warehouse_ids)
    model.FC = pyo.Set(initialize=fc_ids)
    model.REGION = pyo.Set(initialize=region_ids)
    model.PERIOD = pyo.Set(initialize=periods)
    model.FULFILL_ARC = pyo.Set(dimen=4, initialize=eligible_arcs)

    model.place = pyo.Var(model.SKU, model.WAREHOUSE, domain=pyo.NonNegativeReals)
    model.replenish = pyo.Var(
        model.SKU, model.FC, model.WAREHOUSE, model.PERIOD, domain=pyo.NonNegativeReals
    )
    model.fulfill = pyo.Var(model.FULFILL_ARC, domain=pyo.NonNegativeReals)
    model.shortage = pyo.Var(model.SKU, model.REGION, model.PERIOD, domain=pyo.NonNegativeReals)
    model.ending_inventory = pyo.Var(
        model.SKU, model.WAREHOUSE, model.PERIOD, domain=pyo.NonNegativeReals
    )

    sku_volume = {sku.sku_id: sku.volume for sku in network.skus}
    holding_cost = {sku.sku_id: sku.holding_cost for sku in network.skus}
    stockout_cost = {sku.sku_id: sku.stockout_penalty for sku in network.skus}
    warehouse_capacity = {
        warehouse.warehouse_id: warehouse.storage_capacity for warehouse in network.warehouses
    }
    fulfillment_cost = {
        (row.warehouse_id, row.region_id): row.fulfillment_cost + row.sla_penalty
        for row in network.warehouse_regions
    }
    lane_cost = {
        (lane.fc_id, lane.warehouse_id, lane.day): lane.replenishment_cost
        for lane in network.replenishment_lanes
    }
    lane_capacity = {
        (lane.fc_id, lane.warehouse_id, lane.day): lane.daily_replenishment_capacity
        for lane in network.replenishment_lanes
    }

    def demand_balance_rule(model, sku_id, region_id, period):
        return (
            sum(
                model.fulfill[sku_id, warehouse_id, region_id, period]
                for warehouse_id in eligible_by_region[region_id]
            )
            + model.shortage[sku_id, region_id, period]
            == demand[(sku_id, region_id, period)]
        )

    model.demand_balance = pyo.Constraint(
        model.SKU, model.REGION, model.PERIOD, rule=demand_balance_rule
    )

    def inventory_balance_rule(model, sku_id, warehouse_id, period):
        previous_inventory = (
            model.place[sku_id, warehouse_id]
            if period == periods[0]
            else model.ending_inventory[sku_id, warehouse_id, periods[periods.index(period) - 1]]
        )
        inbound = sum(model.replenish[sku_id, fc_id, warehouse_id, period] for fc_id in model.FC)
        outbound = sum(
            model.fulfill[sku_id, warehouse_id, region_id, period]
            for region_id in region_ids
            if (sku_id, warehouse_id, region_id, period) in model.FULFILL_ARC
        )
        return (
            model.ending_inventory[sku_id, warehouse_id, period]
            == previous_inventory + inbound - outbound
        )

    model.inventory_balance = pyo.Constraint(
        model.SKU, model.WAREHOUSE, model.PERIOD, rule=inventory_balance_rule
    )

    def initial_capacity_rule(model, warehouse_id):
        return (
            sum(model.place[sku_id, warehouse_id] * sku_volume[sku_id] for sku_id in model.SKU)
            <= warehouse_capacity[warehouse_id]
        )

    model.initial_capacity = pyo.Constraint(model.WAREHOUSE, rule=initial_capacity_rule)

    def warehouse_capacity_rule(model, warehouse_id, period):
        return (
            sum(
                model.ending_inventory[sku_id, warehouse_id, period] * sku_volume[sku_id]
                for sku_id in model.SKU
            )
            <= warehouse_capacity[warehouse_id]
        )

    model.warehouse_capacity = pyo.Constraint(
        model.WAREHOUSE, model.PERIOD, rule=warehouse_capacity_rule
    )

    def replenishment_capacity_rule(model, fc_id, warehouse_id, period):
        return (
            sum(model.replenish[sku_id, fc_id, warehouse_id, period] for sku_id in model.SKU)
            <= lane_capacity[(fc_id, warehouse_id, period)]
        )

    model.replenishment_capacity = pyo.Constraint(
        model.FC, model.WAREHOUSE, model.PERIOD, rule=replenishment_capacity_rule
    )

    placement_cost = 0.01 * sum(
        model.place[sku_id, warehouse_id] * sku_volume[sku_id]
        for sku_id in model.SKU
        for warehouse_id in model.WAREHOUSE
    )
    replenishment_cost = sum(
        model.replenish[sku_id, fc_id, warehouse_id, period]
        * lane_cost[(fc_id, warehouse_id, period)]
        for sku_id in model.SKU
        for fc_id in model.FC
        for warehouse_id in model.WAREHOUSE
        for period in model.PERIOD
    )
    fulfillment_cost_expr = sum(
        model.fulfill[sku_id, warehouse_id, region_id, period]
        * fulfillment_cost[(warehouse_id, region_id)]
        for sku_id, warehouse_id, region_id, period in model.FULFILL_ARC
    )
    holding_cost_expr = sum(
        model.ending_inventory[sku_id, warehouse_id, period] * holding_cost[sku_id]
        for sku_id in model.SKU
        for warehouse_id in model.WAREHOUSE
        for period in model.PERIOD
    )
    shortage_cost_expr = sum(
        model.shortage[sku_id, region_id, period] * stockout_cost[sku_id]
        for sku_id in model.SKU
        for region_id in model.REGION
        for period in model.PERIOD
    )
    model.objective = pyo.Objective(
        expr=placement_cost
        + replenishment_cost
        + fulfillment_cost_expr
        + holding_cost_expr
        + shortage_cost_expr,
        sense=pyo.minimize,
    )

    return DeterministicModelData(
        model=model,
        demand=demand,
        eligible_arcs=eligible_arcs,
        variable_count=_variable_count(model),
        constraint_count=_constraint_count(model),
    )


def solve_deterministic_mean(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
) -> DeterministicResult:
    """Solve the deterministic mean-demand baseline and evaluate it OOS."""
    if solver_name != "highs":
        raise ValueError("Phase 4 only supports the open-source 'highs' solver")
    model_data = build_deterministic_model(network, scenarios)
    solver = Highs()
    solver.config.time_limit = time_limit_seconds
    started_at = time.perf_counter()
    result = solver.solve(model_data.model)
    runtime_seconds = time.perf_counter() - started_at
    termination_condition = str(result.termination_condition)
    objective_value = round(float(pyo.value(model_data.model.objective)), 6)
    plan = _extract_policy_plan(model_data.model)
    deterministic_metrics = _deterministic_metrics(model_data.model, model_data.demand)
    oos_metrics = evaluate_policy_oos(network, scenarios, plan)
    stats = ModelStats(
        model_name="deterministic_mean",
        solver_name=solver_name,
        termination_condition=termination_condition,
        objective_value=objective_value,
        runtime_seconds=round(runtime_seconds, 6),
        variable_count=model_data.variable_count,
        constraint_count=model_data.constraint_count,
    )
    return DeterministicResult(
        plan=plan,
        stats=stats,
        deterministic_metrics=deterministic_metrics,
        oos_metrics=oos_metrics,
    )


def _mean_train_demand(scenarios: DemandScenarioBundle) -> dict[tuple[str, str, int], float]:
    probabilities = {row.scenario_id: row.probability for row in scenarios.train_probabilities}
    demand: dict[tuple[str, str, int], float] = defaultdict(float)
    for row in scenarios.demand_rows:
        if row.set_name != "train":
            continue
        demand[(row.sku_id, row.region_id, row.period)] += (
            row.demand * probabilities[row.scenario_id]
        )
    return {key: round(value, 6) for key, value in demand.items()}


def _eligible_warehouses_by_region(network: SyntheticNetwork) -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = defaultdict(list)
    for row in network.warehouse_regions:
        if row.eligible:
            mapping[row.region_id].append(row.warehouse_id)
    return {region_id: sorted(warehouses) for region_id, warehouses in mapping.items()}


def _variable_count(model: pyo.ConcreteModel) -> int:
    return sum(1 for _ in model.component_data_objects(pyo.Var))


def _constraint_count(model: pyo.ConcreteModel) -> int:
    return sum(1 for _ in model.component_data_objects(pyo.Constraint, active=True))


def _extract_policy_plan(model: pyo.ConcreteModel) -> PolicyPlan:
    placement_rows = [
        PlacementRow(
            policy_name="deterministic_mean",
            sku_id=sku_id,
            warehouse_id=warehouse_id,
            quantity=round(float(pyo.value(model.place[sku_id, warehouse_id])), 4),
        )
        for sku_id in model.SKU
        for warehouse_id in model.WAREHOUSE
        if float(pyo.value(model.place[sku_id, warehouse_id])) > 1e-7
    ]
    replenishment_rows = [
        ReplenishmentRow(
            policy_name="deterministic_mean",
            sku_id=sku_id,
            fc_id=fc_id,
            warehouse_id=warehouse_id,
            day=int(period),
            quantity=round(
                float(pyo.value(model.replenish[sku_id, fc_id, warehouse_id, period])), 4
            ),
        )
        for sku_id in model.SKU
        for fc_id in model.FC
        for warehouse_id in model.WAREHOUSE
        for period in model.PERIOD
        if float(pyo.value(model.replenish[sku_id, fc_id, warehouse_id, period])) > 1e-7
    ]
    return PolicyPlan(
        policy_name="deterministic_mean",
        placement_rows=placement_rows,
        replenishment_rows=replenishment_rows,
    )


def _deterministic_metrics(
    model: pyo.ConcreteModel,
    demand: dict[tuple[str, str, int], float],
) -> OosMetrics:
    total_demand = sum(demand.values())
    fulfilled = sum(float(pyo.value(model.fulfill[index])) for index in model.FULFILL_ARC)
    shortage = sum(
        float(pyo.value(model.shortage[sku_id, region_id, period]))
        for sku_id in model.SKU
        for region_id in model.REGION
        for period in model.PERIOD
    )
    fill_rate = 1.0 if total_demand == 0 else fulfilled / total_demand
    return OosMetrics(
        policy_name="deterministic_mean",
        oos_scenarios=1,
        total_demand=round(total_demand, 4),
        fulfilled_units=round(fulfilled, 4),
        shortage_units=round(shortage, 4),
        fill_rate=round(fill_rate, 6),
        holding_cost=0.0,
        stockout_cost=0.0,
        total_cost=round(float(pyo.value(model.objective)), 4),
    )
