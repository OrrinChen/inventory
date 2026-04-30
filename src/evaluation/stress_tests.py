from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

from src.inventory.cost_model import CostConfig
from src.inventory.policies import (
    ForecastOrderUpToPolicy,
    NewsvendorQuantilePolicy,
)
from src.inventory.simulator import (
    InventorySimulationConfig,
    PolicyComparisonResult,
    simulate_policy_set,
)


@dataclass(frozen=True)
class DemandShock:
    """Deterministic demand perturbation used for stress tests."""

    name: str
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    multiplier: float
    demand_column: str = "demand"
    date_column: str = "date"

    def __post_init__(self) -> None:
        if self.multiplier < 0:
            raise ValueError("shock multiplier must be non-negative")
        if pd.Timestamp(self.end_date) < pd.Timestamp(self.start_date):
            raise ValueError("shock end_date must be on or after start_date")


def load_cost_scenarios(path: Path) -> dict[str, CostConfig]:
    """Load named cost scenarios from YAML."""
    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if not isinstance(config, Mapping):
        raise ValueError("cost scenario config must be a mapping")

    raw_scenarios = config.get("scenarios", {})
    if not isinstance(raw_scenarios, Mapping):
        raise ValueError("cost scenario config must contain a scenarios mapping")

    scenarios: dict[str, CostConfig] = {}
    for name, values in raw_scenarios.items():
        if not isinstance(values, Mapping):
            raise ValueError(f"cost scenario must be a mapping: {name}")
        scenarios[str(name)] = CostConfig(
            holding_cost_per_unit=float(values["holding_cost_per_unit"]),
            stockout_cost_per_unit=float(values["stockout_cost_per_unit"]),
            ordering_cost_per_order=float(values.get("ordering_cost_per_order", 0.0)),
        )
    return scenarios


def run_cost_scenarios(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    scenario_path: Path,
    scenario_names: Iterable[str] | None = None,
    initial_inventory: float = 0.0,
    lead_time_days: int = 1,
) -> PolicyComparisonResult:
    """Evaluate policies across named holding/stockout cost scenarios."""
    scenarios = load_cost_scenarios(scenario_path)
    selected_names = list(scenario_names or scenarios.keys())
    daily_frames = []
    summary_frames = []

    for scenario_name in selected_names:
        if scenario_name not in scenarios:
            raise ValueError(f"unknown cost scenario: {scenario_name}")
        costs = scenarios[scenario_name]
        config = InventorySimulationConfig(
            initial_inventory=initial_inventory,
            lead_time_days=lead_time_days,
        )
        comparison = simulate_policy_set(demand, forecast, policies, config, costs)
        daily_frames.append(_annotate(comparison.daily, scenario=scenario_name))
        summary = _annotate(comparison.summary, scenario=scenario_name)
        summary["holding_cost_per_unit"] = costs.holding_cost_per_unit
        summary["stockout_cost_per_unit"] = costs.stockout_cost_per_unit
        summary["cost_ratio"] = _cost_ratio(costs)
        summary_frames.append(summary)

    return PolicyComparisonResult(
        daily=pd.concat(daily_frames, ignore_index=True),
        summary=pd.concat(summary_frames, ignore_index=True),
    )


def run_lead_time_sensitivity(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    lead_time_days: Iterable[int],
    initial_inventory: float,
    holding_cost_per_unit: float,
    stockout_cost_per_unit: float,
) -> PolicyComparisonResult:
    """Evaluate policy performance across lead-time assumptions."""
    costs = CostConfig(
        holding_cost_per_unit=holding_cost_per_unit,
        stockout_cost_per_unit=stockout_cost_per_unit,
    )
    daily_frames = []
    summary_frames = []

    for lead_time in lead_time_days:
        config = InventorySimulationConfig(
            initial_inventory=initial_inventory,
            lead_time_days=int(lead_time),
        )
        comparison = simulate_policy_set(demand, forecast, policies, config, costs)
        daily_frames.append(_annotate(comparison.daily, lead_time_days=int(lead_time)))
        summary = _annotate(comparison.summary, lead_time_days=int(lead_time))
        summary_frames.append(summary)

    return PolicyComparisonResult(
        daily=pd.concat(daily_frames, ignore_index=True),
        summary=pd.concat(summary_frames, ignore_index=True),
    )


def run_demand_shock_tests(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    shocks: Iterable[DemandShock],
    initial_inventory: float,
    lead_time_days: int,
    holding_cost_per_unit: float,
    stockout_cost_per_unit: float,
) -> PolicyComparisonResult:
    """Compare baseline demand against explicitly shocked demand scenarios."""
    costs = CostConfig(
        holding_cost_per_unit=holding_cost_per_unit,
        stockout_cost_per_unit=stockout_cost_per_unit,
    )
    config = InventorySimulationConfig(
        initial_inventory=initial_inventory,
        lead_time_days=lead_time_days,
    )
    daily_frames = []
    summary_frames = []

    baseline = simulate_policy_set(demand, forecast, policies, config, costs)
    daily_frames.append(_annotate(baseline.daily, stress_test="baseline"))
    summary_frames.append(_annotate(baseline.summary, stress_test="baseline"))

    for shock in shocks:
        shocked_demand = apply_demand_shock(demand, shock)
        comparison = simulate_policy_set(shocked_demand, forecast, policies, config, costs)
        daily_frames.append(_annotate(comparison.daily, stress_test=shock.name))
        summary_frames.append(_annotate(comparison.summary, stress_test=shock.name))

    return PolicyComparisonResult(
        daily=pd.concat(daily_frames, ignore_index=True),
        summary=pd.concat(summary_frames, ignore_index=True),
    )


def apply_demand_shock(demand: pd.DataFrame, shock: DemandShock) -> pd.DataFrame:
    """Return a copy of demand with a date-bounded multiplicative shock applied."""
    required = {shock.date_column, shock.demand_column}
    missing = required - set(demand.columns)
    if missing:
        raise ValueError(f"demand is missing required columns: {sorted(missing)}")

    output = demand.copy()
    dates = pd.to_datetime(output[shock.date_column])
    mask = (dates >= pd.Timestamp(shock.start_date)) & (dates <= pd.Timestamp(shock.end_date))
    output.loc[mask, shock.demand_column] = output.loc[mask, shock.demand_column] * shock.multiplier
    output["stress_test"] = shock.name
    return output


def build_cost_ratio_sensitivity(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    holding_costs: Iterable[float],
    stockout_costs: Iterable[float],
    initial_inventory: float,
    lead_time_days: int,
) -> PolicyComparisonResult:
    """Create a plot-ready grid of newsvendor results over cost ratios."""
    daily_frames = []
    summary_frames = []

    for holding_cost in holding_costs:
        for stockout_cost in stockout_costs:
            costs = CostConfig(
                holding_cost_per_unit=float(holding_cost),
                stockout_cost_per_unit=float(stockout_cost),
            )
            policy = NewsvendorQuantilePolicy(
                name="newsvendor",
                forecast_window_days=1,
                costs=costs,
            )
            config = InventorySimulationConfig(
                initial_inventory=initial_inventory,
                lead_time_days=lead_time_days,
            )
            comparison = simulate_policy_set(demand, forecast, [policy], config, costs)
            daily = comparison.daily.copy()
            daily["holding_cost_per_unit"] = costs.holding_cost_per_unit
            daily["stockout_cost_per_unit"] = costs.stockout_cost_per_unit
            daily["cost_ratio"] = _cost_ratio(costs)
            daily["critical_ratio"] = policy.critical_ratio
            daily_frames.append(daily)

            summary = comparison.summary.copy()
            summary["holding_cost_per_unit"] = costs.holding_cost_per_unit
            summary["stockout_cost_per_unit"] = costs.stockout_cost_per_unit
            summary["cost_ratio"] = _cost_ratio(costs)
            summary["critical_ratio"] = policy.critical_ratio
            summary_frames.append(summary)

    return PolicyComparisonResult(
        daily=pd.concat(daily_frames, ignore_index=True),
        summary=pd.concat(summary_frames, ignore_index=True),
    )


def _annotate(frame: pd.DataFrame, **columns: object) -> pd.DataFrame:
    output = frame.copy()
    for column, value in columns.items():
        output[column] = value
    return output


def _cost_ratio(costs: CostConfig) -> float:
    if costs.holding_cost_per_unit == 0:
        return float("inf")
    return float(costs.stockout_cost_per_unit / costs.holding_cost_per_unit)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run O1 cost scenario and stress-test helpers.")
    parser.add_argument("--cost-scenarios", type=Path, default=Path("configs/cost_scenarios.yaml"))
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    if args.cost_scenarios.exists():
        scenarios = load_cost_scenarios(args.cost_scenarios)
        for scenario_name in scenarios:
            print(scenario_name)


if __name__ == "__main__":
    main()
