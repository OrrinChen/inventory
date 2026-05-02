from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.inventory.cost_model import CostConfig
from src.inventory.lead_time import OrderPipeline
from src.inventory.policies import ForecastOrderUpToPolicy, PolicyDecision
from src.inventory.simulator import (
    InventorySimulationConfig,
    PolicyComparisonResult,
    SimulationResult,
    simulate_lost_sales,
)


@dataclass(frozen=True)
class BackorderSimulationConfig:
    """Configuration for a backorder fulfillment simulation."""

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
class BackorderCostConfig:
    """Cost assumptions for simulated delayed-fulfillment outcomes."""

    holding_cost_per_unit: float
    backorder_penalty_per_unit_day: float
    delay_penalty_per_unit_day: float = 0.0
    ordering_cost_per_order: float = 0.0

    def __post_init__(self) -> None:
        for field_name in [
            "holding_cost_per_unit",
            "backorder_penalty_per_unit_day",
            "delay_penalty_per_unit_day",
            "ordering_cost_per_order",
        ]:
            value = float(getattr(self, field_name))
            if value < 0:
                raise ValueError(f"{field_name} must be non-negative")

    def holding_cost(self, ending_on_hand: float) -> float:
        return float(max(ending_on_hand, 0.0) * self.holding_cost_per_unit)

    def backorder_cost(self, ending_backlog_units: float) -> float:
        return float(max(ending_backlog_units, 0.0) * self.backorder_penalty_per_unit_day)

    def delay_cost(self, delay_unit_days: float) -> float:
        return float(max(delay_unit_days, 0.0) * self.delay_penalty_per_unit_day)

    def ordering_cost(self, order_quantity: float) -> float:
        if order_quantity <= 0:
            return 0.0
        return float(self.ordering_cost_per_order)


@dataclass
class BacklogLot:
    """A FIFO lot of demand waiting for delayed fulfillment."""

    request_date: pd.Timestamp
    quantity: float


@dataclass(frozen=True)
class BackorderComparisonArtifact:
    """Markdown plus source tables for the Phase 12 fulfillment-mode report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def simulate_backorders(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policy: ForecastOrderUpToPolicy,
    config: BackorderSimulationConfig,
    costs: BackorderCostConfig,
) -> SimulationResult:
    """Run a periodic-review inventory simulation where unmet demand becomes backlog."""
    _validate_simulation_inputs(demand, forecast, config)
    demand_frame = demand.copy()
    forecast_frame = forecast.copy()
    demand_frame[config.date_column] = pd.to_datetime(demand_frame[config.date_column])
    forecast_frame[config.date_column] = pd.to_datetime(forecast_frame[config.date_column])

    records = []
    for group_id, group_demand in demand_frame.groupby(config.group_column, sort=True):
        group_forecast = forecast_frame[forecast_frame[config.group_column] == group_id]
        pipeline = OrderPipeline()
        backlog: list[BacklogLot] = []
        on_hand = _initial_inventory_for(group_id, config.initial_inventory)

        for _, row in group_demand.sort_values(config.date_column).iterrows():
            current_date = pd.Timestamp(row[config.date_column])
            starting_on_hand = float(on_hand)
            starting_backlog_units = _backlog_units(backlog)
            incoming_order_units = pipeline.receive(current_date)
            on_hand_available = starting_on_hand + incoming_order_units

            (
                on_hand_after_backlog,
                backlog_fulfilled_demand,
                delay_unit_days,
                backlog,
            ) = _fulfill_backlog(
                backlog=backlog,
                on_hand_available=on_hand_available,
                current_date=current_date,
            )

            daily_demand = float(row[config.demand_column])
            on_time_fulfilled_demand = min(on_hand_after_backlog, daily_demand)
            new_backlog_units = max(daily_demand - on_time_fulfilled_demand, 0.0)
            if new_backlog_units > 0:
                backlog.append(BacklogLot(request_date=current_date, quantity=new_backlog_units))
            ending_on_hand = on_hand_after_backlog - on_time_fulfilled_demand
            ending_backlog_units = _backlog_units(backlog)

            inventory_position_before_order = (
                ending_on_hand + pipeline.pending_quantity() - ending_backlog_units
            )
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
            backorder_cost = costs.backorder_cost(ending_backlog_units)
            delay_cost = costs.delay_cost(delay_unit_days)
            ordering_cost = costs.ordering_cost(order_quantity)
            total_cost = holding_cost + backorder_cost + delay_cost + ordering_cost

            records.append(
                {
                    config.group_column: group_id,
                    "policy": policy.name,
                    config.date_column: current_date,
                    "fulfillment_mode": "backorder",
                    "starting_on_hand": starting_on_hand,
                    "starting_backlog_units": starting_backlog_units,
                    "incoming_order_units": incoming_order_units,
                    "on_hand_available": on_hand_available,
                    "demand": daily_demand,
                    "on_time_fulfilled_demand": on_time_fulfilled_demand,
                    "backlog_fulfilled_demand": backlog_fulfilled_demand,
                    "fulfilled_demand": on_time_fulfilled_demand + backlog_fulfilled_demand,
                    "new_backlog_units": new_backlog_units,
                    "ending_backlog_units": ending_backlog_units,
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
                    "inventory_position_after_order": ending_on_hand
                    + pipeline.pending_quantity()
                    - ending_backlog_units,
                    "delay_unit_days": delay_unit_days,
                    "lost_sales": 0.0,
                    "holding_cost": holding_cost,
                    "backorder_cost": backorder_cost,
                    "delay_cost": delay_cost,
                    "stockout_cost": 0.0,
                    "ordering_cost": ordering_cost,
                    "total_cost": total_cost,
                    "on_time_fill_rate_day": (
                        on_time_fulfilled_demand / daily_demand if daily_demand > 0 else 1.0
                    ),
                    "eventual_fill_rate_day": (
                        (on_time_fulfilled_demand + backlog_fulfilled_demand) / daily_demand
                        if daily_demand > 0
                        else 1.0
                    ),
                }
            )
            on_hand = ending_on_hand

    daily = pd.DataFrame(records).sort_values([config.group_column, config.date_column])
    summary = summarize_backorder_trace(daily)
    summary["policy"] = policy.name
    summary["fulfillment_mode"] = "backorder"
    return SimulationResult(daily=daily.reset_index(drop=True), summary=summary)


def compare_fulfillment_modes(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    backorder_config: BackorderSimulationConfig,
    lost_sales_costs: CostConfig,
    backorder_costs: BackorderCostConfig,
) -> PolicyComparisonResult:
    """Evaluate the same policies under lost-sales and backorder fulfillment modes."""
    policy_list = list(policies)
    if not policy_list:
        raise ValueError("at least one policy is required")

    lost_config = InventorySimulationConfig(
        initial_inventory=backorder_config.initial_inventory,
        lead_time_days=backorder_config.lead_time_days,
        group_column=backorder_config.group_column,
        date_column=backorder_config.date_column,
        demand_column=backorder_config.demand_column,
        forecast_column=backorder_config.forecast_column,
    )
    results = []
    for policy in policy_list:
        lost_result = simulate_lost_sales(
            demand=demand,
            forecast=forecast,
            policy=policy,
            config=lost_config,
            costs=lost_sales_costs,
        )
        results.append(_normalize_lost_sales_result(lost_result))
        results.append(
            simulate_backorders(
                demand=demand,
                forecast=forecast,
                policy=policy,
                config=backorder_config,
                costs=backorder_costs,
            )
        )

    daily = pd.concat([result.daily for result in results], ignore_index=True, sort=False)
    summary = pd.DataFrame([result.summary for result in results])
    summary["total_cost_rank"] = summary.groupby("fulfillment_mode")["total_cost"].rank(
        method="dense",
        ascending=True,
    )
    return PolicyComparisonResult(
        daily=daily.reset_index(drop=True),
        summary=summary.sort_values(["fulfillment_mode", "total_cost_rank", "policy"]),
    )


def summarize_backorder_trace(daily: pd.DataFrame) -> dict[str, float]:
    """Summarize a daily backorder simulation trace."""
    required = {
        "demand",
        "on_time_fulfilled_demand",
        "backlog_fulfilled_demand",
        "new_backlog_units",
        "ending_backlog_units",
        "delay_unit_days",
        "holding_cost",
        "backorder_cost",
        "delay_cost",
        "ordering_cost",
        "total_cost",
    }
    missing = required - set(daily.columns)
    if missing:
        raise ValueError(f"daily trace is missing required columns: {sorted(missing)}")
    if daily.empty:
        raise ValueError("daily trace must not be empty")

    total_demand = float(daily["demand"].sum())
    on_time_fulfilled = float(daily["on_time_fulfilled_demand"].sum())
    backlog_fulfilled = float(daily["backlog_fulfilled_demand"].sum())
    eventual_fulfilled = on_time_fulfilled + backlog_fulfilled
    total_backordered = float(daily["new_backlog_units"].sum())
    no_new_backlog_days = float(daily["new_backlog_units"].eq(0).sum())
    day_count = float(len(daily))
    final_backlog_units = float(
        daily.sort_values("date").groupby("id")["ending_backlog_units"].last().sum()
    )
    delay_unit_days = float(daily["delay_unit_days"].sum())

    return {
        "periods": float(len(daily)),
        "total_demand": total_demand,
        "fulfilled_demand": eventual_fulfilled,
        "lost_sales": 0.0,
        "fill_rate": on_time_fulfilled / total_demand if total_demand > 0 else 1.0,
        "service_level": no_new_backlog_days / day_count,
        "backlog_units": final_backlog_units,
        "backlog_clearance_rate": (
            backlog_fulfilled / total_backordered if total_backordered > 0 else 1.0
        ),
        "average_delay_days": delay_unit_days / backlog_fulfilled if backlog_fulfilled > 0 else 0.0,
        "on_time_fill_rate": on_time_fulfilled / total_demand if total_demand > 0 else 1.0,
        "eventual_fill_rate": eventual_fulfilled / total_demand if total_demand > 0 else 1.0,
        "holding_cost": float(daily["holding_cost"].sum()),
        "stockout_cost": 0.0,
        "backorder_cost": float(daily["backorder_cost"].sum()),
        "delay_cost": float(daily["delay_cost"].sum()),
        "ordering_cost": float(daily["ordering_cost"].sum()),
        "total_cost": float(daily["total_cost"].sum()),
        "tail_shortage_risk": _optional_sum(daily, "tail_shortage_risk"),
    }


def build_demo_backorder_artifact() -> BackorderComparisonArtifact:
    """Build a synthetic no-data fulfillment-mode comparison report."""
    comparison = compare_fulfillment_modes(
        demand=_demo_demand(),
        forecast=_demo_forecast(),
        policies=[
            ForecastOrderUpToPolicy(name="reactive", forecast_window_days=1),
            ForecastOrderUpToPolicy(
                name="buffered",
                forecast_window_days=1,
                safety_stock_units=10.0,
            ),
        ],
        backorder_config=BackorderSimulationConfig(initial_inventory=0.0, lead_time_days=1),
        lost_sales_costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        backorder_costs=BackorderCostConfig(
            holding_cost_per_unit=1.0,
            backorder_penalty_per_unit_day=1.0,
            delay_penalty_per_unit_day=1.0,
        ),
    )
    table = comparison.summary.reset_index(drop=True)
    tables = {"fulfillment_mode_comparison": table}
    markdown = render_backorder_comparison_report(tables)
    return BackorderComparisonArtifact(markdown=markdown, tables=tables)


def render_backorder_comparison_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: Backorder vs Lost-Sales Report",
) -> str:
    """Render the Phase 12 fulfillment-mode comparison report."""
    if "fulfillment_mode_comparison" not in tables:
        raise ValueError("tables must include fulfillment_mode_comparison")
    comparison = tables["fulfillment_mode_comparison"]
    if comparison.empty:
        raise ValueError("fulfillment_mode_comparison table must not be empty")

    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        (
            "## Fulfillment Modes\n\n"
            "This report runs the same forecast-policy pairs under `lost_sales` and "
            "`backorder` assumptions. Lost sales treat unmet demand as gone; backorders "
            "carry unmet demand into future periods and charge delay or service-contract "
            "penalties until backlog is cleared."
        ),
        "## Mode Comparison\n\n" + _markdown_table(comparison),
        (
            "## Interpretation\n\n"
            "Policy rankings can change across fulfillment modes because a buffer that avoids "
            "lost sales may be too expensive when delayed fulfillment is allowed. The same "
            "forecast can therefore lead to different optimal policies depending on whether "
            "unmet demand is lost or backordered."
        ),
        (
            "## Known Limitations\n\n"
            "- Costs remain simulated scenario outcomes, not true Walmart replenishment costs.\n"
            "- Backorders are tracked with FIFO delayed fulfillment, not customer-level order "
            "records.\n"
            "- The committed report is a synthetic no-data artifact."
        ),
        (
            "## Reproducibility\n\n"
            "```bash\n"
            "python3 -m src.inventory.backorder_simulator --demo "
            "--report-output reports/backorder_vs_lost_sales_report.md "
            "--table-output reports/tables/backorder_vs_lost_sales.csv\n"
            "```"
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def write_backorder_artifacts(
    artifact: BackorderComparisonArtifact,
    report_output: Path,
    table_output: Path,
) -> None:
    """Write the Phase 12 Markdown report and CSV source table."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    table_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["fulfillment_mode_comparison"].to_csv(table_output, index=False)


def _normalize_lost_sales_result(result: SimulationResult) -> SimulationResult:
    daily = result.daily.copy()
    daily["fulfillment_mode"] = "lost_sales"
    daily["on_time_fulfilled_demand"] = daily["fulfilled_demand"]
    daily["backlog_fulfilled_demand"] = 0.0
    daily["new_backlog_units"] = 0.0
    daily["ending_backlog_units"] = 0.0
    daily["backorder_cost"] = 0.0
    daily["delay_cost"] = 0.0
    daily["delay_unit_days"] = 0.0

    summary = dict(result.summary)
    summary.update(
        {
            "fulfillment_mode": "lost_sales",
            "backlog_units": 0.0,
            "backlog_clearance_rate": 1.0,
            "average_delay_days": 0.0,
            "on_time_fill_rate": summary["fill_rate"],
            "eventual_fill_rate": summary["fill_rate"],
            "backorder_cost": 0.0,
            "delay_cost": 0.0,
        }
    )
    return SimulationResult(daily=daily, summary=summary)


def _fulfill_backlog(
    backlog: list[BacklogLot],
    on_hand_available: float,
    current_date: pd.Timestamp,
) -> tuple[float, float, float, list[BacklogLot]]:
    remaining_on_hand = float(on_hand_available)
    fulfilled = 0.0
    delay_unit_days = 0.0
    remaining_backlog: list[BacklogLot] = []

    for lot in backlog:
        if remaining_on_hand <= 0:
            remaining_backlog.append(lot)
            continue
        fulfilled_from_lot = min(remaining_on_hand, lot.quantity)
        remaining_on_hand -= fulfilled_from_lot
        fulfilled += fulfilled_from_lot
        delay_days = max((current_date - lot.request_date).days, 0)
        delay_unit_days += fulfilled_from_lot * delay_days
        unfilled_quantity = lot.quantity - fulfilled_from_lot
        if unfilled_quantity > 0:
            remaining_backlog.append(
                BacklogLot(request_date=lot.request_date, quantity=unfilled_quantity)
            )

    return remaining_on_hand, fulfilled, delay_unit_days, remaining_backlog


def _backlog_units(backlog: list[BacklogLot]) -> float:
    return float(sum(lot.quantity for lot in backlog))


def _validate_simulation_inputs(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    config: BackorderSimulationConfig,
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


def _optional_sum(frame: pd.DataFrame, column: str) -> float:
    if column not in frame.columns:
        return 0.0
    return float(frame[column].sum())


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_demand() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": pd.date_range("2020-01-01", periods=4, freq="D"),
            "demand": [0.0, 5.0, 0.0, 0.0],
        }
    )


def _demo_forecast() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "date": pd.date_range("2020-01-01", periods=4, freq="D"),
            "horizon": [1, 2, 3, 4],
            "forecast": [0.0, 0.0, 0.0, 0.0],
            "model": "zero_forecast",
        }
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build Phase 12 backorder report artifacts.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/backorder_vs_lost_sales_report.md"),
        help="Markdown report output path.",
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=Path("reports/tables/backorder_vs_lost_sales.csv"),
        help="Backorder comparison CSV output path.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    artifact = build_demo_backorder_artifact()
    write_backorder_artifacts(
        artifact=artifact,
        report_output=args.report_output,
        table_output=args.table_output,
    )
    print(f"wrote {args.report_output}")
    print(f"wrote {args.table_output}")


if __name__ == "__main__":
    main()
