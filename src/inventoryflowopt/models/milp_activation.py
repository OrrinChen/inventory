"""Limited MILP SKU-warehouse activation extension."""

from __future__ import annotations

import csv
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers import Highs

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.evaluation.metrics import OosMetrics
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.models.deterministic import (
    DeterministicModelData,
    _constraint_count,
    _deterministic_metrics,
    _extract_policy_plan,
    _variable_count,
    build_deterministic_model,
)
from inventoryflowopt.models.model_stats import ModelStats
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.schema import PlacementRow, PolicyPlan, ReplenishmentRow


@dataclass(frozen=True)
class MilpActivationModelData:
    """MILP activation model plus metadata."""

    model: pyo.ConcreteModel
    base_model_data: DeterministicModelData
    fixed_stocking_cost: float
    max_active_warehouses_per_sku: int | None
    binary_variable_count: int
    variable_count: int
    constraint_count: int


@dataclass(frozen=True)
class MilpActivationRow:
    """One SKU-warehouse binary activation value."""

    sku_id: str
    warehouse_id: str
    active: int
    activation_value: float

    def to_row(self) -> dict[str, Any]:
        """Return a CSV-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class MilpActivationResult:
    """Solved limited MILP activation extension."""

    plan: PolicyPlan
    stats: ModelStats
    deterministic_metrics: OosMetrics
    oos_metrics: OosMetrics
    activation_rows: list[MilpActivationRow]
    fixed_stocking_cost: float
    max_active_warehouses_per_sku: int | None
    binary_variable_count: int
    active_pair_count: int


def build_milp_activation_model(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    fixed_stocking_cost: float,
    max_active_warehouses_per_sku: int | None = None,
) -> MilpActivationModelData:
    """Build deterministic mean-demand model with binary SKU-warehouse activation."""
    if fixed_stocking_cost < 0:
        raise ValueError("fixed_stocking_cost must be nonnegative")
    if max_active_warehouses_per_sku is not None and max_active_warehouses_per_sku <= 0:
        raise ValueError("max_active_warehouses_per_sku must be positive when provided")

    base = build_deterministic_model(network, scenarios)
    model = base.model
    sku_volume = {sku.sku_id: sku.volume for sku in network.skus}
    warehouse_capacity = {
        warehouse.warehouse_id: warehouse.storage_capacity for warehouse in network.warehouses
    }
    lane_capacity = {
        (lane.fc_id, lane.warehouse_id, lane.day): lane.daily_replenishment_capacity
        for lane in network.replenishment_lanes
    }

    model.stock_active = pyo.Var(model.SKU, model.WAREHOUSE, domain=pyo.Binary)

    def place_activation_link_rule(model, sku_id, warehouse_id):
        big_m = warehouse_capacity[warehouse_id] / max(sku_volume[sku_id], 1e-9)
        return model.place[sku_id, warehouse_id] <= big_m * model.stock_active[sku_id, warehouse_id]

    model.place_activation_link = pyo.Constraint(
        model.SKU,
        model.WAREHOUSE,
        rule=place_activation_link_rule,
    )

    def replenish_activation_link_rule(model, sku_id, fc_id, warehouse_id, period):
        big_m = lane_capacity[(fc_id, warehouse_id, int(period))]
        return (
            model.replenish[sku_id, fc_id, warehouse_id, period]
            <= big_m * model.stock_active[sku_id, warehouse_id]
        )

    model.replenish_activation_link = pyo.Constraint(
        model.SKU,
        model.FC,
        model.WAREHOUSE,
        model.PERIOD,
        rule=replenish_activation_link_rule,
    )

    if max_active_warehouses_per_sku is not None:

        def max_active_rule(model, sku_id):
            return (
                sum(model.stock_active[sku_id, warehouse_id] for warehouse_id in model.WAREHOUSE)
                <= max_active_warehouses_per_sku
            )

        model.max_active_warehouses_per_sku = pyo.Constraint(model.SKU, rule=max_active_rule)

    fixed_cost_expr = fixed_stocking_cost * sum(
        model.stock_active[sku_id, warehouse_id]
        for sku_id in model.SKU
        for warehouse_id in model.WAREHOUSE
    )
    model.objective.set_value(model.objective.expr + fixed_cost_expr)
    binary_variable_count = sum(1 for _sku_id in model.SKU for _warehouse_id in model.WAREHOUSE)
    return MilpActivationModelData(
        model=model,
        base_model_data=base,
        fixed_stocking_cost=fixed_stocking_cost,
        max_active_warehouses_per_sku=max_active_warehouses_per_sku,
        binary_variable_count=binary_variable_count,
        variable_count=_variable_count(model),
        constraint_count=_constraint_count(model),
    )


def solve_milp_activation(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
    fixed_stocking_cost: float = 0.0,
    max_active_warehouses_per_sku: int | None = None,
) -> MilpActivationResult:
    """Solve the limited MILP activation extension and evaluate OOS."""
    if solver_name != "highs":
        raise ValueError("Phase 12B only supports the open-source 'highs' solver")
    model_data = build_milp_activation_model(
        network,
        scenarios,
        fixed_stocking_cost=fixed_stocking_cost,
        max_active_warehouses_per_sku=max_active_warehouses_per_sku,
    )
    solver = Highs()
    solver.config.time_limit = time_limit_seconds
    started_at = time.perf_counter()
    result = solver.solve(model_data.model)
    runtime_seconds = time.perf_counter() - started_at
    termination_condition = str(result.termination_condition)
    objective_value = round(float(pyo.value(model_data.model.objective)), 6)
    plan = _extract_policy_plan(model_data.model)
    plan = PolicyPlan(
        policy_name="milp_activation",
        placement_rows=[
            PlacementRow(
                policy_name="milp_activation",
                sku_id=row.sku_id,
                warehouse_id=row.warehouse_id,
                quantity=row.quantity,
            )
            for row in plan.placement_rows
        ],
        replenishment_rows=[
            ReplenishmentRow(
                policy_name="milp_activation",
                sku_id=row.sku_id,
                fc_id=row.fc_id,
                warehouse_id=row.warehouse_id,
                day=row.day,
                quantity=row.quantity,
            )
            for row in plan.replenishment_rows
        ],
    )
    deterministic_metrics = _deterministic_metrics(
        model_data.model,
        model_data.base_model_data.demand,
    )
    deterministic_metrics = OosMetrics(
        policy_name="milp_activation",
        oos_scenarios=deterministic_metrics.oos_scenarios,
        total_demand=deterministic_metrics.total_demand,
        fulfilled_units=deterministic_metrics.fulfilled_units,
        shortage_units=deterministic_metrics.shortage_units,
        fill_rate=deterministic_metrics.fill_rate,
        holding_cost=deterministic_metrics.holding_cost,
        stockout_cost=deterministic_metrics.stockout_cost,
        total_cost=deterministic_metrics.total_cost,
    )
    oos_metrics = evaluate_policy_oos(network, scenarios, plan)
    activation_rows = _activation_rows(model_data.model)
    stats = ModelStats(
        model_name="milp_activation",
        solver_name=solver_name,
        termination_condition=termination_condition,
        objective_value=objective_value,
        runtime_seconds=round(runtime_seconds, 6),
        variable_count=model_data.variable_count,
        constraint_count=model_data.constraint_count,
    )
    return MilpActivationResult(
        plan=plan,
        stats=stats,
        deterministic_metrics=deterministic_metrics,
        oos_metrics=oos_metrics,
        activation_rows=activation_rows,
        fixed_stocking_cost=fixed_stocking_cost,
        max_active_warehouses_per_sku=max_active_warehouses_per_sku,
        binary_variable_count=model_data.binary_variable_count,
        active_pair_count=sum(row.active for row in activation_rows),
    )


def write_milp_activation_rows(
    rows: list[MilpActivationRow],
    output_dir: str | Path,
    *,
    filename: str = "milp_activation.csv",
) -> Path:
    """Write SKU-warehouse activation values."""
    return _write_dict_rows([row.to_row() for row in rows], Path(output_dir) / filename)


def write_milp_activation_summary(
    result: MilpActivationResult,
    output_dir: str | Path,
    *,
    filename: str = "milp_activation_summary.csv",
) -> Path:
    """Write one-row MILP extension summary."""
    row = {
        "model_name": result.stats.model_name,
        "fixed_stocking_cost": result.fixed_stocking_cost,
        "max_active_warehouses_per_sku": result.max_active_warehouses_per_sku or "",
        "binary_variable_count": result.binary_variable_count,
        "active_pair_count": result.active_pair_count,
        "termination_condition": result.stats.termination_condition,
        "objective_value": result.stats.objective_value,
        "runtime_seconds": result.stats.runtime_seconds,
        "variable_count": result.stats.variable_count,
        "constraint_count": result.stats.constraint_count,
        "oos_total_cost": result.oos_metrics.total_cost,
        "oos_fill_rate": result.oos_metrics.fill_rate,
    }
    return _write_dict_rows([row], Path(output_dir) / filename)


def _activation_rows(model: pyo.ConcreteModel) -> list[MilpActivationRow]:
    rows: list[MilpActivationRow] = []
    for sku_id in model.SKU:
        for warehouse_id in model.WAREHOUSE:
            value = float(pyo.value(model.stock_active[sku_id, warehouse_id]))
            rows.append(
                MilpActivationRow(
                    sku_id=sku_id,
                    warehouse_id=warehouse_id,
                    active=1 if value >= 0.5 else 0,
                    activation_value=round(value, 6),
                )
            )
    return rows


def _write_dict_rows(rows: list[dict[str, Any]], path: Path) -> Path:
    if not rows:
        raise ValueError(f"cannot write empty table: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path
