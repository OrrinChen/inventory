"""Random SAA extensive-form Pyomo optimization baseline."""

from __future__ import annotations

import time
from dataclasses import dataclass

import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers import Highs

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.evaluation.metrics import OosMetrics
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.models.model_stats import ModelStats
from inventoryflowopt.models.sparse_activation import build_fulfillment_activation
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.schema import PlacementRow, PolicyPlan, ReplenishmentRow


@dataclass(frozen=True)
class SaaModelData:
    """Built SAA extensive-form model plus metadata."""

    model: pyo.ConcreteModel
    demand: dict[tuple[str, str, str, int], float]
    scenario_ids: list[str]
    scenario_probabilities: dict[str, float]
    eligible_arcs: list[tuple[str, str, str, str, int]]
    activation_mode: str
    activation_top_k: int
    build_time_seconds: float
    candidate_fulfillment_arc_count: int
    active_fulfillment_arc_count: int
    active_warehouse_count: int
    variable_count: int
    constraint_count: int


@dataclass(frozen=True)
class SaaResult:
    """Solved random SAA result."""

    plan: PolicyPlan
    stats: ModelStats
    train_metrics: OosMetrics
    oos_metrics: OosMetrics
    scenario_mode: str
    activation_mode: str
    activation_top_k: int
    build_time_seconds: float
    candidate_fulfillment_arc_count: int
    active_fulfillment_arc_count: int
    active_warehouse_count: int
    scenario_ids: list[str]
    num_scenarios: int


def build_saa_model(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    activation_mode: str = "dense",
    activation_top_k: int = 1,
) -> SaaModelData:
    """Build a two-stage / multi-period SAA extensive form.

    First-stage `place` and `replenish` variables are shared across scenarios. Fulfillment,
    shortage, and ending inventory are scenario-specific recourse variables.
    """
    build_started_at = time.perf_counter()
    scenario_ids = [header.scenario_id for header in scenarios.train_scenarios[:scenario_count]]
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if len(scenario_ids) < scenario_count:
        raise ValueError("scenario_count exceeds available train scenarios")

    demand = _train_scenario_demand(scenarios, scenario_ids)
    scenario_probabilities = _renormalized_probabilities(scenarios, scenario_ids)
    sku_ids = sorted({sku_id for _scenario_id, sku_id, _region_id, _period in demand})
    region_ids = sorted({region_id for _scenario_id, _sku_id, region_id, _period in demand})
    fc_ids = [fc.fc_id for fc in network.fcs]
    periods = sorted({period for _scenario_id, _sku_id, _region_id, period in demand})
    period_previous = {
        period: periods[index - 1] for index, period in enumerate(periods) if index > 0
    }
    dense_activation = build_fulfillment_activation(
        network,
        region_ids=region_ids,
        activation_mode="dense",
        top_k=activation_top_k,
    )
    activation = build_fulfillment_activation(
        network,
        region_ids=region_ids,
        activation_mode=activation_mode,
        top_k=activation_top_k,
    )
    active_by_region = activation.active_by_region
    warehouse_ids = activation.active_warehouses
    eligible_arcs = [
        (scenario_id, sku_id, warehouse_id, region_id, period)
        for scenario_id in scenario_ids
        for sku_id in sku_ids
        for region_id in region_ids
        for warehouse_id in active_by_region[region_id]
        for period in periods
    ]
    candidate_fulfillment_arc_count = (
        len(scenario_ids)
        * len(sku_ids)
        * len(periods)
        * dense_activation.candidate_warehouse_region_arcs
    )

    model = pyo.ConcreteModel("random_saa_inventory")
    model.SCENARIO = pyo.Set(initialize=scenario_ids)
    model.SKU = pyo.Set(initialize=sku_ids)
    model.WAREHOUSE = pyo.Set(initialize=warehouse_ids)
    model.FC = pyo.Set(initialize=fc_ids)
    model.REGION = pyo.Set(initialize=region_ids)
    model.PERIOD = pyo.Set(initialize=periods)
    model.FULFILL_ARC = pyo.Set(dimen=5, initialize=eligible_arcs)

    model.place = pyo.Var(model.SKU, model.WAREHOUSE, domain=pyo.NonNegativeReals)
    model.replenish = pyo.Var(
        model.SKU, model.FC, model.WAREHOUSE, model.PERIOD, domain=pyo.NonNegativeReals
    )
    model.fulfill = pyo.Var(model.FULFILL_ARC, domain=pyo.NonNegativeReals)
    model.shortage = pyo.Var(
        model.SCENARIO, model.SKU, model.REGION, model.PERIOD, domain=pyo.NonNegativeReals
    )
    model.ending_inventory = pyo.Var(
        model.SCENARIO, model.SKU, model.WAREHOUSE, model.PERIOD, domain=pyo.NonNegativeReals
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

    def demand_balance_rule(model, scenario_id, sku_id, region_id, period):
        return (
            sum(
                model.fulfill[scenario_id, sku_id, warehouse_id, region_id, period]
                for warehouse_id in active_by_region[region_id]
            )
            + model.shortage[scenario_id, sku_id, region_id, period]
            == demand[(scenario_id, sku_id, region_id, period)]
        )

    model.demand_balance = pyo.Constraint(
        model.SCENARIO, model.SKU, model.REGION, model.PERIOD, rule=demand_balance_rule
    )

    def inventory_balance_rule(model, scenario_id, sku_id, warehouse_id, period):
        previous_inventory = (
            model.place[sku_id, warehouse_id]
            if period == periods[0]
            else model.ending_inventory[scenario_id, sku_id, warehouse_id, period_previous[period]]
        )
        inbound = sum(model.replenish[sku_id, fc_id, warehouse_id, period] for fc_id in model.FC)
        outbound = sum(
            model.fulfill[scenario_id, sku_id, warehouse_id, region_id, period]
            for region_id in region_ids
            if (scenario_id, sku_id, warehouse_id, region_id, period) in model.FULFILL_ARC
        )
        return (
            model.ending_inventory[scenario_id, sku_id, warehouse_id, period]
            == previous_inventory + inbound - outbound
        )

    model.inventory_balance = pyo.Constraint(
        model.SCENARIO, model.SKU, model.WAREHOUSE, model.PERIOD, rule=inventory_balance_rule
    )

    def initial_capacity_rule(model, warehouse_id):
        return (
            sum(model.place[sku_id, warehouse_id] * sku_volume[sku_id] for sku_id in model.SKU)
            <= warehouse_capacity[warehouse_id]
        )

    model.initial_capacity = pyo.Constraint(model.WAREHOUSE, rule=initial_capacity_rule)

    def warehouse_capacity_rule(model, scenario_id, warehouse_id, period):
        return (
            sum(
                model.ending_inventory[scenario_id, sku_id, warehouse_id, period]
                * sku_volume[sku_id]
                for sku_id in model.SKU
            )
            <= warehouse_capacity[warehouse_id]
        )

    model.warehouse_capacity = pyo.Constraint(
        model.SCENARIO, model.WAREHOUSE, model.PERIOD, rule=warehouse_capacity_rule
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
    expected_fulfillment_cost = sum(
        scenario_probabilities[scenario_id]
        * model.fulfill[scenario_id, sku_id, warehouse_id, region_id, period]
        * fulfillment_cost[(warehouse_id, region_id)]
        for scenario_id, sku_id, warehouse_id, region_id, period in model.FULFILL_ARC
    )
    expected_holding_cost = sum(
        scenario_probabilities[scenario_id]
        * model.ending_inventory[scenario_id, sku_id, warehouse_id, period]
        * holding_cost[sku_id]
        for scenario_id in model.SCENARIO
        for sku_id in model.SKU
        for warehouse_id in model.WAREHOUSE
        for period in model.PERIOD
    )
    expected_shortage_cost = sum(
        scenario_probabilities[scenario_id]
        * model.shortage[scenario_id, sku_id, region_id, period]
        * stockout_cost[sku_id]
        for scenario_id in model.SCENARIO
        for sku_id in model.SKU
        for region_id in model.REGION
        for period in model.PERIOD
    )
    model.objective = pyo.Objective(
        expr=placement_cost
        + replenishment_cost
        + expected_fulfillment_cost
        + expected_holding_cost
        + expected_shortage_cost,
        sense=pyo.minimize,
    )

    return SaaModelData(
        model=model,
        demand=demand,
        scenario_ids=scenario_ids,
        scenario_probabilities=scenario_probabilities,
        eligible_arcs=eligible_arcs,
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
        build_time_seconds=round(time.perf_counter() - build_started_at, 6),
        candidate_fulfillment_arc_count=candidate_fulfillment_arc_count,
        active_fulfillment_arc_count=len(eligible_arcs),
        active_warehouse_count=len(warehouse_ids),
        variable_count=_variable_count(model),
        constraint_count=_constraint_count(model),
    )


def solve_random_saa(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
    scenario_mode: str = "random",
    activation_mode: str = "dense",
    activation_top_k: int = 1,
) -> SaaResult:
    """Solve SAA-N and evaluate first-stage plan on held-out demand paths."""
    if solver_name != "highs":
        raise ValueError("Phase 5 only supports the open-source 'highs' solver")
    model_data = build_saa_model(
        network,
        scenarios,
        scenario_count=scenario_count,
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
    )
    solver = Highs()
    solver.config.time_limit = time_limit_seconds
    started_at = time.perf_counter()
    result = solver.solve(model_data.model)
    runtime_seconds = time.perf_counter() - started_at
    termination_condition = str(result.termination_condition)
    objective_value = round(float(pyo.value(model_data.model.objective)), 6)
    policy_name = (
        f"{scenario_mode}_saa"
        if activation_mode == "dense"
        else f"{scenario_mode}_saa_{activation_mode}"
    )
    plan = _extract_policy_plan(model_data.model, policy_name=policy_name)
    train_metrics = _saa_train_metrics(model_data, network, policy_name=policy_name)
    oos_metrics = evaluate_policy_oos(network, scenarios, plan)
    stats = ModelStats(
        model_name=policy_name,
        solver_name=solver_name,
        termination_condition=termination_condition,
        objective_value=objective_value,
        runtime_seconds=round(runtime_seconds, 6),
        variable_count=model_data.variable_count,
        constraint_count=model_data.constraint_count,
    )
    return SaaResult(
        plan=plan,
        stats=stats,
        train_metrics=train_metrics,
        oos_metrics=oos_metrics,
        scenario_mode=scenario_mode,
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
        build_time_seconds=model_data.build_time_seconds,
        candidate_fulfillment_arc_count=model_data.candidate_fulfillment_arc_count,
        active_fulfillment_arc_count=model_data.active_fulfillment_arc_count,
        active_warehouse_count=model_data.active_warehouse_count,
        scenario_ids=model_data.scenario_ids,
        num_scenarios=scenario_count,
    )


def _train_scenario_demand(
    scenarios: DemandScenarioBundle,
    scenario_ids: list[str],
) -> dict[tuple[str, str, str, int], float]:
    selected = set(scenario_ids)
    demand: dict[tuple[str, str, str, int], float] = {}
    for row in scenarios.demand_rows:
        if row.set_name == "train" and row.scenario_id in selected:
            demand[(row.scenario_id, row.sku_id, row.region_id, row.period)] = row.demand
    return demand


def _renormalized_probabilities(
    scenarios: DemandScenarioBundle,
    scenario_ids: list[str],
) -> dict[str, float]:
    raw = {
        row.scenario_id: row.probability
        for row in scenarios.train_probabilities
        if row.scenario_id in set(scenario_ids)
    }
    total = sum(raw.values())
    if total <= 0:
        raise ValueError("selected SAA scenarios have nonpositive probability mass")
    return {scenario_id: raw[scenario_id] / total for scenario_id in scenario_ids}


def _variable_count(model: pyo.ConcreteModel) -> int:
    return sum(1 for _ in model.component_data_objects(pyo.Var))


def _constraint_count(model: pyo.ConcreteModel) -> int:
    return sum(1 for _ in model.component_data_objects(pyo.Constraint, active=True))


def _extract_policy_plan(model: pyo.ConcreteModel, *, policy_name: str) -> PolicyPlan:
    placement_rows = [
        PlacementRow(
            policy_name=policy_name,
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
            policy_name=policy_name,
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
        policy_name=policy_name,
        placement_rows=placement_rows,
        replenishment_rows=replenishment_rows,
    )


def _saa_train_metrics(
    model_data: SaaModelData,
    network: SyntheticNetwork,
    *,
    policy_name: str,
) -> OosMetrics:
    model = model_data.model
    holding_cost_by_sku = {sku.sku_id: sku.holding_cost for sku in network.skus}
    stockout_cost_by_sku = {sku.sku_id: sku.stockout_penalty for sku in network.skus}
    total_demand = sum(
        model_data.scenario_probabilities[scenario_id] * demand
        for (scenario_id, _sku_id, _region_id, _period), demand in model_data.demand.items()
    )
    fulfilled = sum(
        model_data.scenario_probabilities[scenario_id]
        * float(pyo.value(model.fulfill[scenario_id, sku_id, warehouse_id, region_id, period]))
        for scenario_id, sku_id, warehouse_id, region_id, period in model.FULFILL_ARC
    )
    shortage = sum(
        model_data.scenario_probabilities[scenario_id]
        * float(pyo.value(model.shortage[scenario_id, sku_id, region_id, period]))
        for scenario_id in model.SCENARIO
        for sku_id in model.SKU
        for region_id in model.REGION
        for period in model.PERIOD
    )
    holding_cost = sum(
        model_data.scenario_probabilities[scenario_id]
        * float(pyo.value(model.ending_inventory[scenario_id, sku_id, warehouse_id, period]))
        * holding_cost_by_sku[sku_id]
        for scenario_id in model.SCENARIO
        for sku_id in model.SKU
        for warehouse_id in model.WAREHOUSE
        for period in model.PERIOD
    )
    stockout_cost = sum(
        model_data.scenario_probabilities[scenario_id]
        * float(pyo.value(model.shortage[scenario_id, sku_id, region_id, period]))
        * stockout_cost_by_sku[sku_id]
        for scenario_id in model.SCENARIO
        for sku_id in model.SKU
        for region_id in model.REGION
        for period in model.PERIOD
    )
    fill_rate = 1.0 if total_demand == 0 else fulfilled / total_demand
    return OosMetrics(
        policy_name=policy_name,
        oos_scenarios=len(model_data.scenario_ids),
        total_demand=round(total_demand, 4),
        fulfilled_units=round(fulfilled, 4),
        shortage_units=round(shortage, 4),
        fill_rate=round(fill_rate, 6),
        holding_cost=round(holding_cost, 4),
        stockout_cost=round(stockout_cost, 4),
        total_cost=round(float(pyo.value(model.objective)), 4),
    )
