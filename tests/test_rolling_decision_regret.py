from __future__ import annotations

import pandas as pd

from src.evaluation.rolling_decision_regret import (
    build_demo_rolling_decision_regret_artifact,
    build_rolling_decision_regret_table,
    render_rolling_decision_regret_report,
)


def _validation_evidence() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "rolling_window_id": "w0",
                "max_items": 4,
                "lead_time_days": 1,
                "scenario": "high_stockout",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "policy": "point_safety_stock",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 9.0,
                "calibration_error_q_0.80": 0.50,
                "total_cost": 120.0,
                "holding_cost": 20.0,
                "stockout_cost": 100.0,
                "fill_rate": 0.72,
            },
            {
                "rolling_window_id": "w0",
                "max_items": 4,
                "lead_time_days": 1,
                "scenario": "high_stockout",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "policy": "newsvendor",
                "rmse": 3.0,
                "pinball_loss_q_0.80": 2.0,
                "calibration_error_q_0.80": 0.10,
                "total_cost": 70.0,
                "holding_cost": 45.0,
                "stockout_cost": 25.0,
                "fill_rate": 0.91,
            },
            {
                "rolling_window_id": "w0",
                "max_items": 4,
                "lead_time_days": 1,
                "scenario": "high_stockout",
                "model": "test_oracle_only",
                "forecast_uncertainty_source": "split_conformal_interval",
                "policy": "cvar_robust",
                "rmse": 5.0,
                "pinball_loss_q_0.80": 5.0,
                "calibration_error_q_0.80": 0.40,
                "total_cost": 95.0,
                "holding_cost": 80.0,
                "stockout_cost": 15.0,
                "fill_rate": 0.89,
            },
        ]
    )


def _test_evidence() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "rolling_window_id": "w0",
                "max_items": 4,
                "lead_time_days": 1,
                "scenario": "high_stockout",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "policy": "point_safety_stock",
                "rmse": 0.5,
                "pinball_loss_q_0.80": 8.0,
                "calibration_error_q_0.80": 0.45,
                "total_cost": 150.0,
                "holding_cost": 30.0,
                "stockout_cost": 120.0,
                "fill_rate": 0.70,
            },
            {
                "rolling_window_id": "w0",
                "max_items": 4,
                "lead_time_days": 1,
                "scenario": "high_stockout",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "policy": "newsvendor",
                "rmse": 3.5,
                "pinball_loss_q_0.80": 2.2,
                "calibration_error_q_0.80": 0.12,
                "total_cost": 80.0,
                "holding_cost": 50.0,
                "stockout_cost": 30.0,
                "fill_rate": 0.90,
            },
            {
                "rolling_window_id": "w0",
                "max_items": 4,
                "lead_time_days": 1,
                "scenario": "high_stockout",
                "model": "test_oracle_only",
                "forecast_uncertainty_source": "split_conformal_interval",
                "policy": "cvar_robust",
                "rmse": 4.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error_q_0.80": 0.20,
                "total_cost": 60.0,
                "holding_cost": 55.0,
                "stockout_cost": 5.0,
                "fill_rate": 0.96,
            },
        ]
    )


def test_rolling_regret_selects_on_validation_and_evaluates_on_test() -> None:
    table = build_rolling_decision_regret_table(_validation_evidence(), _test_evidence())

    assert set(table["selection_strategy"]) == {
        "select_by_rmse",
        "select_by_pinball_loss",
        "select_by_quantile_calibration_error",
        "select_by_validation_inventory_cost",
        "oracle_best_test_cost",
    }

    rmse_row = table.set_index("selection_strategy").loc["select_by_rmse"]
    assert rmse_row["selected_forecast_model"] == "lowest_rmse"
    assert rmse_row["validation_rmse"] == 1.0
    assert rmse_row["test_total_inventory_cost"] == 150.0
    assert rmse_row["oracle_best_test_cost"] == 60.0
    assert rmse_row["regret_vs_oracle"] == 90.0
    assert rmse_row["regret_reduction_vs_rmse_selection"] == 0.0

    decision_row = table.set_index("selection_strategy").loc["select_by_validation_inventory_cost"]
    assert decision_row["selected_forecast_model"] == "calibrated_quantile"
    assert decision_row["selected_policy"] == "newsvendor"
    assert decision_row["validation_inventory_cost"] == 70.0
    assert decision_row["test_total_inventory_cost"] == 80.0
    assert decision_row["test_stockout_cost"] == 30.0
    assert decision_row["test_fill_rate"] == 0.90
    assert decision_row["regret_vs_oracle"] == 20.0
    assert decision_row["regret_reduction_vs_rmse_selection"] == 70.0


def test_rolling_oracle_uses_test_rows_only_for_benchmark_comparison() -> None:
    table = build_rolling_decision_regret_table(_validation_evidence(), _test_evidence())
    rows = table.set_index("selection_strategy")

    assert rows.loc["oracle_best_test_cost", "selected_forecast_model"] == "test_oracle_only"
    assert rows.loc["oracle_best_test_cost", "test_total_inventory_cost"] == 60.0
    assert rows.loc["oracle_best_test_cost", "regret_vs_oracle"] == 0.0
    assert (
        rows.loc["select_by_validation_inventory_cost", "selected_forecast_model"]
        != (rows.loc["oracle_best_test_cost", "selected_forecast_model"])
    )


def test_rolling_report_distinguishes_same_surface_and_rolling_setups() -> None:
    table = build_rolling_decision_regret_table(_validation_evidence(), _test_evidence())
    markdown = render_rolling_decision_regret_report({"rolling_decision_regret": table})

    assert "Rolling Validation/Test Decision Regret" in markdown
    assert "same-surface decision regret" in markdown
    assert "rolling validation/test decision regret" in markdown
    assert "forecast accuracy != decision quality" in markdown


def test_demo_rolling_decision_regret_artifact_runs_without_raw_m5_data() -> None:
    artifact = build_demo_rolling_decision_regret_artifact()
    table = artifact.tables["rolling_decision_regret"]

    assert "Rolling Validation/Test" in artifact.markdown
    assert not table.empty
    assert {
        "selection_strategy",
        "selected_forecast_model",
        "selected_uncertainty_source",
        "selected_policy",
        "validation_rmse",
        "validation_pinball_loss",
        "validation_calibration_error",
        "validation_inventory_cost",
        "test_total_inventory_cost",
        "test_holding_cost",
        "test_stockout_cost",
        "test_fill_rate",
        "oracle_best_test_cost",
        "regret_vs_oracle",
        "regret_reduction_vs_rmse_selection",
    } <= set(table.columns)
