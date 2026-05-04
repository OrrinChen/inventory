from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation.forecast_metrics import (
    evaluate_point_forecast,
    interval_coverage,
    mean_interval_width,
    pinball_loss,
    quantile_calibration_error,
    quantile_coverage,
)
from src.evaluation.stress_tests import load_cost_scenarios
from src.forecasting.calibration import calibrate_quantile_forecasts
from src.forecasting.conformal_intervals import build_split_conformal_intervals
from src.forecasting.moving_average import moving_average_forecast
from src.forecasting.naive import naive_forecast
from src.forecasting.seasonal_naive import seasonal_naive_forecast
from src.inventory.cost_model import CostConfig
from src.inventory.policies import (
    CvarRobustPolicy,
    ForecastOrderUpToPolicy,
    NewsvendorQuantilePolicy,
    PointForecastSafetyStockPolicy,
    ServiceLevelPolicy,
)
from src.inventory.simulator import (
    InventorySimulationConfig,
    simulate_policy_set,
    simulate_policy_set_summary_only,
)

QUANTILE_Z_SCORES = {
    0.50: 0.0,
    0.80: 0.8416212336,
    0.90: 1.2815515655,
    0.95: 1.6448536270,
}


@dataclass(frozen=True)
class MainExperimentResult:
    """Forecast metrics, decision summaries, and daily traces from the main experiment."""

    daily: pd.DataFrame
    summary: pd.DataFrame
    forecast_metrics: pd.DataFrame
    main_table: pd.DataFrame


PolicyFactory = Callable[[CostConfig], Iterable[ForecastOrderUpToPolicy]]


def run_main_experiment(
    demand: pd.DataFrame,
    forecasts: pd.DataFrame,
    scenario_path: Path | None = None,
    scenario_names: Iterable[str] | None = None,
    cost_scenarios: Mapping[str, CostConfig] | None = None,
    policies: Iterable[ForecastOrderUpToPolicy] | None = None,
    policy_factory: PolicyFactory | None = None,
    initial_inventory: float | Mapping[str, float] = 0.0,
    lead_time_days: int = 1,
    group_column: str = "id",
    date_column: str = "date",
    demand_column: str = "demand",
    forecast_column: str = "forecast",
    summary_only: bool = False,
) -> MainExperimentResult:
    """Run the RMSE-vs-inventory-cost experiment across models, policies, and scenarios."""
    _validate_main_inputs(
        demand=demand,
        forecasts=forecasts,
        group_column=group_column,
        date_column=date_column,
        demand_column=demand_column,
        forecast_column=forecast_column,
    )
    prepared_forecasts = add_heuristic_uncertainty_columns(forecasts, forecast_column)
    scenarios = _select_cost_scenarios(
        scenario_path=scenario_path,
        scenario_names=scenario_names,
        cost_scenarios=cost_scenarios,
    )
    forecast_metrics = evaluate_forecast_models(
        demand=demand,
        forecasts=prepared_forecasts,
        group_column=group_column,
        date_column=date_column,
        demand_column=demand_column,
        forecast_column=forecast_column,
    )

    daily_frames = []
    summary_frames = []
    for scenario_name, costs in scenarios.items():
        scenario_policies = (
            list(policies)
            if policies is not None
            else list((policy_factory or default_policy_factory)(costs))
        )
        for model_name, model_forecast in prepared_forecasts.groupby("model", sort=True):
            config = InventorySimulationConfig(
                initial_inventory=initial_inventory,
                lead_time_days=lead_time_days,
                group_column=group_column,
                date_column=date_column,
                demand_column=demand_column,
                forecast_column=forecast_column,
            )
            simulate = simulate_policy_set_summary_only if summary_only else simulate_policy_set
            comparison = simulate(
                demand=demand,
                forecast=model_forecast,
                policies=scenario_policies,
                config=config,
                costs=costs,
            )
            daily = (
                _annotate_result_frame(
                    comparison.daily,
                    scenario=scenario_name,
                    model=str(model_name),
                    holding_cost_per_unit=costs.holding_cost_per_unit,
                    stockout_cost_per_unit=costs.stockout_cost_per_unit,
                    lead_time_days=lead_time_days,
                )
                if not comparison.daily.empty
                else pd.DataFrame()
            )
            summary = _annotate_result_frame(
                comparison.summary,
                scenario=scenario_name,
                model=str(model_name),
                holding_cost_per_unit=costs.holding_cost_per_unit,
                stockout_cost_per_unit=costs.stockout_cost_per_unit,
                lead_time_days=lead_time_days,
            )
            daily_frames.append(daily)
            summary_frames.append(summary)

    non_empty_daily = [frame for frame in daily_frames if not frame.empty]
    daily = pd.concat(non_empty_daily, ignore_index=True) if non_empty_daily else pd.DataFrame()
    summary = pd.concat(summary_frames, ignore_index=True)
    main_table = build_rmse_cost_rank_table(summary, forecast_metrics)
    return MainExperimentResult(
        daily=daily,
        summary=summary,
        forecast_metrics=forecast_metrics,
        main_table=main_table,
    )


def build_baseline_forecast_set(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    seasonal_period: int = 7,
    moving_average_window: int = 28,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Create policy-ready deterministic baseline forecasts for the main experiment."""
    return add_heuristic_uncertainty_columns(
        build_point_baseline_forecast_set(
            demand=demand,
            cutoff_date=cutoff_date,
            horizon=horizon,
            seasonal_period=seasonal_period,
            moving_average_window=moving_average_window,
            group_column=group_column,
            date_column=date_column,
            value_column=value_column,
        )
    )


def build_point_baseline_forecast_set(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    seasonal_period: int = 7,
    moving_average_window: int = 28,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Create deterministic point baseline forecasts without uncertainty columns."""
    forecasts = [
        naive_forecast(demand, cutoff_date, horizon, group_column, date_column, value_column),
        seasonal_naive_forecast(
            demand,
            cutoff_date,
            horizon,
            seasonal_period,
            group_column,
            date_column,
            value_column,
        ),
        moving_average_forecast(
            demand,
            cutoff_date,
            horizon,
            moving_average_window,
            group_column,
            date_column,
            value_column,
        ),
    ]
    return pd.concat(forecasts, ignore_index=True)


def build_calibrated_baseline_forecast_set(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    calibration_window_days: int = 28,
    quantiles: Iterable[float] = tuple(QUANTILE_Z_SCORES),
    seasonal_period: int = 7,
    moving_average_window: int = 28,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Create residual-calibrated quantile versions of deterministic baseline forecasts."""
    if calibration_window_days <= 0:
        raise ValueError("calibration_window_days must be positive")

    cutoff = pd.Timestamp(cutoff_date)
    calibration_cutoff = cutoff - pd.Timedelta(days=calibration_window_days)
    calibration_forecasts = build_point_baseline_forecast_set(
        demand=demand,
        cutoff_date=calibration_cutoff,
        horizon=calibration_window_days,
        seasonal_period=seasonal_period,
        moving_average_window=moving_average_window,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    target_forecasts = build_point_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        seasonal_period=seasonal_period,
        moving_average_window=moving_average_window,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    return calibrate_quantile_forecasts(
        forecasts=target_forecasts,
        calibration_actuals=demand,
        calibration_forecasts=calibration_forecasts,
        quantiles=quantiles,
        group_column=group_column,
        date_column=date_column,
        actual_column=value_column,
    )


def build_conformal_baseline_forecast_set(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    calibration_window_days: int = 28,
    confidence_levels: Iterable[float] = tuple(QUANTILE_Z_SCORES),
    seasonal_period: int = 7,
    moving_average_window: int = 28,
    group_column: str = "id",
    date_column: str = "date",
    value_column: str = "demand",
) -> pd.DataFrame:
    """Create split-conformal interval versions of deterministic baseline forecasts."""
    if calibration_window_days <= 0:
        raise ValueError("calibration_window_days must be positive")

    cutoff = pd.Timestamp(cutoff_date)
    calibration_cutoff = cutoff - pd.Timedelta(days=calibration_window_days)
    calibration_forecasts = build_point_baseline_forecast_set(
        demand=demand,
        cutoff_date=calibration_cutoff,
        horizon=calibration_window_days,
        seasonal_period=seasonal_period,
        moving_average_window=moving_average_window,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    target_forecasts = build_point_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        seasonal_period=seasonal_period,
        moving_average_window=moving_average_window,
        group_column=group_column,
        date_column=date_column,
        value_column=value_column,
    )
    return build_split_conformal_intervals(
        forecasts=target_forecasts,
        calibration_actuals=demand,
        calibration_forecasts=calibration_forecasts,
        confidence_levels=confidence_levels,
        group_column=group_column,
        date_column=date_column,
        actual_column=value_column,
    )


def add_heuristic_uncertainty_columns(
    forecasts: pd.DataFrame,
    forecast_column: str = "forecast",
    quantiles: Iterable[float] = tuple(QUANTILE_Z_SCORES),
    min_std: float = 1.0,
) -> pd.DataFrame:
    """Add transparent point-forecast uncertainty proxies for policy compatibility.

    The generated columns are not calibrated probabilistic forecasts. They are a deterministic
    envelope around point forecasts so every implemented policy can run before Phase 7 calibration.
    """
    if forecast_column not in forecasts.columns:
        raise ValueError(f"forecasts missing required column: {forecast_column}")
    if min_std <= 0:
        raise ValueError("min_std must be positive")

    output = forecasts.copy()
    forecast_values = output[forecast_column].astype(float).clip(lower=0.0)
    generated = False
    if "forecast_std" not in output.columns:
        output["forecast_std"] = np.sqrt(np.maximum(forecast_values, min_std))
        generated = True
    else:
        missing_std = output["forecast_std"].isna()
        if missing_std.any():
            output.loc[missing_std, "forecast_std"] = np.sqrt(
                np.maximum(forecast_values[missing_std], min_std)
            )
            generated = True

    std = output["forecast_std"].astype(float).clip(lower=min_std)
    for quantile in quantiles:
        _validate_quantile(quantile)
        column = _quantile_column_name(quantile)
        heuristic_quantile = (
            forecast_values + QUANTILE_Z_SCORES.get(round(float(quantile), 2), 0.0) * std
        ).clip(lower=0.0)
        if column in output.columns:
            missing_quantile = output[column].isna()
            if missing_quantile.any():
                output.loc[missing_quantile, column] = heuristic_quantile[missing_quantile]
                generated = True
            continue
        output[column] = heuristic_quantile
        generated = True

    if "forecast_uncertainty_source" not in output.columns:
        source = "heuristic_point_envelope" if generated else "provided_quantiles"
        output["forecast_uncertainty_source"] = source
    return output


def evaluate_forecast_models(
    demand: pd.DataFrame,
    forecasts: pd.DataFrame,
    group_column: str = "id",
    date_column: str = "date",
    demand_column: str = "demand",
    forecast_column: str = "forecast",
) -> pd.DataFrame:
    """Evaluate each forecast model on point and available quantile metrics."""
    metrics = []
    for model_name, model_forecast in forecasts.groupby("model", sort=True):
        point_metrics = evaluate_point_forecast(
            actuals=demand,
            forecasts=model_forecast,
            group_column=group_column,
            date_column=date_column,
            actual_column=demand_column,
            forecast_column=forecast_column,
        )
        joined = _join_actuals(
            demand=demand,
            forecast=model_forecast,
            group_column=group_column,
            date_column=date_column,
            demand_column=demand_column,
        )
        record: dict[str, float | str] = {
            "model": str(model_name),
            "forecast_uncertainty_source": _model_uncertainty_source(model_forecast),
            **point_metrics,
        }
        for quantile in [0.50, 0.80, 0.90, 0.95]:
            column = _quantile_column_name(quantile)
            if column in joined.columns:
                record[f"pinball_loss_q_{quantile:.2f}"] = pinball_loss(
                    joined[demand_column],
                    joined[column],
                    quantile=quantile,
                )
                record[f"coverage_q_{quantile:.2f}"] = quantile_coverage(
                    joined[demand_column],
                    joined[column],
                )
                record[f"calibration_error_q_{quantile:.2f}"] = quantile_calibration_error(
                    joined[demand_column],
                    joined[column],
                    quantile=quantile,
                )
            lower_column = f"interval_{quantile:.2f}_lower"
            upper_column = f"interval_{quantile:.2f}_upper"
            if (
                lower_column in joined.columns
                and upper_column in joined.columns
                and not joined[[lower_column, upper_column]].isna().any().any()
            ):
                record[f"interval_coverage_{quantile:.2f}"] = interval_coverage(
                    joined[demand_column],
                    joined[lower_column],
                    joined[upper_column],
                )
                record[f"interval_width_{quantile:.2f}"] = mean_interval_width(
                    joined[lower_column],
                    joined[upper_column],
                )
        metrics.append(record)

    frame = pd.DataFrame(metrics).sort_values("model").reset_index(drop=True)
    frame["rmse_rank"] = frame["rmse"].rank(method="dense", ascending=True)
    return frame


def build_rmse_cost_rank_table(
    decision_summary: pd.DataFrame,
    forecast_metrics: pd.DataFrame,
) -> pd.DataFrame:
    """Join forecast metrics to decision metrics and rank inventory cost within policy/scenario."""
    required_summary = {"scenario", "policy", "model", "total_cost"}
    required_metrics = {"model", "rmse", "rmse_rank"}
    summary_missing = required_summary - set(decision_summary.columns)
    metrics_missing = required_metrics - set(forecast_metrics.columns)
    if summary_missing:
        raise ValueError(f"decision summary missing required columns: {sorted(summary_missing)}")
    if metrics_missing:
        raise ValueError(f"forecast metrics missing required columns: {sorted(metrics_missing)}")

    table = decision_summary.merge(forecast_metrics, on="model", how="left", validate="many_to_one")
    if table["rmse"].isna().any():
        missing_models = sorted(table.loc[table["rmse"].isna(), "model"].unique())
        raise ValueError(f"decision summary has models without forecast metrics: {missing_models}")

    table["inventory_cost_rank"] = table.groupby(["scenario", "policy"])["total_cost"].rank(
        method="dense",
        ascending=True,
    )
    table["rank_gap"] = table["inventory_cost_rank"] - table["rmse_rank"]
    table["policy_stability"] = table.groupby(["model", "policy"])["total_cost"].transform(
        lambda values: float(values.std(ddof=0))
    )
    if {"tail_shortage_risk", "stockout_cost_per_unit"} <= set(table.columns):
        table["cvar_shortage_cost"] = table["tail_shortage_risk"] * table["stockout_cost_per_unit"]

    sort_columns = ["scenario", "policy", "inventory_cost_rank", "rmse_rank", "model"]
    return table.sort_values(sort_columns).reset_index(drop=True)


def default_policy_factory(costs: CostConfig) -> list[ForecastOrderUpToPolicy]:
    """Build the Phase 6 default policy set for a cost scenario."""
    return [
        PointForecastSafetyStockPolicy(
            name="point_safety_stock",
            forecast_window_days=1,
            safety_factor=1.0,
        ),
        NewsvendorQuantilePolicy(
            name="newsvendor",
            forecast_window_days=1,
            costs=costs,
        ),
        ServiceLevelPolicy(
            name="service_level_90",
            forecast_window_days=1,
            target_service_level=0.9,
        ),
        CvarRobustPolicy(
            name="cvar_robust",
            forecast_window_days=1,
            base_quantile=0.8,
            tail_quantiles=[0.9, 0.95],
            tail_risk_weight=0.5,
        ),
    ]


def _select_cost_scenarios(
    scenario_path: Path | None,
    scenario_names: Iterable[str] | None,
    cost_scenarios: Mapping[str, CostConfig] | None,
) -> dict[str, CostConfig]:
    scenarios = (
        dict(cost_scenarios)
        if cost_scenarios is not None
        else load_cost_scenarios(scenario_path or Path("configs/cost_scenarios.yaml"))
    )
    selected_names = list(scenario_names or scenarios.keys())
    selected = {}
    for name in selected_names:
        if name not in scenarios:
            raise ValueError(f"unknown cost scenario: {name}")
        selected[str(name)] = scenarios[name]
    return selected


def _validate_main_inputs(
    demand: pd.DataFrame,
    forecasts: pd.DataFrame,
    group_column: str,
    date_column: str,
    demand_column: str,
    forecast_column: str,
) -> None:
    demand_missing = {group_column, date_column, demand_column} - set(demand.columns)
    forecast_missing = {group_column, date_column, forecast_column, "model"} - set(
        forecasts.columns
    )
    if demand_missing:
        raise ValueError(f"demand missing required columns: {sorted(demand_missing)}")
    if forecast_missing:
        raise ValueError(f"forecasts missing required columns: {sorted(forecast_missing)}")
    if demand.empty:
        raise ValueError("demand must not be empty")
    if forecasts.empty:
        raise ValueError("forecasts must not be empty")


def _join_actuals(
    demand: pd.DataFrame,
    forecast: pd.DataFrame,
    group_column: str,
    date_column: str,
    demand_column: str,
) -> pd.DataFrame:
    actual = demand[[group_column, date_column, demand_column]].copy()
    predicted = forecast.copy()
    actual[date_column] = pd.to_datetime(actual[date_column])
    predicted[date_column] = pd.to_datetime(predicted[date_column])
    joined = predicted.merge(
        actual,
        on=[group_column, date_column],
        how="left",
        validate="one_to_one",
    )
    if joined[demand_column].isna().any():
        missing_count = int(joined[demand_column].isna().sum())
        raise ValueError(f"forecast has {missing_count} rows with missing actual demand")
    return joined


def _model_uncertainty_source(model_forecast: pd.DataFrame) -> str:
    if "forecast_uncertainty_source" not in model_forecast.columns:
        return "unknown"
    values = sorted(str(value) for value in model_forecast["forecast_uncertainty_source"].unique())
    if len(values) == 1:
        return values[0]
    return "mixed"


def _annotate_result_frame(frame: pd.DataFrame, **columns: object) -> pd.DataFrame:
    output = frame.copy()
    for column, value in columns.items():
        output[column] = value
    return output


def _quantile_column_name(quantile: float) -> str:
    return f"q_{quantile:.2f}"


def _validate_quantile(quantile: float) -> None:
    if quantile <= 0 or quantile >= 1:
        raise ValueError("quantiles must be between 0 and 1")


def _demo_demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=14, freq="D")
    values = [10, 12, 11, 15, 9, 13, 14, 18, 16, 15, 20, 19, 21, 17]
    return pd.DataFrame({"id": "demo_item", "date": dates, "demand": values})


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the O1 RMSE-vs-inventory-cost experiment.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument("--cost-scenarios", type=Path, default=Path("configs/cost_scenarios.yaml"))
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    full_demand = _demo_demand()
    cutoff = pd.Timestamp("2020-01-10")
    horizon = 4
    forecasts = build_baseline_forecast_set(
        demand=full_demand,
        cutoff_date=cutoff,
        horizon=horizon,
        moving_average_window=3,
    )
    evaluation_demand = full_demand[
        (full_demand["date"] > cutoff)
        & (full_demand["date"] <= cutoff + pd.Timedelta(days=horizon))
    ]
    result = run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        scenario_path=args.cost_scenarios,
        scenario_names=["balanced", "high_stockout_penalty"],
        initial_inventory=20.0,
        lead_time_days=1,
    )
    columns = [
        "scenario",
        "policy",
        "model",
        "rmse",
        "rmse_rank",
        "total_cost",
        "inventory_cost_rank",
        "fill_rate",
    ]
    print(result.main_table[columns].to_string(index=False))


if __name__ == "__main__":
    main()
