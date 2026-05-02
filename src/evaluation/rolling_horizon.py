from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.inventory.cost_model import CostConfig, summarize_inventory_trace
from src.inventory.lead_time import OrderPipeline
from src.inventory.policies import ForecastOrderUpToPolicy, PolicyDecision


@dataclass(frozen=True)
class RollingHorizonConfig:
    """Configuration for an online rolling-horizon inventory deployment simulation."""

    evaluation_start: str | pd.Timestamp
    evaluation_end: str | pd.Timestamp
    forecast_horizon_days: int = 7
    moving_average_window_days: int = 7
    lead_time_days: int = 1
    initial_inventory: float | Mapping[str, float] = 0.0
    group_column: str = "id"
    date_column: str = "date"
    demand_column: str = "demand"
    forecast_model: str = "rolling_moving_average"

    def __post_init__(self) -> None:
        if self.forecast_horizon_days <= 0:
            raise ValueError("forecast_horizon_days must be positive")
        if self.moving_average_window_days <= 0:
            raise ValueError("moving_average_window_days must be positive")
        if self.lead_time_days <= 0:
            raise ValueError("lead_time_days must be positive")
        if pd.Timestamp(self.evaluation_start) > pd.Timestamp(self.evaluation_end):
            raise ValueError("evaluation_start must be on or before evaluation_end")


@dataclass(frozen=True)
class RollingHorizonResult:
    """Daily trace and summary for an online rolling-horizon simulation."""

    daily: pd.DataFrame
    summary: dict[str, float | str]


@dataclass(frozen=True)
class RollingHorizonArtifact:
    """Markdown plus source tables for the optional Phase 17 rolling-horizon extension."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def run_rolling_horizon_simulation(
    demand: pd.DataFrame,
    policy: ForecastOrderUpToPolicy,
    costs: CostConfig,
    config: RollingHorizonConfig,
) -> RollingHorizonResult:
    """Simulate daily forecast refresh, order placement, lead-time arrivals, and fulfillment."""
    _validate_inputs(demand, config)
    frame = demand.copy()
    frame[config.date_column] = pd.to_datetime(frame[config.date_column])
    start = pd.Timestamp(config.evaluation_start)
    end = pd.Timestamp(config.evaluation_end)
    records = []

    for group_id, group_demand in frame.groupby(config.group_column, sort=True):
        group_demand = group_demand.sort_values(config.date_column).reset_index(drop=True)
        evaluation_rows = group_demand[
            (group_demand[config.date_column] >= start) & (group_demand[config.date_column] <= end)
        ]
        pipeline = OrderPipeline()
        on_hand = _initial_inventory_for(group_id, config.initial_inventory)

        for _, row in evaluation_rows.iterrows():
            current_date = pd.Timestamp(row[config.date_column])
            starting_on_hand = float(on_hand)
            incoming_order_units = pipeline.receive(current_date)
            on_hand_available = starting_on_hand + incoming_order_units
            daily_demand = float(row[config.demand_column])
            fulfilled_demand = min(on_hand_available, daily_demand)
            lost_sales = max(daily_demand - on_hand_available, 0.0)
            ending_on_hand = on_hand_available - fulfilled_demand

            history = group_demand[group_demand[config.date_column] <= current_date]
            forecast_value = _moving_average_forecast(history, config)
            rolling_forecast = _rolling_forecast_frame(
                group_id=group_id,
                current_date=current_date,
                forecast_value=forecast_value,
                config=config,
            )
            inventory_position_before_order = ending_on_hand + pipeline.pending_quantity()
            decision = policy.order_decision(
                current_date=current_date,
                group_forecast=rolling_forecast,
                inventory_position=inventory_position_before_order,
                date_column=config.date_column,
                forecast_column="forecast",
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
                    "forecast_model": config.forecast_model,
                    "forecast_origin_date": current_date,
                    "forecast_history_end_date": pd.Timestamp(history[config.date_column].max()),
                    "forecast_horizon_days": int(config.forecast_horizon_days),
                    "moving_average_window_days": int(config.moving_average_window_days),
                    "lead_time_days": int(config.lead_time_days),
                    "rolling_forecast_value": float(forecast_value),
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
                    "selected_quantile": _selected_quantile(decision),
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

    daily = pd.DataFrame(records)
    if daily.empty:
        raise ValueError("evaluation window produced no rolling-horizon rows")
    daily = daily.sort_values([config.group_column, config.date_column]).reset_index(drop=True)
    summary = summarize_inventory_trace(daily)
    summary.update(
        {
            "policy": policy.name,
            "forecast_model": config.forecast_model,
            "lead_time_days": int(config.lead_time_days),
            "forecast_horizon_days": int(config.forecast_horizon_days),
            "forecast_replans": int(len(daily)),
            "evaluation_start": str(start.date()),
            "evaluation_end": str(end.date()),
        }
    )
    return RollingHorizonResult(daily=daily, summary=summary)


def render_rolling_horizon_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Online Rolling-Horizon Inventory Deployment Simulation",
) -> str:
    """Render the optional Phase 17 rolling-horizon report."""
    _validate_tables(tables)
    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        (
            "## Deployment Simulation\n\n"
            "This extension simulates an online daily loop: observe demand through the current "
            "review date, refresh a moving-average forecast, place an order, wait through "
            "lead-time arrivals, and evaluate downstream inventory cost."
        ),
        "## Rolling-Horizon Summary\n\n" + _markdown_table(tables["rolling_horizon_summary"]),
        "## Daily Trace\n\n" + _markdown_table(tables["rolling_horizon_daily"].head(20)),
        (
            "## Interpretation\n\n"
            "Rolling-horizon evaluation is closer to deployment than one static forecast table "
            "because the policy replans every review date using newly observed demand."
        ),
        (
            "## Known Limitations\n\n"
            "- This committed report is a synthetic no-data artifact.\n"
            "- Forecast refresh uses a transparent moving-average baseline.\n"
            "- Costs are simulated scenario outcomes, not true Walmart inventory costs and "
            "not true Walmart inventory decisions."
        ),
        (
            "## Reproducibility\n\n"
            "```bash\n"
            "python3 -m src.evaluation.rolling_horizon --demo "
            "--report-output reports/rolling_horizon_report.md "
            "--table-output reports/tables/rolling_horizon.csv\n"
            "```"
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def build_demo_rolling_horizon_artifact() -> RollingHorizonArtifact:
    """Build a synthetic no-data rolling-horizon report artifact."""
    result = run_rolling_horizon_simulation(
        demand=_demo_demand(),
        policy=ForecastOrderUpToPolicy(
            name="daily_ma_order_up_to",
            forecast_window_days=3,
            safety_stock_units=2.0,
        ),
        costs=CostConfig(
            holding_cost_per_unit=1.0,
            stockout_cost_per_unit=5.0,
            ordering_cost_per_order=0.25,
        ),
        config=RollingHorizonConfig(
            evaluation_start="2020-01-08",
            evaluation_end="2020-01-15",
            forecast_horizon_days=4,
            moving_average_window_days=4,
            lead_time_days=2,
            initial_inventory=8.0,
        ),
    )
    tables = {
        "rolling_horizon_daily": result.daily,
        "rolling_horizon_summary": pd.DataFrame([result.summary]),
    }
    markdown = render_rolling_horizon_report(tables)
    return RollingHorizonArtifact(markdown=markdown, tables=tables)


def write_rolling_horizon_artifacts(
    artifact: RollingHorizonArtifact,
    report_output: Path,
    table_output: Path,
) -> None:
    """Write the rolling-horizon Markdown report and daily source table."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    table_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["rolling_horizon_daily"].to_csv(table_output, index=False)


def _validate_inputs(demand: pd.DataFrame, config: RollingHorizonConfig) -> None:
    required = {config.group_column, config.date_column, config.demand_column}
    missing = required - set(demand.columns)
    if missing:
        raise ValueError(f"demand is missing required columns: {sorted(missing)}")
    if demand.empty:
        raise ValueError("demand must not be empty")
    duplicate_count = int(demand.duplicated([config.group_column, config.date_column]).sum())
    if duplicate_count:
        raise ValueError(f"demand has {duplicate_count} duplicate id/date rows")


def _initial_inventory_for(group_id: str, initial_inventory: float | Mapping[str, float]) -> float:
    if isinstance(initial_inventory, Mapping):
        return float(initial_inventory.get(group_id, 0.0))
    return float(initial_inventory)


def _moving_average_forecast(history: pd.DataFrame, config: RollingHorizonConfig) -> float:
    if history.empty:
        return 0.0
    window = history.tail(config.moving_average_window_days)
    return float(window[config.demand_column].astype(float).mean())


def _rolling_forecast_frame(
    group_id: str,
    current_date: pd.Timestamp,
    forecast_value: float,
    config: RollingHorizonConfig,
) -> pd.DataFrame:
    dates = pd.date_range(
        current_date + pd.Timedelta(days=1),
        periods=config.forecast_horizon_days,
        freq="D",
    )
    return pd.DataFrame(
        {
            config.group_column: group_id,
            config.date_column: dates,
            "forecast": float(forecast_value),
            "forecast_model": config.forecast_model,
        }
    )


def _selected_quantile(decision: PolicyDecision) -> float:
    return float("nan") if decision.selected_quantile is None else float(decision.selected_quantile)


def _validate_tables(tables: Mapping[str, pd.DataFrame]) -> None:
    required = {"rolling_horizon_daily", "rolling_horizon_summary"}
    missing = required - set(tables)
    if missing:
        raise ValueError(f"tables missing required entries: {sorted(missing)}")
    for name in required:
        if tables[name].empty:
            raise ValueError(f"{name} must not be empty")


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=18, freq="D")
    demand = [6, 6, 7, 8, 7, 9, 10, 13, 12, 11, 9, 10, 12, 14, 13, 11, 10, 12]
    return pd.DataFrame({"id": "demo_sku", "date": dates, "demand": demand})


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build Phase 17 rolling-horizon artifacts.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/rolling_horizon_report.md"),
        help="Markdown report output path.",
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=Path("reports/tables/rolling_horizon.csv"),
        help="Rolling-horizon daily CSV output path.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return
    artifact = build_demo_rolling_horizon_artifact()
    write_rolling_horizon_artifacts(artifact, args.report_output, args.table_output)
    print(f"wrote {args.report_output}")
    print(f"wrote {args.table_output}")


if __name__ == "__main__":
    main()
