from __future__ import annotations

import subprocess
from pathlib import Path

import pandas as pd

from src.evaluation.phase8_scale_runner import (
    Phase8ChunkConfig,
    RuntimeProfiler,
    build_evidence_status_table,
    chunk_run_dir,
    get_or_build_forecast_cache,
    merge_completed_chunks,
    read_simulation_summary_cache,
    simulation_summary_cache_key,
    write_chunk_artifacts,
    write_simulation_summary_cache,
)
from src.evaluation.scale_stability import render_scale_stability_report


def _scale_rows(max_items: int = 100, model: str = "moving_average_28") -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "max_items": max_items,
                "item_count": max_items,
                "item_store_count": max_items * 3,
                "store_count": 3,
                "lead_time_days": 1,
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": model,
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse": 1.0,
                "rmse_rank": 1.0,
                "inventory_cost_rank": 1.0,
                "rank_disagreement_flag": False,
                "rank_disagreement_rate": 0.0,
                "cost_regret_vs_best": 0.0,
                "total_cost": 100.0,
                "fill_rate": 0.9,
                "stockout_cost": 10.0,
                "holding_cost": 90.0,
                "coverage_error": 0.02,
                "calibration_error": 0.02,
                "pinball_loss_q_0.80": 0.5,
            }
        ]
    )


def _forecast_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": "item_A_CA_1",
                "date": "2016-03-28",
                "horizon": 1,
                "forecast": 2.0,
                "model": "moving_average_28_split_conformal",
                "forecast_uncertainty_source": "split_conformal_interval",
                "q_0.80": 3.0,
            }
        ]
    )


def _heuristic_forecast_rows() -> pd.DataFrame:
    rows = _forecast_rows().copy()
    rows["model"] = "moving_average_28"
    rows["forecast_uncertainty_source"] = "heuristic_point_envelope"
    return rows


def _full_grid_forecast_rows() -> pd.DataFrame:
    return pd.concat([_heuristic_forecast_rows(), _forecast_rows()], ignore_index=True)


def test_runtime_profiler_records_required_columns() -> None:
    profiler = RuntimeProfiler(run_id="phase8-test")

    profiler.record(
        max_items=100,
        store_count=3,
        item_count=25,
        item_store_series_count=75,
        lead_time_days=1,
        cost_scenario="balanced",
        uncertainty_source="split_conformal_interval",
        forecast_model="moving_average_28",
        policy_name="newsvendor",
        stage="simulate_policy",
        elapsed_seconds=1.25,
        row_count=12,
    )

    frame = profiler.to_frame()
    assert set(frame.columns) >= {
        "run_id",
        "max_items",
        "store_count",
        "item_count",
        "item_store_series_count",
        "lead_time_days",
        "cost_scenario",
        "uncertainty_source",
        "forecast_model",
        "policy_name",
        "stage",
        "elapsed_seconds",
        "row_count",
    }
    assert frame.loc[0, "stage"] == "simulate_policy"
    assert frame.loc[0, "elapsed_seconds"] == 1.25


def test_chunk_artifacts_write_status_and_tables(tmp_path: Path) -> None:
    config = Phase8ChunkConfig(
        max_items=100,
        chunk_index=0,
        chunk_size=25,
        artifact_dir=tmp_path / "phase8_scale",
    )

    chunk_dir = write_chunk_artifacts(
        config=config,
        scale_rows=_scale_rows(),
        forecast_metrics=pd.DataFrame([{"model": "moving_average_28", "rmse": 1.0}]),
        decision_metrics=pd.DataFrame([{"policy": "newsvendor", "total_cost": 100.0}]),
        profile_rows=pd.DataFrame([{"stage": "write_artifacts", "elapsed_seconds": 0.01}]),
        status="completed",
    )

    assert chunk_dir == tmp_path / "phase8_scale" / "runs" / "max_items_100" / "chunk_000"
    assert (chunk_dir / "config.json").exists()
    assert (chunk_dir / "status.json").exists()
    assert (chunk_dir / "forecast_metrics.csv").exists()
    assert (chunk_dir / "decision_metrics.csv").exists()
    assert (chunk_dir / "scale_rows.csv").exists()
    assert '"status": "completed"' in (chunk_dir / "status.json").read_text(encoding="utf-8")


def test_smoke_and_full_chunk_artifact_paths_are_separate() -> None:
    full = Phase8ChunkConfig(
        max_items=250,
        chunk_index=0,
        chunk_size=50,
        grid_mode="full",
        config_hash="abc123",
    )
    smoke = Phase8ChunkConfig(
        max_items=250,
        chunk_index=0,
        chunk_size=50,
        grid_mode="smoke",
        config_hash="abc123",
        lead_time_days_values=(1,),
        scenario_names=("balanced",),
        uncertainty_sources=("split_conformal_interval",),
    )

    assert chunk_run_dir(full) != chunk_run_dir(smoke)
    assert "runs/full/max_items_250/config_abc123/chunk_000" in str(chunk_run_dir(full))
    assert "runs/smoke/max_items_250/config_abc123/chunk_000" in str(chunk_run_dir(smoke))


def test_merge_completed_chunks_skips_incomplete_by_default(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=100,
            chunk_index=0,
            chunk_size=25,
            artifact_dir=artifact_dir,
        ),
        scale_rows=_scale_rows(model="completed_model"),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="completed",
    )
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=100,
            chunk_index=1,
            chunk_size=25,
            artifact_dir=artifact_dir,
        ),
        scale_rows=_scale_rows(model="running_model"),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="running",
    )

    merged_path = merge_completed_chunks(
        artifact_dir=artifact_dir,
        max_items=100,
        output_dir=artifact_dir / "merged",
    )
    merged = pd.read_csv(merged_path)

    assert merged_path == artifact_dir / "merged" / "m5_scale_stability_100.csv"
    assert merged["model"].tolist() == ["completed_model"]


def test_merge_completed_chunks_with_config_hash_excludes_legacy_root(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=500,
            chunk_index=0,
            chunk_size=50,
            artifact_dir=artifact_dir,
        ),
        scale_rows=_scale_rows(max_items=500, model="legacy_model"),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="completed",
    )
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=500,
            chunk_index=0,
            chunk_size=50,
            artifact_dir=artifact_dir,
            config_hash="expanded_hash",
        ),
        scale_rows=_scale_rows(max_items=500, model="expanded_model"),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="completed",
    )

    merged_path = merge_completed_chunks(
        artifact_dir=artifact_dir,
        max_items=500,
        output_dir=artifact_dir / "merged",
        config_hash="expanded_hash",
    )
    merged = pd.read_csv(merged_path)

    assert merged["model"].tolist() == ["expanded_model"]


def test_merge_smoke_chunks_writes_smoke_specific_artifact(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "phase8_scale"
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
            scale_rows=_scale_rows(max_items=250),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    merged_path = merge_completed_chunks(
        artifact_dir=artifact_dir,
        max_items=250,
        grid_mode="smoke",
        config_hash="abc123",
        output_dir=artifact_dir / "merged",
    )

    assert merged_path == artifact_dir / "merged" / "m5_scale_stability_250_smoke.csv"
    assert merged_path.exists()
    assert not (artifact_dir / "merged" / "m5_scale_stability_250.csv").exists()


def test_evidence_status_table_distinguishes_completed_partial_blocked_and_not_run(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=100).to_csv(merged_dir / "m5_scale_stability_100.csv", index=False)
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=250,
            chunk_index=0,
            chunk_size=25,
            artifact_dir=artifact_dir,
        ),
        scale_rows=_scale_rows(max_items=250),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="completed",
    )
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=250,
            chunk_index=1,
            chunk_size=25,
            artifact_dir=artifact_dir,
        ),
        scale_rows=pd.DataFrame(),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="failed",
        failure_reason="runtime blocker",
    )

    status = build_evidence_status_table(
        max_items_values=[20, 100, 250, 500],
        current_scale_table=_scale_rows(max_items=20),
        artifact_dir=artifact_dir,
    ).set_index("max_items")

    assert status.loc[20, "status"] == "completed"
    assert status.loc[100, "status"] == "completed"
    assert status.loc[250, "status"] == "partial"
    assert status.loc[500, "status"] == "not_run"
    assert "runtime blocker" in status.loc[250, "notes"]


def test_evidence_status_table_does_not_mark_partial_merged_chunk_complete(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=100).to_csv(merged_dir / "m5_scale_stability_100.csv", index=False)
    write_chunk_artifacts(
        config=Phase8ChunkConfig(
            max_items=100,
            chunk_index=0,
            chunk_size=25,
            artifact_dir=artifact_dir,
        ),
        scale_rows=_scale_rows(max_items=100),
        forecast_metrics=pd.DataFrame(),
        decision_metrics=pd.DataFrame(),
        profile_rows=pd.DataFrame(),
        status="completed",
    )

    status = build_evidence_status_table(
        max_items_values=[100],
        artifact_dir=artifact_dir,
    ).set_index("max_items")

    assert status.loc[100, "status"] == "partial"
    assert "covered_items=25/100" in status.loc[100, "notes"]


def test_evidence_status_table_does_not_mark_smoke_grid_complete(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=100).to_csv(merged_dir / "m5_scale_stability_100.csv", index=False)
    for chunk_index in range(4):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=100,
                chunk_index=chunk_index,
                chunk_size=25,
                artifact_dir=artifact_dir,
                lead_time_days_values=(1,),
                scenario_names=("balanced",),
                uncertainty_sources=("split_conformal_interval",),
            ),
            scale_rows=_scale_rows(max_items=100),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    status = build_evidence_status_table(
        max_items_values=[100],
        artifact_dir=artifact_dir,
        expected_lead_time_days_values=[1, 3, 7],
        expected_scenario_names=["balanced", "high_stockout_penalty", "high_overstock_penalty"],
        expected_uncertainty_sources=[
            "heuristic_point_envelope",
            "residual_calibrated_quantile",
            "split_conformal_interval",
        ],
    ).set_index("max_items")

    assert status.loc[100, "status"] == "partial"
    assert "grid_incomplete" in status.loc[100, "notes"]


def test_evidence_status_table_marks_complete_smoke_grid_as_smoke_completed(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=250).to_csv(
        merged_dir / "m5_scale_stability_250_smoke.csv",
        index=False,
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
            scale_rows=_scale_rows(max_items=250),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    status = build_evidence_status_table(
        max_items_values=[250],
        artifact_dir=artifact_dir,
        expected_lead_time_days_values=[1, 3, 7],
        expected_scenario_names=["balanced", "high_stockout_penalty", "high_overstock_penalty"],
        expected_uncertainty_sources=[
            "heuristic_point_envelope",
            "residual_calibrated_quantile",
            "split_conformal_interval",
        ],
    ).set_index("max_items")

    assert status.loc[250, "status"] == "smoke_completed"
    assert status.loc[250, "artifact"].endswith("m5_scale_stability_250_smoke.csv")
    assert "smoke_grid_complete" in status.loc[250, "notes"]


def test_evidence_status_table_does_not_mark_mixed_chunk_grids_complete(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=100).to_csv(merged_dir / "m5_scale_stability_100.csv", index=False)
    for chunk_index in range(4):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=100,
                chunk_index=chunk_index,
                chunk_size=25,
                artifact_dir=artifact_dir,
                lead_time_days_values=(1, 3, 7) if chunk_index == 0 else (1,),
                scenario_names=(
                    "balanced",
                    "high_stockout_penalty",
                    "high_overstock_penalty",
                )
                if chunk_index == 0
                else ("balanced",),
                uncertainty_sources=(
                    "heuristic_point_envelope",
                    "residual_calibrated_quantile",
                    "split_conformal_interval",
                )
                if chunk_index == 0
                else ("split_conformal_interval",),
            ),
            scale_rows=_scale_rows(max_items=100),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    status = build_evidence_status_table(
        max_items_values=[100],
        artifact_dir=artifact_dir,
        expected_lead_time_days_values=[1, 3, 7],
        expected_scenario_names=["balanced", "high_stockout_penalty", "high_overstock_penalty"],
        expected_uncertainty_sources=[
            "heuristic_point_envelope",
            "residual_calibrated_quantile",
            "split_conformal_interval",
        ],
    ).set_index("max_items")

    assert status.loc[100, "status"] == "partial"
    assert "grid_incomplete" in status.loc[100, "notes"]


def test_evidence_status_table_does_not_mix_config_hashes_for_completion(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=500).to_csv(merged_dir / "m5_scale_stability_500.csv", index=False)
    for chunk_index in range(5):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=500,
                chunk_index=chunk_index,
                chunk_size=50,
                artifact_dir=artifact_dir,
                config_hash="legacy_a",
            ),
            scale_rows=_scale_rows(max_items=500),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )
    for chunk_index in range(5, 10):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=500,
                chunk_index=chunk_index,
                chunk_size=50,
                artifact_dir=artifact_dir,
                config_hash="expanded_b",
            ),
            scale_rows=_scale_rows(max_items=500),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    status = build_evidence_status_table(
        max_items_values=[500],
        artifact_dir=artifact_dir,
    ).set_index("max_items")

    assert status.loc[500, "status"] == "partial"
    assert "covered_items=500/500" in status.loc[500, "notes"]


def test_evidence_status_table_accepts_one_complete_config_hash_group(
    tmp_path: Path,
) -> None:
    artifact_dir = tmp_path / "phase8_scale"
    merged_dir = artifact_dir / "merged"
    merged_dir.mkdir(parents=True)
    _scale_rows(max_items=500).to_csv(merged_dir / "m5_scale_stability_500.csv", index=False)
    for chunk_index in range(5):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=500,
                chunk_index=chunk_index,
                chunk_size=50,
                artifact_dir=artifact_dir,
            ),
            scale_rows=_scale_rows(max_items=500),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )
    for chunk_index in range(10):
        write_chunk_artifacts(
            config=Phase8ChunkConfig(
                max_items=500,
                chunk_index=chunk_index,
                chunk_size=50,
                artifact_dir=artifact_dir,
                config_hash="expanded_b",
            ),
            scale_rows=_scale_rows(max_items=500),
            forecast_metrics=pd.DataFrame(),
            decision_metrics=pd.DataFrame(),
            profile_rows=pd.DataFrame(),
            status="completed",
        )

    status = build_evidence_status_table(
        max_items_values=[500],
        artifact_dir=artifact_dir,
    ).set_index("max_items")

    assert status.loc[500, "status"] == "completed"
    assert "config_hash=expanded_b" in status.loc[500, "notes"]


def test_forecast_cache_reuses_existing_artifact(tmp_path: Path) -> None:
    calls = {"count": 0}

    def build_forecasts() -> pd.DataFrame:
        calls["count"] += 1
        return _forecast_rows()

    first = get_or_build_forecast_cache(
        cache_dir=tmp_path / "cache",
        max_items=100,
        chunk_index=0,
        build_forecasts=build_forecasts,
        resume=False,
    )
    second = get_or_build_forecast_cache(
        cache_dir=tmp_path / "cache",
        max_items=100,
        chunk_index=0,
        build_forecasts=build_forecasts,
        resume=True,
    )

    assert calls["count"] == 1
    pd.testing.assert_frame_equal(first, second)
    assert (
        tmp_path
        / "cache"
        / "uncertainty"
        / "max_items_100"
        / "chunk_000"
        / "split_conformal_interval.csv"
    ).exists()


def test_forecast_cache_rebuilds_when_expected_uncertainty_sources_are_missing(
    tmp_path: Path,
) -> None:
    calls = {"count": 0}

    def build_forecasts() -> pd.DataFrame:
        calls["count"] += 1
        return _forecast_rows() if calls["count"] == 1 else _full_grid_forecast_rows()

    first = get_or_build_forecast_cache(
        cache_dir=tmp_path / "cache",
        max_items=100,
        chunk_index=0,
        build_forecasts=build_forecasts,
        resume=False,
        expected_uncertainty_sources=["split_conformal_interval"],
    )
    second = get_or_build_forecast_cache(
        cache_dir=tmp_path / "cache",
        max_items=100,
        chunk_index=0,
        build_forecasts=build_forecasts,
        resume=True,
        expected_uncertainty_sources=[
            "heuristic_point_envelope",
            "split_conformal_interval",
        ],
    )

    assert calls["count"] == 2
    assert set(first["forecast_uncertainty_source"]) == {"split_conformal_interval"}
    assert set(second["forecast_uncertainty_source"]) == {
        "heuristic_point_envelope",
        "split_conformal_interval",
    }


def test_forecast_cache_separates_smoke_and_full_grid_paths(tmp_path: Path) -> None:
    calls = {"smoke": 0, "full": 0}

    def build_smoke() -> pd.DataFrame:
        calls["smoke"] += 1
        return _forecast_rows()

    def build_full() -> pd.DataFrame:
        calls["full"] += 1
        return _full_grid_forecast_rows()

    smoke = get_or_build_forecast_cache(
        cache_dir=tmp_path / "cache",
        max_items=250,
        chunk_index=0,
        build_forecasts=build_smoke,
        resume=False,
        expected_uncertainty_sources=["split_conformal_interval"],
        grid_mode="smoke",
        config_hash="smoke123",
    )
    full = get_or_build_forecast_cache(
        cache_dir=tmp_path / "cache",
        max_items=250,
        chunk_index=0,
        build_forecasts=build_full,
        resume=True,
        expected_uncertainty_sources=[
            "heuristic_point_envelope",
            "split_conformal_interval",
        ],
        grid_mode="full",
        config_hash="full123",
    )

    assert calls == {"smoke": 1, "full": 1}
    assert set(smoke["forecast_uncertainty_source"]) == {"split_conformal_interval"}
    assert set(full["forecast_uncertainty_source"]) == {
        "heuristic_point_envelope",
        "split_conformal_interval",
    }
    assert (
        tmp_path
        / "cache"
        / "forecasts"
        / "smoke"
        / "max_items_250"
        / "config_smoke123"
        / "chunk_000.csv"
    ).exists()
    assert (
        tmp_path
        / "cache"
        / "forecasts"
        / "full"
        / "max_items_250"
        / "config_full123"
        / "chunk_000.csv"
    ).exists()


def test_scale_report_includes_evidence_status_without_overclaiming() -> None:
    tables = {
        "m5_scale_stability": _scale_rows(max_items=20),
        "rank_disagreement_by_lead_time": pd.DataFrame(
            [{"lead_time_days": 1, "rank_disagreement_rate": 0.0, "rows": 1}]
        ),
        "rank_disagreement_by_cost_scenario": pd.DataFrame(
            [{"scenario": "balanced", "rank_disagreement_rate": 0.0, "rows": 1}]
        ),
    }
    status = pd.DataFrame(
        [
            {"max_items": 20, "status": "completed", "artifact": "reports/tables.csv"},
            {"max_items": 100, "status": "blocked", "artifact": "", "notes": "runtime blocker"},
        ]
    )

    markdown = render_scale_stability_report(tables, evidence_status=status)

    assert "## Evidence Status" in markdown
    assert "runtime blocker" in markdown
    assert "100 / 250 / 500 completed" not in markdown


def test_simulation_summary_cache_key_changes_for_result_affecting_inputs() -> None:
    base = {
        "max_items": 100,
        "chunk_index": 0,
        "forecast_model": "moving_average_28",
        "uncertainty_source": "split_conformal_interval",
        "lead_time_days": 1,
        "cost_scenario": "balanced",
        "policy_name": "newsvendor",
        "horizon_days": 28,
        "split_id": "cutoff=2016-04-24",
        "config_hash": "abc123",
        "grid_mode": "full",
    }

    original = simulation_summary_cache_key(**base)

    for changed_key, changed_value in [
        ("lead_time_days", 3),
        ("cost_scenario", "high_stockout_penalty"),
        ("uncertainty_source", "heuristic_point_envelope"),
        ("grid_mode", "smoke"),
    ]:
        modified = {**base, changed_key: changed_value}
        assert simulation_summary_cache_key(**modified) != original


def test_simulation_summary_cache_round_trip_preserves_fixture_rows(tmp_path: Path) -> None:
    rows = pd.DataFrame(
        [
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "moving_average_28",
                "forecast_uncertainty_source": "split_conformal_interval",
                "total_cost": 100.0,
                "fill_rate": 0.9,
            }
        ]
    )
    cache_key = simulation_summary_cache_key(
        max_items=100,
        chunk_index=0,
        forecast_model="moving_average_28",
        uncertainty_source="split_conformal_interval",
        lead_time_days=1,
        cost_scenario="balanced",
        policy_name="newsvendor",
        horizon_days=28,
        split_id="cutoff=2016-04-24",
        config_hash="abc123",
        grid_mode="full",
    )

    cache_path = write_simulation_summary_cache(
        cache_dir=tmp_path / "cache",
        cache_key=cache_key,
        summary_rows=rows,
    )
    cached = read_simulation_summary_cache(cache_path)

    assert "simulation_summaries" in str(cache_path)
    pd.testing.assert_frame_equal(rows, cached)


def test_raw_m5_data_remains_untracked() -> None:
    project_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        ["git", "status", "--short", "--", "data/raw/m5"],
        cwd=project_root,
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == ""
