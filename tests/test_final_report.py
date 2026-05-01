from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.decision_focused_learning import (
    build_quantile_selection_table,
    compare_model_selection_strategies,
)
from src.evaluation.main_experiment import build_baseline_forecast_set, run_main_experiment
from src.evaluation.stress_tests import load_cost_scenarios
from src.reports.report_builder import build_demo_report, build_markdown_report
from src.reports.tables import build_report_tables


def _demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=14, freq="D")
    values = [10.0, 12.0, 11.0, 15.0, 9.0, 13.0, 14.0, 18.0, 16.0, 15.0, 20.0, 19.0, 21.0, 17.0]
    return pd.DataFrame({"id": "demo_item", "date": dates, "demand": values})


def _main_result():
    full_demand = _demand()
    cutoff = pd.Timestamp("2020-01-10")
    horizon = 4
    forecasts = build_baseline_forecast_set(
        demand=full_demand,
        cutoff_date=cutoff,
        horizon=horizon,
        moving_average_window=3,
    )
    evaluation_demand = full_demand[
        (full_demand["date"] > cutoff)
        & (full_demand["date"] <= cutoff + pd.Timedelta(days=horizon))
    ]
    return run_main_experiment(
        demand=evaluation_demand,
        forecasts=forecasts,
        scenario_names=["balanced", "high_stockout_penalty"],
        initial_inventory=20.0,
        lead_time_days=1,
    )


def test_report_tables_include_required_outputs_and_metrics() -> None:
    result = _main_result()
    scenarios = load_cost_scenarios(Path("configs/cost_scenarios.yaml"))
    selection = compare_model_selection_strategies(result.main_table)
    quantiles = build_quantile_selection_table(
        {name: scenarios[name] for name in ["balanced", "high_stockout_penalty"]},
        available_quantiles=[0.50, 0.80, 0.90, 0.95],
    )

    tables = build_report_tables(result, selection, quantiles)

    assert set(tables) >= {
        "forecast_metrics",
        "rmse_vs_inventory_cost",
        "model_policy_cost",
        "cost_frontier",
        "decision_selection",
        "quantile_selection",
    }
    assert set(tables["rmse_vs_inventory_cost"].columns) >= {
        "scenario",
        "policy",
        "model",
        "rmse",
        "rmse_rank",
        "total_cost",
        "inventory_cost_rank",
        "rank_gap",
    }
    assert set(tables["cost_frontier"].columns) >= {
        "holding_cost",
        "stockout_cost",
        "total_cost",
        "fill_rate",
        "service_level",
    }


def test_markdown_report_contains_required_sections_and_reproducibility() -> None:
    report = build_demo_report()

    required_sections = [
        "# Decision-Focused Inventory Optimization under Uncertainty",
        "## Problem Framing",
        "## Dataset and Simulation Assumptions",
        "## Forecasting Baselines",
        "## Inventory Simulator",
        "## Inventory Policies",
        "## Cost Scenarios",
        "## Main Experiment",
        "## Stress Tests",
        "## Decision-Focused Tuning",
        "## Failure Analysis",
        "## Known Limitations",
        "## Reproducibility Guide",
    ]
    for section in required_sections:
        assert section in report.markdown

    assert "forecast accuracy != decision quality" in report.markdown
    assert "RMSE rank vs inventory cost rank" in report.markdown
    assert "M5 does not provide real inventory logs" in report.markdown
    assert "synthetic demo" in report.markdown
    assert "python3 -m pytest" in report.markdown


def test_markdown_report_rejects_missing_required_table() -> None:
    result = _main_result()
    tables = build_report_tables(
        result,
        selection_report=compare_model_selection_strategies(result.main_table),
        quantile_selection=pd.DataFrame({"scenario": ["balanced"], "selected_quantile": [0.8]}),
    )
    tables.pop("rmse_vs_inventory_cost")

    try:
        build_markdown_report(tables=tables)
    except ValueError as error:
        assert "missing report tables" in str(error)
    else:
        raise AssertionError("expected missing report table error")
