from __future__ import annotations

import pandas as pd
import pytest

from src.evaluation.decision_regret import (
    build_demo_decision_regret_artifact,
    build_real_evidence_decision_regret_artifact,
    build_selection_regret_table,
    render_decision_regret_report,
)


def _validation_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 8.0,
                "calibration_error_q_0.80": 0.50,
                "total_cost": 110.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 3.0,
                "pinball_loss_q_0.80": 2.0,
                "calibration_error_q_0.80": 0.10,
                "total_cost": 60.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "service_level_90",
                "model": "overstocked",
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse": 4.0,
                "pinball_loss_q_0.80": 3.0,
                "calibration_error_q_0.80": 0.20,
                "total_cost": 85.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error_q_0.80": 0.20,
                "total_cost": 30.0,
            },
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 2.0,
                "pinball_loss_q_0.80": 1.0,
                "calibration_error_q_0.80": 0.05,
                "total_cost": 40.0,
            },
        ]
    )


def _test_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 9.0,
                "calibration_error_q_0.80": 0.55,
                "total_cost": 130.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 3.0,
                "pinball_loss_q_0.80": 2.5,
                "calibration_error_q_0.80": 0.12,
                "total_cost": 70.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "service_level_90",
                "model": "overstocked",
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse": 4.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error_q_0.80": 0.30,
                "total_cost": 90.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error_q_0.80": 0.20,
                "total_cost": 32.0,
            },
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 2.0,
                "pinball_loss_q_0.80": 1.0,
                "calibration_error_q_0.80": 0.05,
                "total_cost": 44.0,
            },
        ]
    )


def test_selection_regret_uses_validation_selection_and_test_costs() -> None:
    table = build_selection_regret_table(
        validation_table=_validation_table(),
        test_table=_test_table(),
        validation_label="validation_window",
        test_label="test_window",
    ).set_index("scenario")

    high_stockout = table.loc["high_stockout"]
    assert high_stockout["selected_by_rmse_model"] == "lowest_rmse"
    assert high_stockout["selected_by_rmse_policy"] == "point_safety_stock"
    assert high_stockout["selected_by_rmse_cost"] == 130.0
    assert high_stockout["selected_by_decision_model"] == "calibrated_quantile"
    assert high_stockout["selected_by_decision_policy"] == "newsvendor"
    assert high_stockout["selected_by_decision_cost"] == 70.0
    assert high_stockout["oracle_best_cost"] == 70.0
    assert high_stockout["regret_vs_oracle"] == 0.0
    assert high_stockout["rmse_regret_vs_oracle"] == 60.0
    assert high_stockout["regret_reduction_vs_rmse_selection"] == 60.0
    assert high_stockout["validation_period"] == "validation_window"
    assert high_stockout["test_period"] == "test_window"
    assert high_stockout["oracle_label"] == "retrospective_test_oracle_upper_bound"

    balanced = table.loc["balanced"]
    assert balanced["selected_by_rmse_model"] == "lowest_rmse"
    assert balanced["selected_by_decision_model"] == "lowest_rmse"
    assert balanced["selected_by_decision_cost"] == 32.0
    assert balanced["regret_reduction_vs_rmse_selection"] == 0.0


def test_selection_regret_compares_pinball_and_calibration_selection() -> None:
    table = build_selection_regret_table(
        validation_table=_validation_table(),
        test_table=_test_table(),
    ).set_index("scenario")

    high_stockout = table.loc["high_stockout"]
    assert high_stockout["selected_by_pinball_model"] == "calibrated_quantile"
    assert high_stockout["selected_by_pinball_cost"] == 70.0
    assert high_stockout["selected_by_calibration_source"] == "residual_calibrated_quantile"
    assert high_stockout["selected_by_calibration_cost"] == 70.0
    assert high_stockout["policy_selection_stability"] == 0.75


def test_selection_regret_errors_when_validation_choice_is_absent_from_test() -> None:
    missing_candidate_test = _test_table()
    missing_candidate_test = missing_candidate_test[
        ~(
            missing_candidate_test["scenario"].eq("high_stockout")
            & missing_candidate_test["model"].eq("lowest_rmse")
        )
    ]

    with pytest.raises(ValueError, match="missing test row"):
        build_selection_regret_table(_validation_table(), missing_candidate_test)


def test_decision_regret_report_labels_oracle_as_retrospective_bound() -> None:
    table = build_selection_regret_table(_validation_table(), _test_table())
    markdown = render_decision_regret_report({"selection_regret": table})

    assert "forecast accuracy != decision quality" in markdown
    assert "retrospective upper bound" in markdown
    assert "selected_by_rmse_cost" in markdown
    assert "regret_reduction_vs_rmse_selection" in markdown


def test_demo_decision_regret_artifact_contains_report_and_source_table() -> None:
    artifact = build_demo_decision_regret_artifact()

    assert set(artifact.tables) == {"selection_regret"}
    assert "Decision Regret" in artifact.markdown
    assert "selected_by_decision_cost" in artifact.tables["selection_regret"].columns


def test_real_evidence_decision_regret_uses_scale_table_groups() -> None:
    scale_table = pd.DataFrame(
        [
            {
                "max_items": 100,
                "lead_time_days": 1,
                "scenario": "high_stockout_penalty",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 8.0,
                "calibration_error": 0.50,
                "total_cost": 130.0,
            },
            {
                "max_items": 100,
                "lead_time_days": 1,
                "scenario": "high_stockout_penalty",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 3.0,
                "pinball_loss_q_0.80": 2.0,
                "calibration_error": 0.10,
                "total_cost": 70.0,
            },
            {
                "max_items": 250,
                "lead_time_days": 7,
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error": 0.20,
                "total_cost": 42.0,
            },
            {
                "max_items": 250,
                "lead_time_days": 7,
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "higher_rmse_lower_cost",
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse": 2.0,
                "pinball_loss_q_0.80": 3.0,
                "calibration_error": 0.12,
                "total_cost": 35.0,
            },
        ]
    )

    artifact = build_real_evidence_decision_regret_artifact(scale_table)
    table = artifact.tables["selection_regret"]

    assert len(table) == 2
    assert {"max_items", "lead_time_days", "scenario"} <= set(table.columns)
    assert "selection analysis over refreshed decision-evidence rows" in artifact.markdown
    high_stockout = table[table["scenario"].eq("high_stockout_penalty")].iloc[0]
    assert high_stockout["selected_by_rmse_cost"] == 130.0
    assert high_stockout["selected_by_decision_cost"] == 70.0
    assert high_stockout["regret_reduction_vs_rmse_selection"] == 60.0


def test_real_evidence_decision_regret_ignores_smoke_grid_rows_by_default() -> None:
    scale_table = pd.DataFrame(
        [
            {
                "grid_mode": "full",
                "max_items": 100,
                "lead_time_days": 1,
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "full_low_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error": 0.20,
                "total_cost": 50.0,
            },
            {
                "grid_mode": "full",
                "max_items": 100,
                "lead_time_days": 1,
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "full_better_decision",
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse": 2.0,
                "pinball_loss_q_0.80": 2.0,
                "calibration_error": 0.10,
                "total_cost": 40.0,
            },
            {
                "grid_mode": "smoke",
                "max_items": 250,
                "lead_time_days": 1,
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "smoke_probe",
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse": 0.5,
                "pinball_loss_q_0.80": 1.0,
                "calibration_error": 0.05,
                "total_cost": 1.0,
            },
        ]
    )

    artifact = build_real_evidence_decision_regret_artifact(scale_table)
    table = artifact.tables["selection_regret"]

    assert table["max_items"].tolist() == [100]
    assert "smoke_probe" not in set(table.filter(like="_model").astype(str).stack())
