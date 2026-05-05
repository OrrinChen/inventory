from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.phase8_runtime import (
    build_phase8_runtime_benchmark,
    build_phase8_runtime_hotspots,
    load_phase8_profile_rows,
    render_phase8_runtime_report,
    write_phase8_runtime_artifacts,
)


def _profile_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "run_id": "phase8_scale",
                "grid_mode": "full",
                "config_hash": "legacy",
                "max_items": 100,
                "store_count": 3,
                "item_count": 25,
                "item_store_series_count": 75,
                "lead_time_days": 1,
                "cost_scenario": "all",
                "uncertainty_source": "all",
                "forecast_model": "all",
                "policy_name": "all",
                "stage": "simulate_policy",
                "elapsed_seconds": 90.0,
                "row_count": 75600,
            },
            {
                "run_id": "phase8_scale",
                "grid_mode": "full",
                "config_hash": "legacy",
                "max_items": 100,
                "store_count": 3,
                "item_count": 25,
                "item_store_series_count": 75,
                "lead_time_days": "all",
                "cost_scenario": "all",
                "uncertainty_source": "all",
                "forecast_model": "all",
                "policy_name": "all",
                "stage": "build_forecasts",
                "elapsed_seconds": 10.0,
                "row_count": 6300,
            },
        ]
    )


def test_load_phase8_profile_rows_infers_chunk_index_from_chunk_directory(
    tmp_path: Path,
) -> None:
    chunk_dir = (
        tmp_path
        / "phase8_scale"
        / "runs"
        / "smoke"
        / "max_items_250"
        / "config_abc123"
        / "chunk_003"
    )
    chunk_dir.mkdir(parents=True)
    _profile_rows().to_csv(chunk_dir / "profile.csv", index=False)

    loaded = load_phase8_profile_rows(tmp_path / "phase8_scale")

    assert loaded["chunk_index"].unique().tolist() == [3]
    assert loaded["max_items"].unique().tolist() == [250]
    assert loaded["grid_mode"].unique().tolist() == ["smoke"]
    assert loaded["config_hash"].unique().tolist() == ["abc123"]


def test_build_phase8_runtime_hotspots_adds_percent_of_total_runtime() -> None:
    profile = _profile_rows().assign(chunk_index=0)

    hotspots = build_phase8_runtime_hotspots(profile)

    assert list(hotspots["stage"]) == ["simulate_policy", "build_forecasts"]
    assert hotspots.loc[0, "grid_mode"] == "full"
    assert hotspots.loc[0, "percent_of_total_runtime"] == 90.0
    assert hotspots.loc[0, "item_store_series_count"] == 75
    assert hotspots.loc[0, "row_count"] == 75600


def test_runtime_report_and_artifact_writer_include_hotspot_and_benchmark_tables(
    tmp_path: Path,
) -> None:
    hotspots = build_phase8_runtime_hotspots(_profile_rows().assign(chunk_index=0))
    benchmark = pd.DataFrame(
        [
            {
                "benchmark_name": "summary_only_fixture",
                "baseline_runtime_seconds": 2.0,
                "optimized_runtime_seconds": 1.0,
                "speedup": 2.0,
                "notes": "fixture",
            }
        ]
    )

    markdown = render_phase8_runtime_report(hotspots, benchmark)
    write_phase8_runtime_artifacts(
        hotspots=hotspots,
        markdown=markdown,
        report_output=tmp_path / "phase8_runtime_report.md",
        hotspot_output=tmp_path / "tables" / "phase8_runtime_hotspots.csv",
        benchmark=benchmark,
        benchmark_output=tmp_path / "tables" / "phase8_runtime_benchmark.csv",
    )

    assert "Simulation Runtime Reduction" in markdown
    assert "simulate_policy" in markdown
    assert "100-item full-grid historical runtime" in markdown
    assert "250-item smoke-grid actual runtime" in markdown
    assert (tmp_path / "phase8_runtime_report.md").exists()
    assert (tmp_path / "tables" / "phase8_runtime_hotspots.csv").exists()
    assert (tmp_path / "tables" / "phase8_runtime_benchmark.csv").exists()


def test_build_phase8_runtime_benchmark_returns_baseline_and_optimized_timings() -> None:
    benchmark = build_phase8_runtime_benchmark(repetitions=1)
    row = benchmark.iloc[0]

    assert row["baseline_runtime_seconds"] > 0
    assert row["optimized_runtime_seconds"] > 0
    assert row["speedup"] > 0
    assert "summary-only" in row["notes"]
