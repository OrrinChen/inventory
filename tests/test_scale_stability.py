from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.phase8_scale_runner import Phase8ChunkConfig, write_chunk_artifacts
from src.evaluation.scale_stability import (
    ScaleRunMetadata,
    ScaleStabilityConfig,
    _scale_grid_config_hash,
    annotate_scale_run_table,
    build_merged_chunk_scale_stability_artifact,
    build_scale_stability_tables,
    render_scale_stability_report,
    write_scale_stability_artifacts,
)


def _main_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "low_rmse",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 130.0,
                "inventory_cost_rank": 2.0,
                "rank_gap": 1.0,
                "fill_rate": 0.80,
                "stockout_cost": 40.0,
                "holding_cost": 90.0,
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "coverage_q_0.80": 0.70,
                "calibration_error_q_0.80": 0.10,
                "pinball_loss_q_0.80": 6.0,
            },
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "higher_rmse",
                "rmse": 2.0,
                "rmse_rank": 2.0,
                "total_cost": 100.0,
                "inventory_cost_rank": 1.0,
                "rank_gap": -1.0,
                "fill_rate": 0.90,
                "stockout_cost": 15.0,
                "holding_cost": 85.0,
                "forecast_uncertainty_source": "split_conformal_interval",
                "interval_coverage_0.80": 0.82,
                "interval_width_0.80": 4.0,
                "pinball_loss_q_0.80": 4.0,
            },
            {
                "scenario": "high_stockout_penalty",
                "policy": "newsvendor",
                "model": "low_rmse",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "total_cost": 300.0,
                "inventory_cost_rank": 1.0,
                "rank_gap": 0.0,
                "fill_rate": 0.95,
                "stockout_cost": 20.0,
                "holding_cost": 280.0,
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "coverage_q_0.80": 0.78,
                "calibration_error_q_0.80": 0.02,
                "pinball_loss_q_0.80": 5.0,
            },
        ]
    )


def test_annotate_scale_run_table_adds_regret_and_selection_fields() -> None:
    metadata = ScaleRunMetadata(
        max_items=100,
        item_count=100,
        item_store_count=300,
        store_count=3,
        horizon_days=28,
        lead_time_days=3,
    )

    annotated = annotate_scale_run_table(_main_table(), metadata)

    balanced = annotated[annotated["scenario"].eq("balanced")].set_index("model")
    assert balanced.loc["low_rmse", "rank_disagreement_flag"]
    assert balanced.loc["low_rmse", "cost_regret_vs_best"] == 30.0
    assert balanced.loc["higher_rmse", "cost_regret_vs_best"] == 0.0
    assert balanced.loc["low_rmse", "best_rmse_model"] == "low_rmse"
    assert balanced.loc["low_rmse", "best_inventory_cost_model"] == "higher_rmse"
    assert balanced.loc["higher_rmse", "fill_rate_delta"] == 0.10
    assert balanced.loc["higher_rmse", "stockout_cost_reduction"] == 25.0
    assert balanced.loc["low_rmse", "coverage_error"] == 0.10
    assert balanced.loc["higher_rmse", "coverage_error"] == 0.02


def test_build_scale_stability_tables_aggregates_by_lead_time_and_scenario() -> None:
    first = annotate_scale_run_table(
        _main_table(),
        ScaleRunMetadata(
            max_items=100,
            item_count=100,
            item_store_count=300,
            store_count=3,
            horizon_days=28,
            lead_time_days=1,
        ),
    )
    second = annotate_scale_run_table(
        _main_table(),
        ScaleRunMetadata(
            max_items=100,
            item_count=100,
            item_store_count=300,
            store_count=3,
            horizon_days=28,
            lead_time_days=3,
        ),
    )

    tables = build_scale_stability_tables([first, second])

    assert set(tables) == {
        "m5_scale_stability",
        "rank_disagreement_by_lead_time",
        "rank_disagreement_by_cost_scenario",
    }
    assert "pinball_loss_q_0.80" in tables["m5_scale_stability"].columns
    lead_table = tables["rank_disagreement_by_lead_time"].set_index("lead_time_days")
    assert lead_table.loc[1, "rank_disagreement_rate"] == 2 / 3
    assert lead_table.loc[3, "mean_cost_regret_vs_best"] == 10.0

    scenario_table = tables["rank_disagreement_by_cost_scenario"].set_index("scenario")
    assert scenario_table.loc["balanced", "rank_disagreement_rate"] == 1.0
    assert scenario_table.loc["high_stockout_penalty", "rank_disagreement_rate"] == 0.0


def test_full_grid_config_hash_keeps_legacy_only_for_default_subset() -> None:
    default = ScaleStabilityConfig(max_items_values=(500,))
    expanded = ScaleStabilityConfig(
        max_items_values=(500,),
        departments=("FOODS_1", "FOODS_2", "FOODS_3"),
    )

    assert _scale_grid_config_hash(default, "full") == "legacy"
    assert _scale_grid_config_hash(expanded, "full") != "legacy"


def test_render_and_write_scale_stability_artifacts(tmp_path: Path) -> None:
    annotated = annotate_scale_run_table(
        _main_table(),
        ScaleRunMetadata(
            max_items=100,
            item_count=100,
            item_store_count=300,
            store_count=3,
            horizon_days=28,
            lead_time_days=7,
        ),
    )
    tables = build_scale_stability_tables([annotated])

    markdown = render_scale_stability_report(
        tables,
        title="Scale Stability",
        assumptions=[
            "Exact subset sizes, lead times, and scenarios are recorded in the table.",
            "Inventory costs are simulated outcomes based on M5 demand.",
        ],
        limitations=["This fixture is not a real M5 run."],
        reproducibility_commands=["python3 -m src.evaluation.scale_stability --demo"],
    )

    assert "# Scale Stability" in markdown
    assert "rank_disagreement_rate" in markdown
    assert "simulated outcomes based on M5 demand" in markdown

    report_path = tmp_path / "m5_scale_stability_report.md"
    table_dir = tmp_path / "tables"
    write_scale_stability_artifacts(tables, markdown, report_path, table_dir)

    assert report_path.read_text(encoding="utf-8") == markdown
    assert (table_dir / "m5_scale_stability.csv").exists()
    assert (table_dir / "rank_disagreement_by_lead_time.csv").exists()
    assert (table_dir / "rank_disagreement_by_cost_scenario.csv").exists()


def test_build_merged_chunk_scale_stability_artifact_marks_completed_full_grid(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    annotated = annotate_scale_run_table(
        _main_table(),
        ScaleRunMetadata(
            max_items=100,
            item_count=25,
            item_store_count=75,
            store_count=3,
            horizon_days=28,
            lead_time_days=1,
        ),
    )
    annotated.to_csv(merged_dir / "m5_scale_stability_100.csv", index=False)
    for chunk_index in range(4):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=100,
                chunk_index=chunk_index,
                chunk_size=25,
                artifact_dir=artifact_dir,
                lead_time_days_values=(1, 3, 7),
                scenario_names=(
                    "balanced",
                    "high_stockout_penalty",
                    "high_overstock_penalty",
                ),
                uncertainty_sources=(
                    "heuristic_point_envelope",
                    "residual_calibrated_quantile",
                    "split_conformal_interval",
                ),
            ),
            scale_rows=annotated,
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    artifact = build_merged_chunk_scale_stability_artifact(
        config=ScaleStabilityConfig(max_items_values=(100,)),
        artifact_dir=artifact_dir,
    )

    assert "## Evidence Status" in artifact.markdown
    assert "completed" in artifact.markdown
    assert "chunk-level decision-evidence row" in artifact.markdown
    assert artifact.tables["m5_scale_stability"]["max_items"].unique().tolist() == [100]


def test_merged_chunk_report_uses_full_grid_table_but_reports_smoke_status(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    full_rows = annotate_scale_run_table(
        _main_table(),
        ScaleRunMetadata(
            max_items=100,
            item_count=25,
            item_store_count=75,
            store_count=3,
            horizon_days=28,
            lead_time_days=1,
        ),
    )
    smoke_rows = full_rows.assign(max_items=250)
    full_rows.to_csv(merged_dir / "m5_scale_stability_100.csv", index=False)
    smoke_rows.to_csv(merged_dir / "m5_scale_stability_250_smoke.csv", index=False)
    for chunk_index in range(4):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=100,
                chunk_index=chunk_index,
                chunk_size=25,
                artifact_dir=artifact_dir,
                lead_time_days_values=(1, 3, 7),
                scenario_names=(
                    "balanced",
                    "high_stockout_penalty",
                    "high_overstock_penalty",
                ),
                uncertainty_sources=(
                    "heuristic_point_envelope",
                    "residual_calibrated_quantile",
                    "split_conformal_interval",
                ),
            ),
            scale_rows=full_rows,
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )
    for chunk_index in range(5):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=250,
                chunk_index=chunk_index,
                chunk_size=50,
                artifact_dir=artifact_dir,
                grid_mode="smoke",
                config_hash="abc123",
                lead_time_days_values=(1,),
                scenario_names=("balanced",),
                uncertainty_sources=("split_conformal_interval",),
            ),
            scale_rows=smoke_rows,
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    artifact = build_merged_chunk_scale_stability_artifact(
        config=ScaleStabilityConfig(max_items_values=(100,)),
        artifact_dir=artifact_dir,
    )

    assert artifact.tables["m5_scale_stability"]["max_items"].unique().tolist() == [100]
    assert "smoke_completed" in artifact.markdown
    assert "m5_scale_stability_250_smoke.csv" in artifact.markdown
