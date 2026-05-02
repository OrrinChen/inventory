from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.bootstrap_stability import (
    BootstrapStabilityConfig,
    build_bootstrap_stability_tables,
    build_demo_bootstrap_stability_artifact,
    build_stability_summary,
    render_bootstrap_stability_report,
    run_bootstrap_stability,
    write_bootstrap_stability_artifacts,
)


def _evidence() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "item_id": "item_A",
                "store_id": "CA_1",
                "category_id": "FOODS",
                "forecast_cutoff": "2020-01-15",
                "rank_disagreement_flag": True,
                "cost_regret_vs_best": 30.0,
                "stockout_cost_reduction": 12.0,
                "fill_rate_delta": 0.08,
            },
            {
                "item_id": "item_B",
                "store_id": "CA_1",
                "category_id": "FOODS",
                "forecast_cutoff": "2020-01-15",
                "rank_disagreement_flag": False,
                "cost_regret_vs_best": 0.0,
                "stockout_cost_reduction": 0.0,
                "fill_rate_delta": 0.00,
            },
            {
                "item_id": "item_C",
                "store_id": "CA_2",
                "category_id": "HOBBIES",
                "forecast_cutoff": "2020-02-15",
                "rank_disagreement_flag": True,
                "cost_regret_vs_best": 10.0,
                "stockout_cost_reduction": 5.0,
                "fill_rate_delta": 0.03,
            },
            {
                "item_id": "item_D",
                "store_id": "CA_2",
                "category_id": "HOBBIES",
                "forecast_cutoff": "2020-02-15",
                "rank_disagreement_flag": True,
                "cost_regret_vs_best": 20.0,
                "stockout_cost_reduction": 8.0,
                "fill_rate_delta": 0.05,
            },
        ]
    )


def test_bootstrap_runs_record_random_seeds_and_subset_metadata() -> None:
    config = BootstrapStabilityConfig(random_seeds=(7, 11, 19), sample_fraction=0.75)

    runs = run_bootstrap_stability(_evidence(), config)

    assert runs["random_seed"].tolist() == [7, 11, 19]
    assert runs["subset_rule"].str.contains("row bootstrap").all()
    assert runs["sample_size"].min() == 3
    assert runs["item_count"].ge(1).all()
    assert runs["store_count"].ge(1).all()
    assert runs["category_count"].ge(1).all()
    assert runs["cutoff_window_count"].ge(1).all()
    assert runs["sampled_items"].str.len().gt(0).all()
    assert runs["rank_disagreement_rate"].between(0.0, 1.0).all()


def test_bootstrap_summary_reports_mean_std_and_confidence_intervals() -> None:
    runs = run_bootstrap_stability(
        _evidence(),
        BootstrapStabilityConfig(random_seeds=(1, 2, 3, 4), sample_fraction=1.0),
    )

    summary = build_stability_summary(runs).set_index("metric")

    assert set(summary.index) == {
        "rank_disagreement_rate",
        "cost_regret_vs_best",
        "stockout_cost_reduction",
        "fill_rate_delta",
    }
    assert set(summary.columns) >= {"mean", "std", "ci_lower", "ci_upper", "n_bootstrap_runs"}
    assert summary["n_bootstrap_runs"].eq(4).all()
    for metric in summary.index:
        assert summary.loc[metric, "ci_lower"] <= summary.loc[metric, "mean"]
        assert summary.loc[metric, "mean"] <= summary.loc[metric, "ci_upper"]


def test_build_bootstrap_stability_tables_and_report_are_honest_about_limits() -> None:
    tables = build_bootstrap_stability_tables(
        _evidence(),
        BootstrapStabilityConfig(random_seeds=(3, 5, 7), sample_fraction=0.75),
    )
    markdown = render_bootstrap_stability_report(tables)

    assert set(tables) == {"bootstrap_runs", "bootstrap_summary"}
    assert "forecast accuracy != decision quality" in markdown
    assert "single hand-picked subset" in markdown
    assert "random seeds" in markdown
    assert "confidence intervals" in markdown
    assert "not causal" in markdown


def test_write_bootstrap_stability_artifacts(tmp_path: Path) -> None:
    artifact = build_demo_bootstrap_stability_artifact()
    report_path = tmp_path / "bootstrap_stability_report.md"
    summary_path = tmp_path / "tables" / "bootstrap_summary.csv"
    runs_path = tmp_path / "tables" / "bootstrap_runs.csv"

    write_bootstrap_stability_artifacts(
        artifact=artifact,
        report_output=report_path,
        summary_output=summary_path,
        runs_output=runs_path,
    )

    assert report_path.read_text(encoding="utf-8") == artifact.markdown
    assert summary_path.exists()
    assert runs_path.exists()
