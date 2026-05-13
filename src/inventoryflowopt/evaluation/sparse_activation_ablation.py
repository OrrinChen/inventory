"""Dense-vs-sparse SKU-warehouse activation ablation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.models.extensive_form_saa import SaaResult, solve_random_saa
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
from inventoryflowopt.scenarios.scenario_reduction import reduce_train_scenarios_by_clustering


@dataclass(frozen=True)
class SparseActivationAblationRow:
    """One dense or sparse SAA run for the same scenario set."""

    method: str
    scenario_mode: str
    activation_mode: str
    activation_top_k: int
    scenario_ids: str
    num_scenarios: int
    train_scenario_pool: int
    solver_name: str
    termination_condition: str
    objective_value: float
    build_time_seconds: float
    solve_time_seconds: float
    variable_count: int
    constraint_count: int
    candidate_fulfillment_arc_count: int
    active_fulfillment_arc_count: int
    active_warehouse_count: int
    oos_total_cost: float
    oos_fill_rate: float
    oos_stockout_cost: float
    oos_shortage_units: float
    oos_stockout_rate: float

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class SparseActivationSummaryRow:
    """Dense-vs-sparse model-size and OOS degradation summary."""

    comparison: str
    scenario_mode: str
    num_scenarios: int
    activation_top_k: int
    scenario_ids: str
    variable_reduction_pct: float
    constraint_reduction_pct: float
    build_time_reduction_pct: float
    solve_time_reduction_pct: float
    fulfillment_arc_reduction_pct: float
    active_warehouse_reduction_pct: float
    oos_cost_change_pct: float
    fill_rate_change: float
    fill_rate_degradation: float
    notes: str

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class SparseActivationAblationResult:
    """Dense and sparse ablation rows plus summary."""

    rows: list[SparseActivationAblationRow]
    summary_row: SparseActivationSummaryRow

    def summary(self) -> dict[str, Any]:
        """Return a CLI-friendly summary."""
        dense = next(row for row in self.rows if row.activation_mode == "dense")
        sparse = next(row for row in self.rows if row.activation_mode == "sparse")
        return {
            "scenario_mode": self.summary_row.scenario_mode,
            "num_scenarios": self.summary_row.num_scenarios,
            "activation_top_k": self.summary_row.activation_top_k,
            "dense_scenario_ids": dense.scenario_ids,
            "sparse_scenario_ids": sparse.scenario_ids,
            "row_count": len(self.rows),
            "summary_row_count": 1,
            "variable_reduction_pct": self.summary_row.variable_reduction_pct,
            "constraint_reduction_pct": self.summary_row.constraint_reduction_pct,
            "oos_cost_change_pct": self.summary_row.oos_cost_change_pct,
            "fill_rate_degradation": self.summary_row.fill_rate_degradation,
        }


def run_sparse_activation_ablation(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    scenario_mode: str = "random",
    selection_seed: int = 42,
    activation_top_k: int = 1,
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
) -> SparseActivationAblationResult:
    """Run dense and sparse SAA on the same selected scenario set."""
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if scenario_mode == "random":
        selected = select_random_train_scenarios(
            scenarios,
            scenario_count=scenario_count,
            seed=selection_seed,
        )
    elif scenario_mode == "reduced":
        selected = reduce_train_scenarios_by_clustering(
            scenarios,
            scenario_count=scenario_count,
        )
    else:
        raise ValueError("scenario_mode must be 'random' or 'reduced'")

    dense = solve_random_saa(
        network,
        selected,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode=scenario_mode,
        activation_mode="dense",
        activation_top_k=activation_top_k,
    )
    sparse = solve_random_saa(
        network,
        selected,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode=scenario_mode,
        activation_mode="sparse",
        activation_top_k=activation_top_k,
    )
    if dense.scenario_ids != sparse.scenario_ids:
        raise ValueError("dense and sparse activation did not use the same scenario set")

    rows = [
        _ablation_row("Dense SAA", dense, train_scenario_pool=len(scenarios.train_scenarios)),
        _ablation_row("Sparse SAA", sparse, train_scenario_pool=len(scenarios.train_scenarios)),
    ]
    return SparseActivationAblationResult(rows=rows, summary_row=_summary_row(rows))


def _ablation_row(
    method: str,
    result: SaaResult,
    *,
    train_scenario_pool: int,
) -> SparseActivationAblationRow:
    stockout_rate = (
        0.0
        if result.oos_metrics.total_demand == 0
        else result.oos_metrics.shortage_units / result.oos_metrics.total_demand
    )
    return SparseActivationAblationRow(
        method=method,
        scenario_mode=result.scenario_mode,
        activation_mode=result.activation_mode,
        activation_top_k=result.activation_top_k,
        scenario_ids=",".join(result.scenario_ids),
        num_scenarios=result.num_scenarios,
        train_scenario_pool=train_scenario_pool,
        solver_name=result.stats.solver_name,
        termination_condition=result.stats.termination_condition,
        objective_value=result.stats.objective_value,
        build_time_seconds=result.build_time_seconds,
        solve_time_seconds=result.stats.runtime_seconds,
        variable_count=result.stats.variable_count,
        constraint_count=result.stats.constraint_count,
        candidate_fulfillment_arc_count=result.candidate_fulfillment_arc_count,
        active_fulfillment_arc_count=result.active_fulfillment_arc_count,
        active_warehouse_count=result.active_warehouse_count,
        oos_total_cost=result.oos_metrics.total_cost,
        oos_fill_rate=result.oos_metrics.fill_rate,
        oos_stockout_cost=result.oos_metrics.stockout_cost,
        oos_shortage_units=result.oos_metrics.shortage_units,
        oos_stockout_rate=round(stockout_rate, 6),
    )


def _summary_row(rows: list[SparseActivationAblationRow]) -> SparseActivationSummaryRow:
    dense = next(row for row in rows if row.activation_mode == "dense")
    sparse = next(row for row in rows if row.activation_mode == "sparse")
    fill_rate_change = round(sparse.oos_fill_rate - dense.oos_fill_rate, 6)
    return SparseActivationSummaryRow(
        comparison="dense_vs_sparse",
        scenario_mode=dense.scenario_mode,
        num_scenarios=dense.num_scenarios,
        activation_top_k=sparse.activation_top_k,
        scenario_ids=dense.scenario_ids,
        variable_reduction_pct=_reduction_pct(dense.variable_count, sparse.variable_count),
        constraint_reduction_pct=_reduction_pct(dense.constraint_count, sparse.constraint_count),
        build_time_reduction_pct=_reduction_pct(
            dense.build_time_seconds,
            sparse.build_time_seconds,
        ),
        solve_time_reduction_pct=_reduction_pct(
            dense.solve_time_seconds,
            sparse.solve_time_seconds,
        ),
        fulfillment_arc_reduction_pct=_reduction_pct(
            dense.active_fulfillment_arc_count,
            sparse.active_fulfillment_arc_count,
        ),
        active_warehouse_reduction_pct=_reduction_pct(
            dense.active_warehouse_count,
            sparse.active_warehouse_count,
        ),
        oos_cost_change_pct=max(
            0.0,
            round(
                100 * (sparse.oos_total_cost - dense.oos_total_cost) / dense.oos_total_cost,
                6,
            )
            if dense.oos_total_cost
            else 0.0,
        ),
        fill_rate_change=fill_rate_change,
        fill_rate_degradation=max(0.0, -fill_rate_change),
        notes="dense and sparse SAA solved with the same scenario set and solver",
    )


def _reduction_pct(dense_value: float, sparse_value: float) -> float:
    if dense_value == 0:
        return 0.0
    return round(100 * (dense_value - sparse_value) / dense_value, 6)
