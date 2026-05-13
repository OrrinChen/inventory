"""Tiny serial PH-style prototype for Phase 9.

This module intentionally avoids an mpi-sppy dependency. It provides a scenario-creator-shaped
object plus a one-pass serial consensus baseline so the project can compare a decomposition-style
prototype against the extensive form on tiny instances without claiming industrial MPI scaling.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from inventoryflowopt.data.demand_scenarios import (
    DemandScenarioBundle,
    ScenarioProbability,
)
from inventoryflowopt.evaluation.metrics import OosMetrics
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.models.extensive_form_saa import SaaResult, solve_random_saa
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.schema import PlacementRow, PolicyPlan, ReplenishmentRow
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios


@dataclass(frozen=True)
class PhScenario:
    """Minimal mpi-sppy-style scenario metadata for a tiny prototype."""

    scenario_id: str
    probability: float
    root_node_name: str
    nonanticipative_variables: list[str]
    demand_row_count: int


@dataclass(frozen=True)
class PhPrototypeRow:
    """One extensive-form or serial PH-style comparison row."""

    method: str
    num_scenarios: int
    scenario_ids: str
    objective_value: float
    runtime_seconds: float
    variable_count: int
    constraint_count: int
    oos_total_cost: float
    oos_fill_rate: float
    oos_stockout_cost: float
    ph_iterations: int
    is_parallel: str
    industrial_mpi_scaling_claim: str
    notes: str

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class PhPrototypeComparison:
    """Extensive-form and serial PH-style comparison output."""

    rows: list[PhPrototypeRow]

    @property
    def extensive_form_row(self) -> PhPrototypeRow:
        """Return the extensive-form comparison row."""
        return next(row for row in self.rows if row.method == "extensive_form_saa")

    @property
    def ph_row(self) -> PhPrototypeRow:
        """Return the serial PH-style comparison row."""
        return next(row for row in self.rows if row.method == "serial_ph_style_consensus")

    def summary(self) -> dict[str, Any]:
        """Return a CLI-friendly summary."""
        return {
            "num_scenarios": self.extensive_form_row.num_scenarios,
            "scenario_ids": self.extensive_form_row.scenario_ids,
            "row_count": len(self.rows),
            "industrial_mpi_scaling_claim": "false",
            "ef_oos_total_cost": self.extensive_form_row.oos_total_cost,
            "ph_oos_total_cost": self.ph_row.oos_total_cost,
            "ph_iterations": self.ph_row.ph_iterations,
        }


def create_ph_scenario(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_id: str,
) -> PhScenario:
    """Create minimal scenario metadata with ROOT nonanticipative variables."""
    probability = _probability_for(scenarios, scenario_id)
    demand_row_count = sum(
        1
        for row in scenarios.demand_rows
        if row.set_name == "train" and row.scenario_id == scenario_id
    )
    if demand_row_count == 0:
        raise ValueError(f"unknown train scenario: {scenario_id}")
    periods = sorted(
        {
            row.period
            for row in scenarios.demand_rows
            if row.set_name == "train" and row.scenario_id == scenario_id
        }
    )
    nonanticipative = [
        f"place[{sku.sku_id},{warehouse.warehouse_id}]"
        for sku in network.skus
        for warehouse in network.warehouses
    ]
    nonanticipative.extend(
        f"replenish[{sku.sku_id},{fc.fc_id},{warehouse.warehouse_id},{period}]"
        for sku in network.skus
        for fc in network.fcs
        for warehouse in network.warehouses
        for period in periods
    )
    return PhScenario(
        scenario_id=scenario_id,
        probability=probability,
        root_node_name="ROOT",
        nonanticipative_variables=nonanticipative,
        demand_row_count=demand_row_count,
    )


def run_serial_ph_prototype_comparison(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    selection_seed: int,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
) -> PhPrototypeComparison:
    """Compare extensive-form SAA against a one-pass serial PH-style consensus plan."""
    selected = select_random_train_scenarios(
        scenarios,
        scenario_count=scenario_count,
        seed=selection_seed,
    )
    extensive_form = solve_random_saa(
        network,
        selected,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode="random",
    )
    subproblem_results = [
        solve_random_saa(
            network,
            _single_scenario_bundle(selected, header.scenario_id),
            scenario_count=1,
            solver_name=solver_name,
            time_limit_seconds=time_limit_seconds,
            scenario_mode="ph_subproblem",
        )
        for header in selected.train_scenarios
    ]
    consensus_plan = _weighted_consensus_plan(selected, subproblem_results)
    consensus_metrics = evaluate_policy_oos(network, selected, consensus_plan)
    scenario_ids = ",".join(header.scenario_id for header in selected.train_scenarios)
    rows = [
        _extensive_form_row(extensive_form, scenario_ids=scenario_ids),
        _ph_consensus_row(
            selected,
            subproblem_results,
            consensus_metrics,
            scenario_ids=scenario_ids,
        ),
    ]
    return PhPrototypeComparison(rows=rows)


def write_ph_prototype_table(
    rows: list[PhPrototypeRow],
    output_dir: str | Path,
    *,
    filename: str = "ph_prototype_comparison.csv",
) -> Path:
    """Write Phase 9 PH prototype comparison rows."""
    if not rows:
        raise ValueError("cannot write empty PH prototype table")
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    path = target / filename
    table_rows = [row.to_row() for row in rows]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(table_rows[0]),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(table_rows)
    return path


def _extensive_form_row(result: SaaResult, *, scenario_ids: str) -> PhPrototypeRow:
    return PhPrototypeRow(
        method="extensive_form_saa",
        num_scenarios=result.num_scenarios,
        scenario_ids=scenario_ids,
        objective_value=result.stats.objective_value,
        runtime_seconds=result.stats.runtime_seconds,
        variable_count=result.stats.variable_count,
        constraint_count=result.stats.constraint_count,
        oos_total_cost=result.oos_metrics.total_cost,
        oos_fill_rate=result.oos_metrics.fill_rate,
        oos_stockout_cost=result.oos_metrics.stockout_cost,
        ph_iterations=0,
        is_parallel="false",
        industrial_mpi_scaling_claim="false",
        notes="extensive-form reference on the same tiny scenario set",
    )


def _ph_consensus_row(
    selected: DemandScenarioBundle,
    subproblem_results: list[SaaResult],
    consensus_metrics: OosMetrics,
    *,
    scenario_ids: str,
) -> PhPrototypeRow:
    probabilities = {row.scenario_id: row.probability for row in selected.train_probabilities}
    weighted_objective = sum(
        probabilities[result.scenario_ids[0]] * result.stats.objective_value
        for result in subproblem_results
    )
    return PhPrototypeRow(
        method="serial_ph_style_consensus",
        num_scenarios=len(subproblem_results),
        scenario_ids=scenario_ids,
        objective_value=round(weighted_objective, 6),
        runtime_seconds=round(
            sum(result.stats.runtime_seconds for result in subproblem_results),
            6,
        ),
        variable_count=sum(result.stats.variable_count for result in subproblem_results),
        constraint_count=sum(result.stats.constraint_count for result in subproblem_results),
        oos_total_cost=consensus_metrics.total_cost,
        oos_fill_rate=consensus_metrics.fill_rate,
        oos_stockout_cost=consensus_metrics.stockout_cost,
        ph_iterations=1,
        is_parallel="false",
        industrial_mpi_scaling_claim="false",
        notes=(
            "one-pass serial PH-style consensus prototype; not industrial MPI scaling and not "
            "a replacement for extensive-form SAA"
        ),
    )


def _single_scenario_bundle(
    scenarios: DemandScenarioBundle,
    scenario_id: str,
) -> DemandScenarioBundle:
    headers = [header for header in scenarios.train_scenarios if header.scenario_id == scenario_id]
    if len(headers) != 1:
        raise ValueError(f"expected one train scenario: {scenario_id}")
    return DemandScenarioBundle(
        train_scenarios=headers,
        oos_scenarios=scenarios.oos_scenarios,
        train_probabilities=[ScenarioProbability("train", scenario_id, 1.0)],
        oos_probabilities=scenarios.oos_probabilities,
        demand_rows=[
            row
            for row in scenarios.demand_rows
            if row.set_name == "oos" or row.scenario_id == scenario_id
        ],
        split=scenarios.split,
    )


def _weighted_consensus_plan(
    selected: DemandScenarioBundle,
    subproblem_results: list[SaaResult],
) -> PolicyPlan:
    probabilities = {row.scenario_id: row.probability for row in selected.train_probabilities}
    placement: dict[tuple[str, str], float] = {}
    replenishment: dict[tuple[str, str, str, int], float] = {}
    for result in subproblem_results:
        scenario_id = result.scenario_ids[0]
        probability = probabilities[scenario_id]
        for row in result.plan.placement_rows:
            key = (row.sku_id, row.warehouse_id)
            placement[key] = placement.get(key, 0.0) + probability * row.quantity
        for row in result.plan.replenishment_rows:
            key = (row.sku_id, row.fc_id, row.warehouse_id, row.day)
            replenishment[key] = replenishment.get(key, 0.0) + probability * row.quantity
    return PolicyPlan(
        policy_name="serial_ph_style_consensus",
        placement_rows=[
            PlacementRow(
                policy_name="serial_ph_style_consensus",
                sku_id=sku_id,
                warehouse_id=warehouse_id,
                quantity=round(quantity, 4),
            )
            for (sku_id, warehouse_id), quantity in sorted(placement.items())
            if quantity > 1e-7
        ],
        replenishment_rows=[
            ReplenishmentRow(
                policy_name="serial_ph_style_consensus",
                sku_id=sku_id,
                fc_id=fc_id,
                warehouse_id=warehouse_id,
                day=day,
                quantity=round(quantity, 4),
            )
            for (sku_id, fc_id, warehouse_id, day), quantity in sorted(replenishment.items())
            if quantity > 1e-7
        ],
    )


def _probability_for(scenarios: DemandScenarioBundle, scenario_id: str) -> float:
    for row in scenarios.train_probabilities:
        if row.scenario_id == scenario_id:
            return row.probability
    raise ValueError(f"missing train scenario probability: {scenario_id}")
