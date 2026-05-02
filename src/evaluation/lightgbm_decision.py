from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation.main_experiment import build_baseline_forecast_set, run_main_experiment
from src.forecasting.lightgbm_models import ModelFactory, build_lightgbm_forecast_set


@dataclass(frozen=True)
class LightGbmDecisionArtifact:
    """Markdown plus source tables for the Phase 9 LightGBM decision report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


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
    markdown = render_lightgbm_decision_report(tables, estimator_note=estimator_note)
    return LightGbmDecisionArtifact(markdown=markdown, tables=tables)


def render_lightgbm_decision_report(
    tables: dict[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: LightGBM Decision Report",
    estimator_note: str = (
        "This artifact was generated with the optional native LightGBM dependency."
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
            "- This demo report uses synthetic demand unless regenerated on local M5 CSVs.\n"
            "- LightGBM hyperparameters are conservative defaults, not leaderboard tuning.\n"
            "- Inventory costs remain simulated scenario outcomes."
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def write_demo_lightgbm_decision_report(
    output_path: Path,
    model_factory: ModelFactory | None = None,
) -> LightGbmDecisionArtifact:
    """Write the small Phase 9 LightGBM decision report to disk."""
    artifact = build_demo_lightgbm_decision_artifact(model_factory=model_factory)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(artifact.markdown, encoding="utf-8")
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
    parser.add_argument("--output", type=Path, default=None, help="Optional Markdown output path.")
    parser.add_argument(
        "--structural-smoke-estimator",
        action="store_true",
        help=(
            "Use a deterministic injected estimator for report plumbing when native LightGBM "
            "or libomp is unavailable. The report labels this limitation."
        ),
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    model_factory = _structural_smoke_model_factory if args.structural_smoke_estimator else None
    artifact = build_demo_lightgbm_decision_artifact(model_factory=model_factory)
    if args.output is None:
        print(artifact.markdown)
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(artifact.markdown, encoding="utf-8")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
