from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation.lightgbm_decision import (
    build_demo_lightgbm_decision_artifact,
    build_lightgbm_decision_artifact_from_demand,
)
from src.evaluation.main_experiment import run_main_experiment
from src.forecasting.lightgbm_models import (
    build_lightgbm_feature_frames,
    build_lightgbm_forecast_set,
    lightgbm_point_forecast,
    lightgbm_quantile_forecast,
)
from src.inventory.cost_model import CostConfig
from src.inventory.policies import ForecastOrderUpToPolicy


class _FakeRegressor:
    def __init__(self, objective: str = "regression", alpha: float | None = None, **_: object):
        self.objective = objective
        self.alpha = alpha
        self.fitted_mean = 0.0

    def fit(self, features: pd.DataFrame, target: pd.Series) -> _FakeRegressor:
        del features
        offset = 0.0 if self.alpha is None else float(self.alpha)
        self.fitted_mean = float(target.mean()) + offset
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        horizon_adjustment = features["horizon"].astype(float).to_numpy() * 0.1
        return np.repeat(self.fitted_mean, len(features)) + horizon_adjustment


def _fake_model_factory(**kwargs: object) -> _FakeRegressor:
    return _FakeRegressor(**kwargs)


def _demand(values: list[float], start: str = "2020-01-01") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": "item_A",
            "store_id": "CA_1",
            "item_id": "FOODS_1_001",
            "date": pd.date_range(start, periods=len(values), freq="D"),
            "demand": values,
        }
    )


def test_lightgbm_features_ignore_demand_after_cutoff() -> None:
    values = [float(10 + (day % 5)) for day in range(30)]
    baseline = _demand(values)
    mutated_future = baseline.copy()
    mutated_future.loc[mutated_future["date"] > pd.Timestamp("2020-01-20"), "demand"] = 999.0

    original_frames = build_lightgbm_feature_frames(
        baseline,
        cutoff_date="2020-01-20",
        horizon=3,
        lag_days=[1, 2, 7],
        rolling_windows=[3],
    )
    mutated_frames = build_lightgbm_feature_frames(
        mutated_future,
        cutoff_date="2020-01-20",
        horizon=3,
        lag_days=[1, 2, 7],
        rolling_windows=[3],
    )

    pd.testing.assert_frame_equal(
        original_frames.future[original_frames.feature_columns],
        mutated_frames.future[mutated_frames.feature_columns],
    )
    pd.testing.assert_frame_equal(
        original_frames.training[original_frames.feature_columns + ["target"]],
        mutated_frames.training[mutated_frames.feature_columns + ["target"]],
    )
    assert original_frames.training["target_date"].max() <= pd.Timestamp("2020-01-20")
    assert original_frames.future["date"].min() == pd.Timestamp("2020-01-21")


def test_lightgbm_point_forecast_uses_policy_ready_schema_with_injected_estimator() -> None:
    forecasts = lightgbm_point_forecast(
        _demand([10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]),
        cutoff_date="2020-01-08",
        horizon=3,
        lag_days=[1, 2],
        rolling_windows=[2],
        model_factory=_fake_model_factory,
    )

    assert forecasts["model"].unique().tolist() == ["lightgbm_point"]
    assert forecasts["forecast_uncertainty_source"].unique().tolist() == ["lightgbm_point"]
    assert forecasts["horizon"].tolist() == [1, 2, 3]
    assert forecasts["date"].tolist() == list(pd.date_range("2020-01-09", periods=3, freq="D"))
    assert (forecasts["forecast"] >= 0).all()


def test_lightgbm_quantile_forecast_outputs_monotone_quantile_columns() -> None:
    forecasts = lightgbm_quantile_forecast(
        _demand([10, 12, 11, 13, 14, 16, 15, 18, 19, 17, 20]),
        cutoff_date="2020-01-08",
        horizon=3,
        quantiles=[0.50, 0.80, 0.95],
        lag_days=[1, 2],
        rolling_windows=[2],
        model_factory=_fake_model_factory,
    )

    assert forecasts["model"].unique().tolist() == ["lightgbm_quantile"]
    assert forecasts["forecast_uncertainty_source"].unique().tolist() == ["lightgbm_quantile"]
    assert set(forecasts.columns) >= {"forecast", "q_0.50", "q_0.80", "q_0.95"}
    assert forecasts["forecast"].equals(forecasts["q_0.50"])
    assert (forecasts["q_0.50"] <= forecasts["q_0.80"]).all()
    assert (forecasts["q_0.80"] <= forecasts["q_0.95"]).all()


def test_lightgbm_forecast_set_adds_quantile_calibrated_and_conformal_variants() -> None:
    demand = _demand([10, 12, 11, 13, 12, 14, 13, 15, 20, 19, 21, 22, 24, 23, 25])

    forecasts = build_lightgbm_forecast_set(
        demand,
        cutoff_date="2020-01-12",
        horizon=2,
        calibration_window_days=4,
        quantiles=[0.50, 0.80],
        conformal_confidence_levels=[0.80],
        lag_days=[1, 2],
        rolling_windows=[2],
        model_factory=_fake_model_factory,
    )

    assert set(forecasts["model"]) == {
        "lightgbm_point",
        "lightgbm_quantile",
        "lightgbm_point_residual_calibrated",
        "lightgbm_point_split_conformal",
    }
    assert forecasts.groupby("model")["horizon"].nunique().eq(2).all()
    assert (
        forecasts.loc[
            forecasts["model"].eq("lightgbm_point_residual_calibrated"),
            "forecast_uncertainty_source",
        ]
        .eq("residual_calibrated_quantile")
        .all()
    )
    conformal = forecasts[forecasts["model"].eq("lightgbm_point_split_conformal")]
    assert set(conformal.columns) >= {"interval_0.80_lower", "interval_0.80_upper", "q_0.80"}
    assert conformal["forecast_uncertainty_source"].eq("split_conformal_interval").all()


def test_lightgbm_rows_flow_through_inventory_cost_and_calibration_metrics() -> None:
    demand = _demand([10, 12, 11, 13, 12, 14, 13, 15, 20, 19, 21, 22, 24, 23, 25])
    cutoff = pd.Timestamp("2020-01-12")
    forecasts = lightgbm_quantile_forecast(
        demand,
        cutoff_date=cutoff,
        horizon=3,
        quantiles=[0.50, 0.80, 0.95],
        lag_days=[1, 2],
        rolling_windows=[2],
        model_factory=_fake_model_factory,
    )
    evaluation_demand = demand[(demand["date"] > cutoff) & (demand["date"] <= "2020-01-15")]

    result = run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        policies=[ForecastOrderUpToPolicy(name="point", forecast_window_days=1)],
        cost_scenarios={
            "balanced": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=3.0)
        },
        initial_inventory=10.0,
        lead_time_days=1,
    )
    row = result.main_table.iloc[0]

    assert row["model"] == "lightgbm_quantile"
    assert row["forecast_uncertainty_source"] == "lightgbm_quantile"
    assert "coverage_q_0.80" in result.main_table.columns
    assert "calibration_error_q_0.80" in result.main_table.columns
    assert set(result.main_table.columns) >= {
        "total_cost",
        "stockout_cost",
        "holding_cost",
        "fill_rate",
    }


def test_lightgbm_decision_report_keeps_decision_quality_as_main_story() -> None:
    artifact = build_demo_lightgbm_decision_artifact(model_factory=_fake_model_factory)

    assert "not an M5 leaderboard" in artifact.markdown
    assert "forecast accuracy != decision quality" in artifact.markdown
    assert "lightgbm_quantile" in artifact.markdown
    assert "coverage_q_0.80" in artifact.tables["forecast_metrics"].columns
    assert "fill_rate" in artifact.tables["rmse_vs_inventory_cost"].columns


def test_lightgbm_decision_artifact_from_demand_labels_real_m5_scope() -> None:
    artifact = build_lightgbm_decision_artifact_from_demand(
        demand=_demand([10, 12, 11, 13, 12, 14, 13, 15, 20, 19, 21, 22, 24, 23, 25]),
        cutoff_date="2020-01-12",
        horizon=3,
        scenario_names=["balanced"],
        initial_inventory=10.0,
        lead_time_days=1,
        model_factory=_fake_model_factory,
        estimator_note="Real-M5 path exercised with an injected estimator for tests.",
        calibration_window_days=4,
        lag_days=(1, 2),
        rolling_windows=(2,),
    )

    assert "Real-M5 path exercised" in artifact.markdown
    assert "lightgbm_point" in set(artifact.tables["rmse_vs_inventory_cost"]["model"])
    assert "lightgbm_quantile" in set(artifact.tables["rmse_vs_inventory_cost"]["model"])
    assert "not as proof of true Walmart inventory costs" in artifact.markdown
    assert "This demo report uses synthetic demand" not in artifact.markdown
