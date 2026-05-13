"""Same-budget random vs scenario-reduced SAA benchmark."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.models.extensive_form_saa import solve_random_saa
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
from inventoryflowopt.scenarios.scenario_reduction import reduce_train_scenarios_by_clustering


@dataclass(frozen=True)
class SaaBenchmarkRow:
    """One same-budget SAA benchmark result row."""

    method: str
    scenario_mode: str
    random_seed: int | str
    num_scenarios: int
    train_scenario_pool: int
    solver_name: str
    termination_condition: str
    objective_value: float
    runtime_seconds: float
    variable_count: int
    constraint_count: int
    oos_total_cost: float
    oos_fill_rate: float
    oos_stockout_cost: float
    oos_shortage_units: float
    sla_penalty_cost: float

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class SaaBenchmarkResult:
    """Same-budget SAA benchmark rows and metadata."""

    rows: list[SaaBenchmarkRow]
    num_scenarios: int
    random_control_runs: int
    reduced_runs: int

    def summary(self) -> dict[str, Any]:
        """Return a CLI-friendly summary."""
        return {
            "num_scenarios": self.num_scenarios,
            "random_control_runs": self.random_control_runs,
            "reduced_runs": self.reduced_runs,
            "row_count": len(self.rows),
        }


def run_same_budget_saa_benchmark(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    random_seeds: list[int],
    solver_name: str = "highs",
    time_limit_seconds: int = 60,
) -> SaaBenchmarkResult:
    """Run repeated random SAA-N controls and one reduced SAA-N with the same N."""
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if not random_seeds:
        raise ValueError("random_seeds must not be empty")

    rows: list[SaaBenchmarkRow] = []
    train_pool = len(scenarios.train_scenarios)
    for seed in random_seeds:
        selected = select_random_train_scenarios(
            scenarios,
            scenario_count=scenario_count,
            seed=seed,
        )
        result = solve_random_saa(
            network,
            selected,
            scenario_count=scenario_count,
            solver_name=solver_name,
            time_limit_seconds=time_limit_seconds,
            scenario_mode="random",
        )
        rows.append(
            _benchmark_row(
                method="Random SAA",
                scenario_mode=result.scenario_mode,
                random_seed=seed,
                train_pool=train_pool,
                result=result,
            )
        )

    reduced = reduce_train_scenarios_by_clustering(scenarios, scenario_count=scenario_count)
    reduced_result = solve_random_saa(
        network,
        reduced,
        scenario_count=scenario_count,
        solver_name=solver_name,
        time_limit_seconds=time_limit_seconds,
        scenario_mode="reduced",
    )
    rows.append(
        _benchmark_row(
            method="Scenario-reduced SAA",
            scenario_mode=reduced_result.scenario_mode,
            random_seed="",
            train_pool=train_pool,
            result=reduced_result,
        )
    )
    return SaaBenchmarkResult(
        rows=rows,
        num_scenarios=scenario_count,
        random_control_runs=len(random_seeds),
        reduced_runs=1,
    )


def _benchmark_row(
    *,
    method: str,
    scenario_mode: str,
    random_seed: int | str,
    train_pool: int,
    result,
) -> SaaBenchmarkRow:
    # Phase 6 enforces SLA eligibility in the model; separate OOS SLA-penalty accounting is
    # deferred until the diagnostics phase.
    return SaaBenchmarkRow(
        method=method,
        scenario_mode=scenario_mode,
        random_seed=random_seed,
        num_scenarios=result.num_scenarios,
        train_scenario_pool=train_pool,
        solver_name=result.stats.solver_name,
        termination_condition=result.stats.termination_condition,
        objective_value=result.stats.objective_value,
        runtime_seconds=result.stats.runtime_seconds,
        variable_count=result.stats.variable_count,
        constraint_count=result.stats.constraint_count,
        oos_total_cost=result.oos_metrics.total_cost,
        oos_fill_rate=result.oos_metrics.fill_rate,
        oos_stockout_cost=result.oos_metrics.stockout_cost,
        oos_shortage_units=result.oos_metrics.shortage_units,
        sla_penalty_cost=0.0,
    )
