"""Progressive Hedging and mpi-sppy integration for tiny InventoryFlowOpt instances.

The serial runner implements a real multi-round PH loop with quadratic proximal terms. It is
intended for tiny/small validation and method comparison, not industrial MPI scaling.
"""

from __future__ import annotations

import csv
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pyomo.environ as pyo

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle, ScenarioProbability
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.models.extensive_form_saa import SaaResult, build_saa_model, solve_random_saa
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.schema import PlacementRow, PolicyPlan, ReplenishmentRow
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
from inventoryflowopt.solvers.ph_prototype import PhPrototypeRow

FirstStageValues = dict[str, float]


@dataclass(frozen=True)
class PhIterationRow:
    """One serial Progressive Hedging iteration summary."""

    iteration: int
    scenario_count: int
    scenario_ids: str
    rho: float
    weighted_original_objective: float
    weighted_ph_objective: float
    primal_residual: float
    max_deviation: float
    solved_subproblems: int
    runtime_seconds: float
    convergence_met: str

    def to_row(self) -> dict[str, Any]:
        """Return a CSV-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class ProgressiveHedgingComparison:
    """Extensive-form reference plus serial Progressive Hedging output."""

    rows: list[PhPrototypeRow]
    iteration_rows: list[PhIterationRow]

    @property
    def extensive_form_row(self) -> PhPrototypeRow:
        """Return the extensive-form comparison row."""
        return next(row for row in self.rows if row.method == "extensive_form_saa")

    @property
    def ph_row(self) -> PhPrototypeRow:
        """Return the serial Progressive Hedging comparison row."""
        return next(row for row in self.rows if row.method in {"progressive_hedging", "mpisppy_ph"})

    def summary(self) -> dict[str, Any]:
        """Return a CLI-friendly summary."""
        return {
            "num_scenarios": self.extensive_form_row.num_scenarios,
            "scenario_ids": self.extensive_form_row.scenario_ids,
            "row_count": len(self.rows),
            "iteration_rows": len(self.iteration_rows),
            "industrial_mpi_scaling_claim": "false",
            "ef_oos_total_cost": self.extensive_form_row.oos_total_cost,
            "ph_oos_total_cost": self.ph_row.oos_total_cost,
            "ph_iterations": self.ph_row.ph_iterations,
        }


@dataclass(frozen=True)
class _SubproblemSolution:
    scenario_id: str
    probability: float
    values: FirstStageValues
    original_objective: float
    ph_objective: float
    runtime_seconds: float
    variable_count: int
    constraint_count: int


def create_mpisppy_inventory_scenario(
    scenario_name: str,
    *,
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    scenario_count: int,
    activation_mode: str = "dense",
    activation_top_k: int = 1,
) -> pyo.ConcreteModel:
    """Create an mpi-sppy-compatible Pyomo scenario model with ROOT nonants.

    This function follows mpi-sppy's expected `scenario_creator` contract: each returned model has
    `_mpisppy_node_list` with one `ROOT` node and `_mpisppy_probability`. Importing mpi-sppy is
    deferred so normal CI can still run without a working MPI runtime.
    """
    try:
        import mpisppy.utils.sputils as sputils
    except Exception as exc:  # pragma: no cover - exercised only when MPI runtime is absent.
        raise RuntimeError(
            "mpi-sppy scenario creation requires mpi-sppy, mpi4py, and a working MPI runtime"
        ) from exc

    selected = _single_scenario_bundle(scenarios, scenario_name)
    model_data = build_saa_model(
        network,
        selected,
        scenario_count=1,
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
    )
    model = model_data.model
    model.FirstStageCost = pyo.Expression(expr=_first_stage_cost_expression(model, network))
    sputils.attach_root_node(model, model.FirstStageCost, _first_stage_variables(model))
    model._mpisppy_probability = _probability_for(scenarios, scenario_name)
    model._inventoryflowopt_scenario_count = scenario_count
    return model


def run_progressive_hedging_comparison(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    selection_seed: int,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
    rho: float = 1.0,
    max_iterations: int = 3,
    convergence_threshold: float = 1e-4,
    activation_mode: str = "dense",
    activation_top_k: int = 1,
) -> ProgressiveHedgingComparison:
    """Compare extensive-form SAA against serial multi-round Progressive Hedging."""
    if rho <= 0:
        raise ValueError("rho must be positive")
    if max_iterations < 1:
        raise ValueError("max_iterations must be at least 1")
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
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
    )
    scenario_ids = [header.scenario_id for header in selected.train_scenarios]
    scenario_id_text = ",".join(scenario_ids)
    probabilities = {row.scenario_id: row.probability for row in selected.train_probabilities}

    started_at = time.perf_counter()
    solutions = [
        _solve_ph_subproblem(
            network,
            selected,
            scenario_id=scenario_id,
            solver_name=solver_name,
            time_limit_seconds=time_limit_seconds,
            weights=None,
            consensus=None,
            rho=rho,
            activation_mode=activation_mode,
            activation_top_k=activation_top_k,
        )
        for scenario_id in scenario_ids
    ]
    consensus = _weighted_consensus(probabilities, solutions)
    weights = {scenario_id: {key: 0.0 for key in consensus} for scenario_id in scenario_ids}
    iteration_rows = [
        _iteration_row(
            0,
            scenario_ids,
            rho,
            probabilities,
            solutions,
            consensus,
            time.perf_counter() - started_at,
            convergence_threshold,
        )
    ]

    performed_iterations = 0
    for iteration in range(1, max_iterations + 1):
        iteration_started_at = time.perf_counter()
        solutions = [
            _solve_ph_subproblem(
                network,
                selected,
                scenario_id=scenario_id,
                solver_name=solver_name,
                time_limit_seconds=time_limit_seconds,
                weights=weights[scenario_id],
                consensus=consensus,
                rho=rho,
                activation_mode=activation_mode,
                activation_top_k=activation_top_k,
            )
            for scenario_id in scenario_ids
        ]
        consensus = _weighted_consensus(probabilities, solutions)
        for solution in solutions:
            scenario_weights = weights[solution.scenario_id]
            for key, value in solution.values.items():
                scenario_weights[key] += rho * (value - consensus.get(key, 0.0))
        row = _iteration_row(
            iteration,
            scenario_ids,
            rho,
            probabilities,
            solutions,
            consensus,
            time.perf_counter() - iteration_started_at,
            convergence_threshold,
        )
        iteration_rows.append(row)
        performed_iterations = iteration
        if row.convergence_met == "true":
            break

    plan = _plan_from_consensus(consensus)
    metrics = evaluate_policy_oos(network, selected, plan)
    total_runtime = round(sum(row.runtime_seconds for row in iteration_rows), 6)
    total_variables = sum(solution.variable_count for solution in solutions)
    total_constraints = sum(solution.constraint_count for solution in solutions)
    rows = [
        _extensive_form_row(extensive_form, scenario_ids=scenario_id_text),
        PhPrototypeRow(
            method="progressive_hedging",
            num_scenarios=scenario_count,
            scenario_ids=scenario_id_text,
            objective_value=round(
                sum(probabilities[s.scenario_id] * s.original_objective for s in solutions),
                6,
            ),
            runtime_seconds=total_runtime,
            variable_count=total_variables,
            constraint_count=total_constraints,
            oos_total_cost=metrics.total_cost,
            oos_fill_rate=metrics.fill_rate,
            oos_stockout_cost=metrics.stockout_cost,
            ph_iterations=performed_iterations,
            is_parallel="false",
            industrial_mpi_scaling_claim="false",
            notes=(
                "serial multi-round quadratic PH with ROOT nonanticipative placement and "
                "replenishment variables; not industrial MPI scaling"
            ),
        ),
    ]
    return ProgressiveHedgingComparison(rows=rows, iteration_rows=iteration_rows)


def run_mpisppy_ph_comparison(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    selection_seed: int,
    solver_name: str = "highs",
    rho: float = 1.0,
    max_iterations: int = 3,
    convergence_threshold: float = 1e-4,
    activation_mode: str = "dense",
    activation_top_k: int = 1,
) -> ProgressiveHedgingComparison:
    """Run mpi-sppy's PH backend on the inventory scenario creator.

    This is a guarded optional backend. It requires `mpi-sppy`, `mpi4py`, a working MPI runtime,
    and a solver name that mpi-sppy can call through Pyomo.
    """
    try:
        from mpisppy.opt.ph import PH
    except Exception as exc:  # pragma: no cover - depends on local MPI runtime.
        raise RuntimeError("mpi-sppy PH requires mpi-sppy, mpi4py, and an MPI runtime") from exc

    selected = select_random_train_scenarios(
        scenarios,
        scenario_count=scenario_count,
        seed=selection_seed,
    )
    extensive_form = solve_random_saa(
        network,
        selected,
        scenario_count=scenario_count,
        solver_name="highs",
        time_limit_seconds=60,
        scenario_mode="random",
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
    )
    scenario_ids = [header.scenario_id for header in selected.train_scenarios]
    options = {
        "solver_name": solver_name,
        "PHIterLimit": max_iterations,
        "defaultPHrho": rho,
        "convthresh": convergence_threshold,
        "verbose": False,
        "display_progress": False,
        "display_timing": False,
        "iter0_solver_options": {},
        "iterk_solver_options": {},
        "bundles_per_rank": 0,
    }

    def scenario_creator(scenario_name: str):
        return create_mpisppy_inventory_scenario(
            scenario_name,
            network=network,
            scenarios=selected,
            scenario_count=scenario_count,
            activation_mode=activation_mode,
            activation_top_k=activation_top_k,
        )

    started_at = time.perf_counter()
    ph = PH(options, scenario_ids, scenario_creator, scenario_denouement=None)
    conv, expected_objective, trivial_bound = ph.ph_main()
    runtime_seconds = round(time.perf_counter() - started_at, 6)
    consensus = _plan_from_mpisppy_xbars(ph)
    metrics = evaluate_policy_oos(network, selected, consensus)
    scenario_id_text = ",".join(scenario_ids)
    rows = [
        _extensive_form_row(extensive_form, scenario_ids=scenario_id_text),
        PhPrototypeRow(
            method="mpisppy_ph",
            num_scenarios=scenario_count,
            scenario_ids=scenario_id_text,
            objective_value=round(float(expected_objective or 0.0), 6),
            runtime_seconds=runtime_seconds,
            variable_count=0,
            constraint_count=0,
            oos_total_cost=metrics.total_cost,
            oos_fill_rate=metrics.fill_rate,
            oos_stockout_cost=metrics.stockout_cost,
            ph_iterations=max_iterations,
            is_parallel="true",
            industrial_mpi_scaling_claim="false",
            notes=(
                "mpi-sppy PH backend over InventoryFlowOpt scenario_creator; local run only, "
                f"conv={conv}, trivial_bound={trivial_bound}, no cluster-scale claim"
            ),
        ),
    ]
    history = [
        PhIterationRow(
            iteration=max_iterations,
            scenario_count=scenario_count,
            scenario_ids=scenario_id_text,
            rho=rho,
            weighted_original_objective=round(float(expected_objective or 0.0), 6),
            weighted_ph_objective=round(float(expected_objective or 0.0), 6),
            primal_residual=round(float(conv or 0.0), 8),
            max_deviation=round(float(conv or 0.0), 8),
            solved_subproblems=scenario_count,
            runtime_seconds=runtime_seconds,
            convergence_met="true" if float(conv or 0.0) <= convergence_threshold else "false",
        )
    ]
    return ProgressiveHedgingComparison(rows=rows, iteration_rows=history)


def write_ph_iteration_history(
    rows: list[PhIterationRow],
    output_dir: str | Path,
    *,
    filename: str = "ph_iteration_history.csv",
) -> Path:
    """Write serial PH iteration history rows."""
    if not rows:
        raise ValueError("cannot write empty PH iteration history")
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


def _plan_from_mpisppy_xbars(ph) -> PolicyPlan:
    try:
        scenario = next(iter(ph.local_scenarios.values()))
    except StopIteration as exc:  # pragma: no cover - defensive for mpi-sppy internals.
        raise RuntimeError("mpi-sppy PH did not expose local scenarios") from exc
    placement_rows: list[PlacementRow] = []
    replenishment_rows: list[ReplenishmentRow] = []
    for node in scenario._mpisppy_node_list:
        for index, var in enumerate(node.nonant_vardata_list):
            quantity = float(pyo.value(scenario._mpisppy_model.xbars[(node.name, index)]))
            if quantity <= 1e-7:
                continue
            name = var.name
            if name.startswith("place["):
                sku_id, warehouse_id = _parse_var_indices(name, "place")
                placement_rows.append(
                    PlacementRow(
                        policy_name="mpisppy_ph",
                        sku_id=sku_id,
                        warehouse_id=warehouse_id,
                        quantity=round(quantity, 4),
                    )
                )
            elif name.startswith("replenish["):
                sku_id, fc_id, warehouse_id, day = _parse_var_indices(name, "replenish")
                replenishment_rows.append(
                    ReplenishmentRow(
                        policy_name="mpisppy_ph",
                        sku_id=sku_id,
                        fc_id=fc_id,
                        warehouse_id=warehouse_id,
                        day=int(day),
                        quantity=round(quantity, 4),
                    )
                )
    return PolicyPlan(
        policy_name="mpisppy_ph",
        placement_rows=placement_rows,
        replenishment_rows=replenishment_rows,
    )


def _parse_var_indices(name: str, var_name: str) -> list[str]:
    prefix = f"{var_name}["
    if not name.startswith(prefix) or not name.endswith("]"):
        raise ValueError(f"cannot parse Pyomo variable name: {name}")
    return [part.strip() for part in name[len(prefix) : -1].split(",")]


def _solve_ph_subproblem(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_id: str,
    solver_name: str,
    time_limit_seconds: int,
    weights: FirstStageValues | None,
    consensus: FirstStageValues | None,
    rho: float,
    activation_mode: str,
    activation_top_k: int,
) -> _SubproblemSolution:
    if solver_name != "highs":
        raise ValueError("Progressive Hedging only supports the open-source 'highs' solver")
    single = _single_scenario_bundle(scenarios, scenario_id)
    model_data = build_saa_model(
        network,
        single,
        scenario_count=1,
        activation_mode=activation_mode,
        activation_top_k=activation_top_k,
    )
    model = model_data.model
    if weights is not None and consensus is not None:
        base_expr = model.objective.expr
        penalty = sum(
            weights.get(key, 0.0) * var + 0.5 * rho * (var - consensus.get(key, 0.0)) ** 2
            for key, var in _first_stage_var_items(model)
        )
        model.objective.deactivate()
        model.ph_objective = pyo.Objective(expr=base_expr + penalty, sense=pyo.minimize)
    solver = pyo.SolverFactory("highs")
    solver.options["time_limit"] = time_limit_seconds
    started_at = time.perf_counter()
    result = solver.solve(model)
    termination = str(result.solver.termination_condition).lower()
    if "optimal" not in termination and "feasible" not in termination:
        raise RuntimeError(f"PH subproblem {scenario_id} solve failed: {termination}")
    runtime_seconds = time.perf_counter() - started_at
    objective = model.ph_objective if hasattr(model, "ph_objective") else model.objective
    return _SubproblemSolution(
        scenario_id=scenario_id,
        probability=_probability_for(scenarios, scenario_id),
        values={key: round(float(pyo.value(var)), 8) for key, var in _first_stage_var_items(model)},
        original_objective=round(float(pyo.value(model.objective.expr)), 6),
        ph_objective=round(float(pyo.value(objective.expr)), 6),
        runtime_seconds=round(runtime_seconds, 6),
        variable_count=sum(1 for _ in model.component_data_objects(pyo.Var)),
        constraint_count=sum(1 for _ in model.component_data_objects(pyo.Constraint, active=True)),
    )


def _iteration_row(
    iteration: int,
    scenario_ids: list[str],
    rho: float,
    probabilities: dict[str, float],
    solutions: list[_SubproblemSolution],
    consensus: FirstStageValues,
    runtime_seconds: float,
    convergence_threshold: float,
) -> PhIterationRow:
    residual = _primal_residual(probabilities, solutions, consensus)
    return PhIterationRow(
        iteration=iteration,
        scenario_count=len(scenario_ids),
        scenario_ids=",".join(scenario_ids),
        rho=rho,
        weighted_original_objective=round(
            sum(probabilities[s.scenario_id] * s.original_objective for s in solutions),
            6,
        ),
        weighted_ph_objective=round(
            sum(probabilities[s.scenario_id] * s.ph_objective for s in solutions),
            6,
        ),
        primal_residual=round(residual, 8),
        max_deviation=round(_max_deviation(solutions, consensus), 8),
        solved_subproblems=len(solutions),
        runtime_seconds=round(runtime_seconds, 6),
        convergence_met="true" if residual <= convergence_threshold else "false",
    )


def _weighted_consensus(
    probabilities: dict[str, float],
    solutions: list[_SubproblemSolution],
) -> FirstStageValues:
    consensus: FirstStageValues = {}
    for solution in solutions:
        probability = probabilities[solution.scenario_id]
        for key, value in solution.values.items():
            consensus[key] = consensus.get(key, 0.0) + probability * value
    return consensus


def _primal_residual(
    probabilities: dict[str, float],
    solutions: list[_SubproblemSolution],
    consensus: FirstStageValues,
) -> float:
    weighted_square_sum = 0.0
    for solution in solutions:
        probability = probabilities[solution.scenario_id]
        for key, value in solution.values.items():
            weighted_square_sum += probability * (value - consensus.get(key, 0.0)) ** 2
    return math.sqrt(weighted_square_sum)


def _max_deviation(solutions: list[_SubproblemSolution], consensus: FirstStageValues) -> float:
    if not solutions:
        return 0.0
    return max(
        abs(value - consensus.get(key, 0.0))
        for solution in solutions
        for key, value in solution.values.items()
    )


def _plan_from_consensus(consensus: FirstStageValues) -> PolicyPlan:
    placement_rows: list[PlacementRow] = []
    replenishment_rows: list[ReplenishmentRow] = []
    for key, quantity in sorted(consensus.items()):
        if quantity <= 1e-7:
            continue
        parts = key.split("|")
        if parts[0] == "place":
            _kind, sku_id, warehouse_id = parts
            placement_rows.append(
                PlacementRow(
                    policy_name="progressive_hedging",
                    sku_id=sku_id,
                    warehouse_id=warehouse_id,
                    quantity=round(quantity, 4),
                )
            )
        elif parts[0] == "replenish":
            _kind, sku_id, fc_id, warehouse_id, day = parts
            replenishment_rows.append(
                ReplenishmentRow(
                    policy_name="progressive_hedging",
                    sku_id=sku_id,
                    fc_id=fc_id,
                    warehouse_id=warehouse_id,
                    day=int(day),
                    quantity=round(quantity, 4),
                )
            )
    return PolicyPlan(
        policy_name="progressive_hedging",
        placement_rows=placement_rows,
        replenishment_rows=replenishment_rows,
    )


def _first_stage_variables(model: pyo.ConcreteModel) -> list[pyo.Var]:
    return [var for _key, var in _first_stage_var_items(model)]


def _first_stage_var_items(model: pyo.ConcreteModel):
    for sku_id in model.SKU:
        for warehouse_id in model.WAREHOUSE:
            yield f"place|{sku_id}|{warehouse_id}", model.place[sku_id, warehouse_id]
    for sku_id in model.SKU:
        for fc_id in model.FC:
            for warehouse_id in model.WAREHOUSE:
                for period in model.PERIOD:
                    yield (
                        f"replenish|{sku_id}|{fc_id}|{warehouse_id}|{int(period)}",
                        model.replenish[sku_id, fc_id, warehouse_id, period],
                    )


def _first_stage_cost_expression(
    model: pyo.ConcreteModel,
    network: SyntheticNetwork,
):
    sku_volume = {sku.sku_id: sku.volume for sku in network.skus}
    lane_cost = {
        (lane.fc_id, lane.warehouse_id, lane.day): lane.replenishment_cost
        for lane in network.replenishment_lanes
    }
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
    return placement_cost + replenishment_cost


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


def _probability_for(scenarios: DemandScenarioBundle, scenario_id: str) -> float:
    for row in scenarios.train_probabilities:
        if row.scenario_id == scenario_id:
            return row.probability
    raise ValueError(f"missing train scenario probability: {scenario_id}")
