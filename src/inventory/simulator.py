from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import pandas as pd

from src.inventory.cost_model import CostConfig, summarize_inventory_trace
from src.inventory.lead_time import OrderPipeline
from src.inventory.policies import ForecastOrderUpToPolicy, PolicyDecision


@dataclass(frozen=True)
class InventorySimulationConfig:
    """Configuration for a lost-sales inventory simulation."""

    initial_inventory: float | Mapping[str, float] = 0.0
    lead_time_days: int = 1
    group_column: str = "id"
    date_column: str = "date"
    demand_column: str = "demand"
    forecast_column: str = "forecast"

    def __post_init__(self) -> None:
        if self.lead_time_days <= 0:
            raise ValueError("lead_time_days must be positive")


@dataclass(frozen=True)
class SimulationResult:
    """Daily trace and summary for one policy simulation."""

    daily: pd.DataFrame
    summary: dict[str, float]


@dataclass(frozen=True)
class PolicyComparisonResult:
    """Combined daily traces and summaries for multiple policies."""

    daily: pd.DataFrame
    summary: pd.DataFrame


def simulate_lost_sales(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policy: ForecastOrderUpToPolicy,
    config: InventorySimulationConfig,
    costs: CostConfig,
) -> SimulationResult:
    """Run a lost-sales daily periodic-review inventory simulation."""
    _validate_simulation_inputs(demand, forecast, config)
    demand_frame = demand.copy()
    forecast_frame = forecast.copy()
    demand_frame[config.date_column] = pd.to_datetime(demand_frame[config.date_column])
    forecast_frame[config.date_column] = pd.to_datetime(forecast_frame[config.date_column])

    records = []
    for group_id, group_demand in demand_frame.groupby(config.group_column, sort=True):
        group_forecast = forecast_frame[forecast_frame[config.group_column] == group_id]
        pipeline = OrderPipeline()
        on_hand = _initial_inventory_for(group_id, config.initial_inventory)

        for _, row in group_demand.sort_values(config.date_column).iterrows():
            current_date = pd.Timestamp(row[config.date_column])
            starting_on_hand = float(on_hand)
            incoming_order_units = pipeline.receive(current_date)
            on_hand_available = starting_on_hand + incoming_order_units
            daily_demand = float(row[config.demand_column])
            fulfilled_demand = min(on_hand_available, daily_demand)
            lost_sales = max(daily_demand - on_hand_available, 0.0)
            ending_on_hand = on_hand_available - fulfilled_demand

            inventory_position_before_order = ending_on_hand + pipeline.pending_quantity()
            decision = _policy_decision(
                policy,
                current_date=current_date,
                group_forecast=group_forecast,
                inventory_position=inventory_position_before_order,
                date_column=config.date_column,
                forecast_column=config.forecast_column,
            )
            order_quantity = decision.order_quantity
            order_arrival_date = current_date + pd.Timedelta(days=config.lead_time_days)
            pipeline.place(current_date, order_arrival_date, order_quantity)

            holding_cost = costs.holding_cost(ending_on_hand)
            stockout_cost = costs.stockout_cost(lost_sales)
            ordering_cost = costs.ordering_cost(order_quantity)
            total_cost = holding_cost + stockout_cost + ordering_cost

            records.append(
                {
                    config.group_column: group_id,
                    "policy": policy.name,
                    config.date_column: current_date,
                    "starting_on_hand": starting_on_hand,
                    "incoming_order_units": incoming_order_units,
                    "on_hand_available": on_hand_available,
                    "demand": daily_demand,
                    "fulfilled_demand": fulfilled_demand,
                    "lost_sales": lost_sales,
                    "ending_on_hand": ending_on_hand,
                    "order_quantity": order_quantity,
                    "target_inventory_position": decision.target_inventory_position,
                    "safety_stock_units": decision.safety_stock_units,
                    "selected_quantile": (
                        float("nan")
                        if decision.selected_quantile is None
                        else decision.selected_quantile
                    ),
                    "tail_shortage_risk": decision.tail_shortage_risk,
                    "order_arrival_date": order_arrival_date if order_quantity > 0 else pd.NaT,
                    "pipeline_units_after_order": pipeline.pending_quantity(),
                    "inventory_position_after_order": ending_on_hand + pipeline.pending_quantity(),
                    "holding_cost": holding_cost,
                    "stockout_cost": stockout_cost,
                    "ordering_cost": ordering_cost,
                    "total_cost": total_cost,
                    "fill_rate_day": fulfilled_demand / daily_demand if daily_demand > 0 else 1.0,
                }
            )
            on_hand = ending_on_hand

    daily = pd.DataFrame(records).sort_values([config.group_column, config.date_column])
    summary = summarize_inventory_trace(daily)
    summary["policy"] = policy.name
    return SimulationResult(daily=daily.reset_index(drop=True), summary=summary)


def simulate_lost_sales_summary_only(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policy: ForecastOrderUpToPolicy,
    config: InventorySimulationConfig,
    costs: CostConfig,
) -> SimulationResult:
    """Run the lost-sales simulator without materializing daily trace rows.

    This optimized path is for large Phase 8 grids where only policy-level summaries are
    needed. `simulate_lost_sales` remains the trace-producing correctness reference.
    """
    _validate_simulation_inputs(demand, forecast, config)
    demand_frame = demand.copy()
    forecast_frame = forecast.copy()
    demand_frame[config.date_column] = pd.to_datetime(demand_frame[config.date_column])
    forecast_frame[config.date_column] = pd.to_datetime(forecast_frame[config.date_column])

    totals = {
        "periods": 0.0,
        "total_demand": 0.0,
        "fulfilled_demand": 0.0,
        "lost_sales": 0.0,
        "holding_cost": 0.0,
        "stockout_cost": 0.0,
        "ordering_cost": 0.0,
        "total_cost": 0.0,
        "tail_shortage_risk": 0.0,
    }
    no_stockout_days = 0.0
    ending_inventory = 0.0

    for group_id, group_demand in demand_frame.groupby(config.group_column, sort=True):
        group_forecast = forecast_frame[forecast_frame[config.group_column] == group_id]
        pipeline = OrderPipeline()
        on_hand = _initial_inventory_for(group_id, config.initial_inventory)

        for _, row in group_demand.sort_values(config.date_column).iterrows():
            current_date = pd.Timestamp(row[config.date_column])
            incoming_order_units = pipeline.receive(current_date)
            on_hand_available = float(on_hand) + incoming_order_units
            daily_demand = float(row[config.demand_column])
            fulfilled_demand = min(on_hand_available, daily_demand)
            lost_sales = max(daily_demand - on_hand_available, 0.0)
            ending_on_hand = on_hand_available - fulfilled_demand

            inventory_position_before_order = ending_on_hand + pipeline.pending_quantity()
            decision = _policy_decision(
                policy,
                current_date=current_date,
                group_forecast=group_forecast,
                inventory_position=inventory_position_before_order,
                date_column=config.date_column,
                forecast_column=config.forecast_column,
            )
            order_quantity = decision.order_quantity
            order_arrival_date = current_date + pd.Timedelta(days=config.lead_time_days)
            pipeline.place(current_date, order_arrival_date, order_quantity)

            holding_cost = costs.holding_cost(ending_on_hand)
            stockout_cost = costs.stockout_cost(lost_sales)
            ordering_cost = costs.ordering_cost(order_quantity)
            total_cost = holding_cost + stockout_cost + ordering_cost

            totals["periods"] += 1.0
            totals["total_demand"] += daily_demand
            totals["fulfilled_demand"] += fulfilled_demand
            totals["lost_sales"] += lost_sales
            totals["holding_cost"] += holding_cost
            totals["stockout_cost"] += stockout_cost
            totals["ordering_cost"] += ordering_cost
            totals["total_cost"] += total_cost
            totals["tail_shortage_risk"] += decision.tail_shortage_risk
            no_stockout_days += 1.0 if lost_sales == 0 else 0.0
            on_hand = ending_on_hand

        ending_inventory += float(on_hand)

    total_demand = totals["total_demand"]
    periods = totals["periods"]
    lost_sales_units = totals["lost_sales"]
    summary = {
        "periods": totals["periods"],
        "total_demand": totals["total_demand"],
        "fulfilled_demand": totals["fulfilled_demand"],
        "lost_sales": lost_sales_units,
        "lost_sales_units": lost_sales_units,
        "fill_rate": totals["fulfilled_demand"] / total_demand if total_demand > 0 else 1.0,
        "service_level": no_stockout_days / periods if periods > 0 else 1.0,
        "holding_cost": totals["holding_cost"],
        "stockout_cost": totals["stockout_cost"],
        "ordering_cost": totals["ordering_cost"],
        "total_cost": totals["total_cost"],
        "tail_shortage_risk": totals["tail_shortage_risk"],
        "ending_inventory": ending_inventory,
        "policy": policy.name,
    }
    return SimulationResult(daily=pd.DataFrame(), summary=summary)


def simulate_policy_set(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    config: InventorySimulationConfig,
    costs: CostConfig,
) -> PolicyComparisonResult:
    """Evaluate multiple policies against the same demand and forecast tables."""
    results = [
        simulate_lost_sales(demand, forecast, policy=policy, config=config, costs=costs)
        for policy in policies
    ]
    if not results:
        raise ValueError("at least one policy is required")

    daily = pd.concat([result.daily for result in results], ignore_index=True)
    summary = pd.DataFrame([result.summary for result in results])
    return PolicyComparisonResult(daily=daily, summary=summary)


def simulate_policy_set_summary_only(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    config: InventorySimulationConfig,
    costs: CostConfig,
) -> PolicyComparisonResult:
    """Evaluate multiple policies without materializing daily traces."""
    results = [
        simulate_lost_sales_summary_only(
            demand,
            forecast,
            policy=policy,
            config=config,
            costs=costs,
        )
        for policy in policies
    ]
    if not results:
        raise ValueError("at least one policy is required")

    return PolicyComparisonResult(
        daily=pd.DataFrame(),
        summary=pd.DataFrame([result.summary for result in results]),
    )


def _validate_simulation_inputs(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    config: InventorySimulationConfig,
) -> None:
    demand_required = {config.group_column, config.date_column, config.demand_column}
    forecast_required = {config.group_column, config.date_column, config.forecast_column}
    demand_missing = demand_required - set(demand.columns)
    forecast_missing = forecast_required - set(forecast.columns)
    if demand_missing:
        raise ValueError(f"demand is missing required columns: {sorted(demand_missing)}")
    if forecast_missing:
        raise ValueError(f"forecast is missing required columns: {sorted(forecast_missing)}")
    if demand.empty:
        raise ValueError("demand must not be empty")

    _validate_unique_keys(demand, config.group_column, config.date_column, "demand")
    _validate_unique_keys(forecast, config.group_column, config.date_column, "forecast")


def _validate_unique_keys(
    frame: pd.DataFrame,
    group_column: str,
    date_column: str,
    frame_name: str,
) -> None:
    duplicate_count = int(frame.duplicated([group_column, date_column]).sum())
    if duplicate_count:
        raise ValueError(f"{frame_name} has {duplicate_count} duplicate id/date rows")


def _initial_inventory_for(group_id: str, initial_inventory: float | Mapping[str, float]) -> float:
    if isinstance(initial_inventory, Mapping):
        return float(initial_inventory.get(group_id, 0.0))
    return float(initial_inventory)


def _policy_decision(
    policy: ForecastOrderUpToPolicy,
    current_date: pd.Timestamp,
    group_forecast: pd.DataFrame,
    inventory_position: float,
    date_column: str,
    forecast_column: str,
) -> PolicyDecision:
    if hasattr(policy, "order_decision"):
        return policy.order_decision(
            current_date=current_date,
            group_forecast=group_forecast,
            inventory_position=inventory_position,
            date_column=date_column,
            forecast_column=forecast_column,
        )

    order_quantity = policy.order_quantity(
        current_date=current_date,
        group_forecast=group_forecast,
        inventory_position=inventory_position,
        date_column=date_column,
        forecast_column=forecast_column,
    )
    return PolicyDecision(
        order_quantity=order_quantity,
        target_inventory_position=inventory_position + order_quantity,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run lost-sales inventory simulation utilities.")
    parser.add_argument("--lead-time-days", type=int, default=1)
    parser.add_argument("--initial-inventory", type=float, default=0.0)
    return parser


def main() -> None:
    _build_parser().parse_args()


if __name__ == "__main__":
    main()
