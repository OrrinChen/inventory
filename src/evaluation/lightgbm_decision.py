from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.m5_loader import (
    DataSubsetConfig,
    build_item_store_demand,
    data_paths_from_config,
    load_m5_frames,
    load_subset_config,
)
from src.evaluation.main_experiment import build_baseline_forecast_set, run_main_experiment
from src.forecasting.lightgbm_models import ModelFactory, build_lightgbm_forecast_set


@dataclass(frozen=True)
class LightGbmDecisionArtifact:
    """Markdown plus source tables for the Phase 9 LightGBM decision report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


@dataclass(frozen=True)
class LightGbmDecisionConfig:
    """Configuration for a local-M5 LightGBM decision report refresh."""

    data_config_path: Path = Path("configs/data_subset.yaml")
    cost_scenario_path: Path = Path("configs/cost_scenarios.yaml")
    categories: tuple[str, ...] = ("FOODS",)
    departments: tuple[str, ...] = ("FOODS_1",)
    stores: tuple[str, ...] = ("CA_1", "CA_2", "CA_3")
    max_items: int = 20
    horizon_days: int = 28
    calibration_window_days: int = 28
    initial_inventory: float = 0.0
    lead_time_days: int = 3
    scenario_names: tuple[str, ...] = (
        "balanced",
        "high_stockout_penalty",
        "high_overstock_penalty",
    )
    lag_days: tuple[int, ...] = (1, 7, 28)
    rolling_windows: tuple[int, ...] = (7, 28)


def build_demo_lightgbm_decision_artifact(
    model_factory: ModelFactory | None = None,
) -> LightGbmDecisionArtifact:
    """Build a small no-M5 Phase 9 report comparing LightGBM rows with baselines."""
    demand = _demo_demand()
    cutoff = pd.Timestamp("2020-02-05")
    horizon = 7
    evaluation_demand = demand[
        (demand["date"] > cutoff) & (demand["date"] <= cutoff + pd.Timedelta(days=horizon))
    ].copy()
    baseline_forecasts = build_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        seasonal_period=7,
        moving_average_window=7,
    )
    lightgbm_forecasts = build_lightgbm_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        calibration_window_days=7,
        lag_days=(1, 2, 7),
        rolling_windows=(3, 7),
        model_factory=model_factory,
    )
    forecasts = pd.concat([baseline_forecasts, lightgbm_forecasts], ignore_index=True)
    result = run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        scenario_names=["balanced", "high_stockout_penalty"],
        initial_inventory=10.0,
        lead_time_days=1,
    )
    tables = {
        "forecast_metrics": result.forecast_metrics,
        "rmse_vs_inventory_cost": result.main_table,
    }
    estimator_note = (
        "This artifact was generated with an injected estimator for structural smoke validation; "
        "regenerate it with native LightGBM after the optional LightGBM/OpenMP runtime is "
        "available."
        if model_factory is not None
        else "This artifact was generated with the optional native LightGBM dependency."
    )
    markdown = render_lightgbm_decision_report(
        tables,
        estimator_note=estimator_note,
        data_scope_limitation=(
            "This demo report uses synthetic demand and validates report plumbing, "
            "not local M5 evidence."
        ),
    )
    return LightGbmDecisionArtifact(markdown=markdown, tables=tables)


def build_lightgbm_decision_artifact_from_demand(
    demand: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    horizon: int,
    scenario_names: list[str] | tuple[str, ...],
    initial_inventory: float,
    lead_time_days: int,
    model_factory: ModelFactory | None = None,
    estimator_note: str = (
        "This artifact was generated with the optional native LightGBM dependency."
    ),
    cost_scenario_path: Path = Path("configs/cost_scenarios.yaml"),
    calibration_window_days: int = 28,
    lag_days: tuple[int, ...] = (1, 7, 28),
    rolling_windows: tuple[int, ...] = (7, 28),
    data_scope_limitation: str = (
        "This report uses caller-provided demand data; when invoked through --real-m5, "
        "the demand comes from local ignored M5 CSVs."
    ),
) -> LightGbmDecisionArtifact:
    """Build a LightGBM decision report from an already-loaded demand table."""
    cutoff = pd.Timestamp(cutoff_date)
    evaluation_demand = demand[
        (pd.to_datetime(demand["date"]) > cutoff)
        & (pd.to_datetime(demand["date"]) <= cutoff + pd.Timedelta(days=horizon))
    ].copy()
    baseline_forecasts = build_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        seasonal_period=7,
        moving_average_window=28,
    )
    lightgbm_forecasts = build_lightgbm_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        calibration_window_days=calibration_window_days,
        lag_days=lag_days,
        rolling_windows=rolling_windows,
        model_factory=model_factory,
    )
    forecasts = pd.concat([baseline_forecasts, lightgbm_forecasts], ignore_index=True)
    result = run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        scenario_path=cost_scenario_path,
        scenario_names=scenario_names,
        initial_inventory=initial_inventory,
        lead_time_days=lead_time_days,
    )
    tables = {
        "forecast_metrics": result.forecast_metrics,
        "rmse_vs_inventory_cost": result.main_table,
    }
    markdown = render_lightgbm_decision_report(
        tables,
        estimator_note=estimator_note,
        data_scope_limitation=data_scope_limitation,
    )
    return LightGbmDecisionArtifact(markdown=markdown, tables=tables)


def build_real_m5_lightgbm_decision_artifact(
    config: LightGbmDecisionConfig | None = None,
    model_factory: ModelFactory | None = None,
) -> LightGbmDecisionArtifact:
    """Build a local-M5 LightGBM decision report from ignored raw M5 CSV inputs."""
    config = config or LightGbmDecisionConfig()
    subset_config = load_subset_config(config.data_config_path)
    frames = load_m5_frames(data_paths_from_config(subset_config))
    demand = build_item_store_demand(
        sales=frames.sales,
        calendar=frames.calendar,
        prices=frames.prices,
        subset=DataSubsetConfig(
            categories=config.categories,
            departments=config.departments,
            stores=config.stores,
            max_items=config.max_items,
        ),
        intermittent_lookback_days=_intermittent_lookback_days(subset_config),
    )
    demand["date"] = pd.to_datetime(demand["date"])
    last_date = pd.Timestamp(demand["date"].max())
    cutoff = last_date - pd.Timedelta(days=config.horizon_days)
    estimator_note = (
        "This artifact was regenerated on local ignored M5 CSVs with native LightGBM. "
        f"It uses max_items={config.max_items}, lead_time_days={config.lead_time_days}, "
        f"forecast_cutoff={cutoff.date()}, and scenario names={list(config.scenario_names)}."
        if model_factory is None
        else "This artifact used local-M5 demand with an injected estimator for structural tests."
    )
    return build_lightgbm_decision_artifact_from_demand(
        demand=demand,
        cutoff_date=cutoff,
        horizon=config.horizon_days,
        scenario_names=config.scenario_names,
        initial_inventory=config.initial_inventory,
        lead_time_days=config.lead_time_days,
        model_factory=model_factory,
        estimator_note=estimator_note,
        cost_scenario_path=config.cost_scenario_path,
        calibration_window_days=config.calibration_window_days,
        lag_days=config.lag_days,
        rolling_windows=config.rolling_windows,
        data_scope_limitation=(
            "This report was regenerated on local ignored M5 CSVs; it is not a synthetic "
            "demo artifact."
        ),
    )


def render_lightgbm_decision_report(
    tables: dict[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: LightGBM Decision Report",
    estimator_note: str = (
        "This artifact was generated with the optional native LightGBM dependency."
    ),
    data_scope_limitation: str = (
        "This report uses caller-provided demand data; demo mode uses synthetic fixtures."
    ),
) -> str:
    """Render the Phase 9 LightGBM report without making leaderboard claims."""
    forecast_metrics = tables["forecast_metrics"]
    main_table = tables["rmse_vs_inventory_cost"]
    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        (
            "## Scope\n\n"
            "This Phase 9 report adds LightGBM point and quantile baselines. It is not an M5 "
            "leaderboard exercise; the question is whether stronger forecasts still need "
            "decision-aware uncertainty evaluation.\n\n"
            f"{estimator_note}"
        ),
        (
            "## Feature Availability Assumptions\n\n"
            "- Demand-derived features use only observations at or before the forecast origin.\n"
            "- Target labels in training are observed no later than the cutoff date.\n"
            "- Future prices and unknown future events are not used in this LightGBM baseline.\n"
            "- Calendar features are limited to known date fields such as day of week and month."
        ),
        "## Forecast Metrics\n\n" + _markdown_table(_forecast_metric_view(forecast_metrics)),
        "## RMSE Rank vs Inventory Cost Rank\n\n"
        + _markdown_table(_decision_metric_view(main_table)),
        (
            "## Interpretation\n\n"
            "LightGBM rows are evaluated through the same lost-sales simulator, cost scenarios, "
            "and policies as the simpler baselines. The report should be read as a decision-cost "
            "comparison, not as proof of true Walmart inventory costs."
        ),
        (
            "## Known Limitations\n\n"
            f"- {data_scope_limitation}\n"
            "- LightGBM hyperparameters are conservative defaults, not leaderboard tuning.\n"
            "- Inventory costs remain simulated scenario outcomes."
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def write_lightgbm_decision_artifacts(
    artifact: LightGbmDecisionArtifact,
    output_path: Path,
    table_dir: Path | None = None,
) -> None:
    """Write the LightGBM Markdown report and optional source CSV tables."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(artifact.markdown, encoding="utf-8")
    if table_dir is None:
        return
    table_dir.mkdir(parents=True, exist_ok=True)
    artifact.tables["forecast_metrics"].to_csv(
        table_dir / "lightgbm_forecast_metrics.csv",
        index=False,
    )
    artifact.tables["rmse_vs_inventory_cost"].to_csv(
        table_dir / "lightgbm_rmse_vs_inventory_cost.csv",
        index=False,
    )


def write_demo_lightgbm_decision_report(
    output_path: Path,
    model_factory: ModelFactory | None = None,
) -> LightGbmDecisionArtifact:
    """Write the small Phase 9 LightGBM decision report to disk."""
    artifact = build_demo_lightgbm_decision_artifact(model_factory=model_factory)
    write_lightgbm_decision_artifacts(artifact, output_path)
    return artifact


class _StructuralSmokeRegressor:
    """Tiny deterministic estimator used only when native LightGBM cannot run locally."""

    def __init__(self, objective: str = "regression", alpha: float | None = None, **_: object):
        self.objective = objective
        self.alpha = alpha
        self.fitted_mean = 0.0

    def fit(self, features: pd.DataFrame, target: pd.Series) -> _StructuralSmokeRegressor:
        del features
        self.fitted_mean = float(target.mean()) + float(self.alpha or 0.0)
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        horizon_adjustment = features["horizon"].astype(float).to_numpy() * 0.1
        return np.repeat(self.fitted_mean, len(features)) + horizon_adjustment


def _structural_smoke_model_factory(**kwargs: object) -> _StructuralSmokeRegressor:
    return _StructuralSmokeRegressor(**kwargs)


def _demo_demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=45, freq="D")
    values = []
    for index, date in enumerate(dates):
        weekly = 4 if date.dayofweek >= 5 else 0
        trend = index * 0.2
        promotion_like_spike = 8 if date.day in {10, 11, 12} else 0
        values.append(12.0 + weekly + trend + promotion_like_spike)
    return pd.DataFrame(
        {
            "id": "demo_item",
            "store_id": "CA_1",
            "item_id": "FOODS_1_DEMO",
            "date": dates,
            "demand": values,
        }
    )


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _forecast_metric_view(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "model",
        "forecast_uncertainty_source",
        "rmse",
        "wape",
        "coverage_q_0.80",
        "calibration_error_q_0.80",
        "pinball_loss_q_0.80",
        "rmse_rank",
    ]
    return frame[[column for column in columns if column in frame.columns]].head(12)


def _decision_metric_view(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "scenario",
        "policy",
        "model",
        "forecast_uncertainty_source",
        "rmse_rank",
        "inventory_cost_rank",
        "rank_gap",
        "total_cost",
        "stockout_cost",
        "holding_cost",
        "fill_rate",
    ]
    return frame[[column for column in columns if column in frame.columns]].head(20)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build the Phase 9 LightGBM decision report.")
    parser.add_argument("--demo", action="store_true", help="Run a small synthetic demo report.")
    parser.add_argument("--real-m5", action="store_true", help="Run a local-M5 LightGBM report.")
    parser.add_argument("--output", type=Path, default=None, help="Optional Markdown output path.")
    parser.add_argument(
        "--table-dir",
        type=Path,
        default=None,
        help="Optional directory for LightGBM source CSV tables.",
    )
    parser.add_argument(
        "--structural-smoke-estimator",
        action="store_true",
        help=(
            "Use a deterministic injected estimator for report plumbing when native LightGBM "
            "or libomp is unavailable. The report labels this limitation."
        ),
    )
    parser.add_argument("--config", type=Path, default=Path("configs/data_subset.yaml"))
    parser.add_argument("--cost-scenarios", type=Path, default=Path("configs/cost_scenarios.yaml"))
    parser.add_argument("--category", action="append", dest="categories", default=None)
    parser.add_argument("--department", action="append", dest="departments", default=None)
    parser.add_argument("--store", action="append", dest="stores", default=None)
    parser.add_argument("--scenario", action="append", dest="scenarios", default=None)
    parser.add_argument("--max-items", type=int, default=20)
    parser.add_argument("--lead-time-days", type=int, default=3)
    parser.add_argument("--horizon-days", type=int, default=28)
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if args.demo and args.real_m5:
        parser.error("choose only one of --demo or --real-m5")
    if not args.demo and not args.real_m5:
        parser.print_help()
        return

    model_factory = _structural_smoke_model_factory if args.structural_smoke_estimator else None
    artifact = (
        build_demo_lightgbm_decision_artifact(model_factory=model_factory)
        if args.demo
        else build_real_m5_lightgbm_decision_artifact(
            LightGbmDecisionConfig(
                data_config_path=args.config,
                cost_scenario_path=args.cost_scenarios,
                categories=tuple(args.categories or ("FOODS",)),
                departments=tuple(args.departments or ("FOODS_1",)),
                stores=tuple(args.stores or ("CA_1", "CA_2", "CA_3")),
                max_items=args.max_items,
                horizon_days=args.horizon_days,
                lead_time_days=args.lead_time_days,
                scenario_names=tuple(
                    args.scenarios
                    or ("balanced", "high_stockout_penalty", "high_overstock_penalty")
                ),
            ),
            model_factory=model_factory,
        )
    )
    if args.output is None:
        print(artifact.markdown)
        return
    write_lightgbm_decision_artifacts(artifact, args.output, args.table_dir)
    print(f"wrote {args.output}")
    if args.table_dir is not None:
        print(f"wrote {args.table_dir}")


def _intermittent_lookback_days(config: dict[str, object]) -> int:
    feature_policy = config.get("feature_policy", {})
    if not isinstance(feature_policy, dict):
        return 28
    return int(feature_policy.get("intermittent_lookback_days", 28))


if __name__ == "__main__":
    main()
