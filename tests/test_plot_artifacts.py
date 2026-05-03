from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.reports.plots import build_final_plot_artifacts


def _scale_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "lead_time_days": 1,
                "scenario": "balanced",
                "model": "lowest_rmse",
                "policy": "point_safety_stock",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse_rank": 1.0,
                "inventory_cost_rank": 2.0,
                "rank_disagreement_rate": 1.0,
                "cost_regret_vs_best": 20.0,
                "stockout_cost": 30.0,
                "fill_rate": 0.82,
            },
            {
                "lead_time_days": 1,
                "scenario": "balanced",
                "model": "calibrated",
                "policy": "newsvendor",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse_rank": 2.0,
                "inventory_cost_rank": 1.0,
                "rank_disagreement_rate": 1.0,
                "cost_regret_vs_best": 0.0,
                "stockout_cost": 10.0,
                "fill_rate": 0.94,
            },
            {
                "lead_time_days": 7,
                "scenario": "high_stockout_penalty",
                "model": "conformal",
                "policy": "service_level_90",
                "forecast_uncertainty_source": "split_conformal_interval",
                "rmse_rank": 3.0,
                "inventory_cost_rank": 2.0,
                "rank_disagreement_rate": 1.0,
                "cost_regret_vs_best": 5.0,
                "stockout_cost": 15.0,
                "fill_rate": 0.91,
            },
        ]
    )


def test_build_final_plot_artifacts_writes_four_pngs(tmp_path: Path) -> None:
    table_path = tmp_path / "m5_scale_stability.csv"
    _scale_table().to_csv(table_path, index=False)
    plot_dir = tmp_path / "plots"

    paths = build_final_plot_artifacts(table_path=table_path, plot_dir=plot_dir)

    assert {path.name for path in paths} == {
        "rmse_rank_vs_inventory_cost_rank.png",
        "rank_disagreement_by_lead_time.png",
        "cost_regret_by_uncertainty_source.png",
        "stockout_cost_vs_fill_rate.png",
    }
    for path in paths:
        assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
