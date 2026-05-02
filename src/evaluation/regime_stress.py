from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.evaluation.main_experiment import add_heuristic_uncertainty_columns
from src.inventory.cost_model import CostConfig
from src.inventory.policies import (
    ForecastOrderUpToPolicy,
    ServiceLevelPolicy,
)
from src.inventory.simulator import (
    InventorySimulationConfig,
    PolicyComparisonResult,
    simulate_policy_set,
)


@dataclass(frozen=True)
class RegimeSlice:
    """A historical stress window selected from known calendar or lagged signals."""

    name: str
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    known_signal_columns: tuple[str, ...]
    reason: str
    uses_future_actual_demand: bool = False


@dataclass(frozen=True)
class RegimeStressArtifact:
    """Markdown plus source tables for the Phase 13 calendar-regime stress report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def detect_calendar_regime_slices(
    demand: pd.DataFrame,
    date_column: str = "date",
    price_change_threshold: float = 0.10,
    volatility_threshold: float = 2.0,
    intermittency_threshold: float = 0.50,
    category_spike_threshold: float = 2.0,
) -> list[RegimeSlice]:
    """Detect stress windows using known calendar, price, and lagged-demand fields only."""
    if date_column not in demand.columns:
        raise ValueError(f"demand is missing required column: {date_column}")
    if demand.empty:
        raise ValueError("demand must not be empty")

    frame = demand.copy()
    frame[date_column] = pd.to_datetime(frame[date_column])
    regimes: list[RegimeSlice] = []

    event_columns = [
        column
        for column in [
            "is_event_day",
            "event_name_1",
            "event_name_2",
            "event_type_1",
            "event_type_2",
        ]
        if column in frame.columns
    ]
    if event_columns:
        event_mask = pd.Series(False, index=frame.index)
        if "is_event_day" in frame.columns:
            event_mask |= _truthy_series(frame["is_event_day"])
        for column in [c for c in event_columns if c != "is_event_day"]:
            event_mask |= frame[column].notna()
        regimes.extend(
            _slices_from_mask(
                frame,
                event_mask,
                date_column,
                name="event_day",
                known_signal_columns=tuple(event_columns),
                reason="Known M5 event or holiday calendar fields mark this date.",
            )
        )

    snap_columns = [column for column in frame.columns if column.startswith("snap_")]
    if snap_columns:
        snap_mask = pd.Series(False, index=frame.index)
        for column in snap_columns:
            snap_mask |= _truthy_series(frame[column])
        regimes.extend(
            _slices_from_mask(
                frame,
                snap_mask,
                date_column,
                name="snap_day",
                known_signal_columns=tuple(snap_columns),
                reason="Known SNAP eligibility calendar fields mark this date.",
            )
        )

    if {"sell_price", "sell_price_lag_7"} <= set(frame.columns):
        lagged_price = pd.to_numeric(frame["sell_price_lag_7"], errors="coerce")
        current_price = pd.to_numeric(frame["sell_price"], errors="coerce")
        price_change = (current_price - lagged_price).abs() / lagged_price.replace(0, pd.NA)
        price_mask = price_change.fillna(0.0) >= price_change_threshold
        regimes.extend(
            _slices_from_mask(
                frame,
                price_mask,
                date_column,
                name="price_change",
                known_signal_columns=("sell_price", "sell_price_lag_7"),
                reason="Current known price differs materially from prior observed price.",
            )
        )

    volatility_columns = [
        column
        for column in frame.columns
        if column.startswith("demand_rolling_std_lag_")
        or column.startswith("demand_volatility_lag_")
    ]
    if volatility_columns:
        volatility_mask = pd.Series(False, index=frame.index)
        for column in volatility_columns:
            volatility_mask |= (
                pd.to_numeric(frame[column], errors="coerce").fillna(0.0).ge(volatility_threshold)
            )
        regimes.extend(
            _slices_from_mask(
                frame,
                volatility_mask,
                date_column,
                name="high_demand_volatility",
                known_signal_columns=tuple(volatility_columns),
                reason="Lagged demand-volatility features indicate unstable recent demand.",
            )
        )

    intermittent_columns = [
        column
        for column in frame.columns
        if column.startswith("zero_demand_rate_lag_") or column.startswith("is_intermittent_lag_")
    ]
    if intermittent_columns:
        intermittent_mask = pd.Series(False, index=frame.index)
        for column in intermittent_columns:
            if column.startswith("is_intermittent_lag_"):
                intermittent_mask |= _truthy_series(frame[column])
            else:
                intermittent_mask |= (
                    pd.to_numeric(frame[column], errors="coerce")
                    .fillna(0.0)
                    .ge(intermittency_threshold)
                )
        regimes.extend(
            _slices_from_mask(
                frame,
                intermittent_mask,
                date_column,
                name="intermittent_demand",
                known_signal_columns=tuple(intermittent_columns),
                reason="Lagged sparsity features indicate intermittent demand risk.",
            )
        )

    category_columns = [
        column for column in frame.columns if column.startswith("category_demand_zscore_lag_")
    ]
    if category_columns:
        category_mask = pd.Series(False, index=frame.index)
        for column in category_columns:
            category_mask |= (
                pd.to_numeric(frame[column], errors="coerce")
                .fillna(0.0)
                .ge(category_spike_threshold)
            )
        regimes.extend(
            _slices_from_mask(
                frame,
                category_mask,
                date_column,
                name="category_spike",
                known_signal_columns=tuple(category_columns),
                reason="Lagged category-level demand z-score indicates recent category pressure.",
            )
        )

    return regimes


def run_calendar_regime_stress(
    demand: pd.DataFrame,
    forecasts: pd.DataFrame,
    policies: Iterable[ForecastOrderUpToPolicy],
    regime_slices: Iterable[RegimeSlice] | None = None,
    cost_scenarios: Mapping[str, CostConfig] | None = None,
    initial_inventory: float = 0.0,
    lead_time_days: int = 1,
    group_column: str = "id",
    date_column: str = "date",
    demand_column: str = "demand",
    forecast_column: str = "forecast",
) -> PolicyComparisonResult:
    """Compare forecast-policy pairs on identical calendar/regime stress windows."""
    _validate_regime_inputs(demand, forecasts, group_column, date_column, demand_column)
    policy_list = list(policies)
    if not policy_list:
        raise ValueError("at least one policy is required")
    slices = list(regime_slices or detect_calendar_regime_slices(demand, date_column))
    if not slices:
        raise ValueError("no regime slices were detected")
    scenarios = dict(
        cost_scenarios
        or {"high_stockout": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0)}
    )

    demand_frame = demand.copy()
    demand_frame[date_column] = pd.to_datetime(demand_frame[date_column])
    prepared_forecasts = add_heuristic_uncertainty_columns(forecasts, forecast_column)
    prepared_forecasts[date_column] = pd.to_datetime(prepared_forecasts[date_column])

    daily_frames = []
    summary_frames = []
    for regime in slices:
        window_demand = demand_frame[
            (demand_frame[date_column] >= regime.start_date)
            & (demand_frame[date_column] <= regime.end_date)
        ].copy()
        if window_demand.empty:
            continue
        for scenario_name, costs in scenarios.items():
            for model_name, model_forecast in prepared_forecasts.groupby("model", sort=True):
                config = InventorySimulationConfig(
                    initial_inventory=initial_inventory,
                    lead_time_days=lead_time_days,
                    group_column=group_column,
                    date_column=date_column,
                    demand_column=demand_column,
                    forecast_column=forecast_column,
                )
                comparison = simulate_policy_set(
                    demand=window_demand,
                    forecast=model_forecast,
                    policies=policy_list,
                    config=config,
                    costs=costs,
                )
                annotations = {
                    "regime_name": regime.name,
                    "window_start": str(regime.start_date.date()),
                    "window_end": str(regime.end_date.date()),
                    "known_signal_columns": ",".join(regime.known_signal_columns),
                    "uses_future_actual_demand": regime.uses_future_actual_demand,
                    "regime_reason": regime.reason,
                    "scenario": scenario_name,
                    "model": str(model_name),
                    "forecast_uncertainty_source": _model_uncertainty_source(model_forecast),
                    "lead_time_days": int(lead_time_days),
                }
                daily_frames.append(_annotate(comparison.daily, **annotations))
                summary_frames.append(_annotate(comparison.summary, **annotations))

    if not summary_frames:
        raise ValueError("regime slices did not overlap demand")
    daily = pd.concat(daily_frames, ignore_index=True)
    summary = pd.concat(summary_frames, ignore_index=True)
    summary["total_cost_rank"] = summary.groupby(["regime_name", "scenario", "policy"])[
        "total_cost"
    ].rank(method="dense", ascending=True)
    return PolicyComparisonResult(
        daily=daily.reset_index(drop=True),
        summary=summary.sort_values(
            ["regime_name", "scenario", "policy", "total_cost_rank", "model"]
        ).reset_index(drop=True),
    )


def render_regime_stress_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: Calendar Regime Stress Report",
) -> str:
    """Render the Phase 13 calendar-regime stress report."""
    if "calendar_regime_stress" not in tables:
        raise ValueError("tables must include calendar_regime_stress")
    table = tables["calendar_regime_stress"]
    if table.empty:
        raise ValueError("calendar_regime_stress table must not be empty")

    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        (
            "## Regime Definition\n\n"
            "Stress windows are selected from known calendar fields, known SNAP fields, "
            "current/lagged price fields, and lagged demand features. Raw future demand is not "
            "used to define the windows."
        ),
        "## Calendar Regime Stress Comparison\n\n" + _markdown_table(table),
        (
            "## Interpretation\n\n"
            "The table compares uncertainty methods and policies under identical shock windows. "
            "Rows labelled `split_conformal_interval` can be compared against point-envelope "
            "rows without changing the event, SNAP, price-change, volatility, or intermittency "
            "dates."
        ),
        (
            "## Known Limitations\n\n"
            "- Costs remain simulated scenario outcomes, not true Walmart replenishment costs.\n"
            "- The committed report is a synthetic no-data artifact.\n"
            "- Calendar regimes are historical evaluation slices; they are not causal estimates "
            "of event effects."
        ),
        (
            "## Reproducibility\n\n"
            "```bash\n"
            "python3 -m src.evaluation.regime_stress --demo "
            "--report-output reports/calendar_regime_stress_report.md "
            "--table-output reports/tables/calendar_regime_stress.csv\n"
            "```"
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def build_demo_regime_stress_artifact() -> RegimeStressArtifact:
    """Build a synthetic no-data Phase 13 report artifact."""
    demand = _demo_demand()
    forecasts = _demo_forecasts()
    slices = detect_calendar_regime_slices(demand)
    comparison = run_calendar_regime_stress(
        demand=demand,
        forecasts=forecasts,
        policies=[
            ForecastOrderUpToPolicy(name="point", forecast_window_days=1),
            ServiceLevelPolicy(name="service_90", forecast_window_days=1, target_service_level=0.9),
        ],
        regime_slices=slices,
        cost_scenarios={
            "high_stockout": CostConfig(
                holding_cost_per_unit=1.0,
                stockout_cost_per_unit=10.0,
            )
        },
        initial_inventory=0.0,
        lead_time_days=1,
    )
    table = comparison.summary.reset_index(drop=True)
    tables = {"calendar_regime_stress": table}
    markdown = render_regime_stress_report(tables)
    return RegimeStressArtifact(markdown=markdown, tables=tables)


def write_regime_stress_artifacts(
    artifact: RegimeStressArtifact,
    report_output: Path,
    table_output: Path,
) -> None:
    """Write the Phase 13 Markdown report and source CSV table."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    table_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["calendar_regime_stress"].to_csv(table_output, index=False)


def _slices_from_mask(
    frame: pd.DataFrame,
    mask: pd.Series,
    date_column: str,
    name: str,
    known_signal_columns: tuple[str, ...],
    reason: str,
) -> list[RegimeSlice]:
    dates = sorted(pd.Timestamp(date) for date in frame.loc[mask, date_column].dropna().unique())
    if not dates:
        return []

    groups: list[list[pd.Timestamp]] = []
    current_group = [dates[0]]
    for date in dates[1:]:
        if date == current_group[-1] + pd.Timedelta(days=1):
            current_group.append(date)
            continue
        groups.append(current_group)
        current_group = [date]
    groups.append(current_group)

    return [
        RegimeSlice(
            name=name,
            start_date=group[0],
            end_date=group[-1],
            known_signal_columns=known_signal_columns,
            reason=reason,
            uses_future_actual_demand=False,
        )
        for group in groups
    ]


def _truthy_series(series: pd.Series) -> pd.Series:
    return series.fillna(False).map(lambda value: bool(value) and str(value).lower() != "false")


def _validate_regime_inputs(
    demand: pd.DataFrame,
    forecasts: pd.DataFrame,
    group_column: str,
    date_column: str,
    demand_column: str,
) -> None:
    demand_missing = {group_column, date_column, demand_column} - set(demand.columns)
    forecast_missing = {group_column, date_column, "forecast", "model"} - set(forecasts.columns)
    if demand_missing:
        raise ValueError(f"demand missing required columns: {sorted(demand_missing)}")
    if forecast_missing:
        raise ValueError(f"forecasts missing required columns: {sorted(forecast_missing)}")
    if demand.empty:
        raise ValueError("demand must not be empty")
    if forecasts.empty:
        raise ValueError("forecasts must not be empty")


def _model_uncertainty_source(model_forecast: pd.DataFrame) -> str:
    if "forecast_uncertainty_source" not in model_forecast.columns:
        return "unknown"
    values = sorted(str(value) for value in model_forecast["forecast_uncertainty_source"].unique())
    if len(values) == 1:
        return values[0]
    return "mixed"


def _annotate(frame: pd.DataFrame, **columns: object) -> pd.DataFrame:
    output = frame.copy()
    for column, value in columns.items():
        output[column] = value
    return output


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=6, freq="D")
    return pd.DataFrame(
        {
            "id": ["item_A"] * len(dates),
            "date": dates,
            "demand": [4.0, 4.0, 10.0, 12.0, 5.0, 4.0],
            "event_name_1": [pd.NA, pd.NA, "Holiday", "Holiday", pd.NA, pd.NA],
            "event_type_1": [pd.NA, pd.NA, "National", "National", pd.NA, pd.NA],
            "snap_CA": [0, 1, 0, 0, 0, 0],
            "sell_price": [2.0, 2.0, 1.5, 1.5, 2.0, 2.0],
            "sell_price_lag_7": [2.0, 2.0, 2.0, 2.0, 2.0, 2.0],
            "demand_rolling_std_lag_7": [0.5, 0.5, 3.0, 3.0, 0.5, 0.5],
            "zero_demand_rate_lag_28": [0.0, 0.0, 0.0, 0.0, 0.75, 0.75],
            "category_demand_zscore_lag_7": [0.2, 0.1, 2.5, 2.7, 0.2, 0.1],
        }
    )


def _demo_forecasts() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=7, freq="D")
    rows = []
    for model, source, base, upper in [
        ("point_envelope", "heuristic_point_envelope", 4.0, 4.5),
        ("conformal", "split_conformal_interval", 4.0, 12.0),
    ]:
        for horizon, date in enumerate(dates, start=1):
            rows.append(
                {
                    "id": "item_A",
                    "date": date,
                    "horizon": horizon,
                    "forecast": base,
                    "q_0.50": base,
                    "q_0.80": upper,
                    "q_0.90": upper,
                    "q_0.95": upper,
                    "forecast_uncertainty_source": source,
                    "model": model,
                }
            )
    return pd.DataFrame(rows)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build Phase 13 calendar-regime stress artifacts.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/calendar_regime_stress_report.md"),
        help="Markdown report output path.",
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=Path("reports/tables/calendar_regime_stress.csv"),
        help="Calendar-regime stress CSV output path.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    artifact = build_demo_regime_stress_artifact()
    write_regime_stress_artifacts(
        artifact=artifact,
        report_output=args.report_output,
        table_output=args.table_output,
    )
    print(f"wrote {args.report_output}")
    print(f"wrote {args.table_output}")


if __name__ == "__main__":
    main()
