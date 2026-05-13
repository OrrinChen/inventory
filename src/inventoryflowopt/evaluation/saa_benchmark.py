"""Same-budget random vs scenario-reduced SAA benchmark."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from statistics import mean, stdev
from typing import Any

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle
from inventoryflowopt.models.extensive_form_saa import SaaResult, solve_random_saa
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
    oos_stockout_rate: float
    sla_penalty_cost: float
    sla_policy: str

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


@dataclass(frozen=True)
class SaaBenchmarkSummaryRow:
    """Aggregated same-budget SAA benchmark row."""

    method: str
    scenario_mode: str
    num_scenarios: int
    run_count: int
    train_scenario_pool: int
    oos_total_cost_mean: float
    oos_total_cost_std: float
    oos_fill_rate_mean: float
    oos_fill_rate_std: float
    oos_stockout_rate_mean: float
    oos_stockout_rate_std: float
    sla_penalty_cost_mean: float
    sla_penalty_cost_std: float
    runtime_seconds_mean: float
    runtime_seconds_std: float
    variable_count_mean: float
    constraint_count_mean: float
    notes: str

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
            "summary_row_count": len(self.summary_rows),
        }

    @property
    def summary_rows(self) -> list[SaaBenchmarkSummaryRow]:
        """Aggregate random controls and reduced SAA into mean/std report rows."""
        return [
            _summary_row("Random SAA", "random", self.num_scenarios, self.rows),
            _summary_row("Scenario-reduced SAA", "reduced", self.num_scenarios, self.rows),
        ]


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
    result: SaaResult,
) -> SaaBenchmarkRow:
    stockout_rate = (
        0.0
        if result.oos_metrics.total_demand == 0
        else result.oos_metrics.shortage_units / result.oos_metrics.total_demand
    )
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
        oos_stockout_rate=round(stockout_rate, 6),
        sla_penalty_cost=_strict_eligibility_sla_penalty(),
        sla_policy="strict_eligibility",
    )


def _summary_row(
    method: str,
    scenario_mode: str,
    num_scenarios: int,
    rows: list[SaaBenchmarkRow],
) -> SaaBenchmarkSummaryRow:
    selected = [row for row in rows if row.scenario_mode == scenario_mode]
    if not selected:
        raise ValueError(f"missing benchmark rows for scenario mode: {scenario_mode}")
    return SaaBenchmarkSummaryRow(
        method=method,
        scenario_mode=scenario_mode,
        num_scenarios=num_scenarios,
        run_count=len(selected),
        train_scenario_pool=selected[0].train_scenario_pool,
        oos_total_cost_mean=_rounded_mean(row.oos_total_cost for row in selected),
        oos_total_cost_std=_rounded_std(row.oos_total_cost for row in selected),
        oos_fill_rate_mean=_rounded_mean(row.oos_fill_rate for row in selected),
        oos_fill_rate_std=_rounded_std(row.oos_fill_rate for row in selected),
        oos_stockout_rate_mean=_rounded_mean(row.oos_stockout_rate for row in selected),
        oos_stockout_rate_std=_rounded_std(row.oos_stockout_rate for row in selected),
        sla_penalty_cost_mean=_rounded_mean(row.sla_penalty_cost for row in selected),
        sla_penalty_cost_std=_rounded_std(row.sla_penalty_cost for row in selected),
        runtime_seconds_mean=_rounded_mean(row.runtime_seconds for row in selected),
        runtime_seconds_std=_rounded_std(row.runtime_seconds for row in selected),
        variable_count_mean=_rounded_mean(row.variable_count for row in selected),
        constraint_count_mean=_rounded_mean(row.constraint_count for row in selected),
        notes=(
            "mean/std over random seeds"
            if scenario_mode == "random"
            else "single deterministic reduced-scenario run"
        ),
    )


def _strict_eligibility_sla_penalty() -> float:
    # The Phase 6 model only permits eligible warehouse-region fulfillment arcs. SLA violations are
    # forbidden by construction here, so the realized penalty is a computed structural zero rather
    # than a missing metric. Phase 8 diagnostics can add soft SLA-violation penalties.
    return 0.0


def _rounded_mean(values) -> float:
    return round(float(mean(list(values))), 6)


def _rounded_std(values) -> float:
    value_list = list(values)
    if len(value_list) <= 1:
        return 0.0
    return round(float(stdev(value_list)), 6)
