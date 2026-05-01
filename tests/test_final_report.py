from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.decision_focused_learning import (
    build_quantile_selection_table,
    compare_model_selection_strategies,
)
from src.evaluation.main_experiment import build_baseline_forecast_set, run_main_experiment
from src.evaluation.stress_tests import load_cost_scenarios
from src.reports.report_builder import (
    RealM5ReportConfig,
    build_demo_report,
    build_markdown_report,
    build_real_m5_report,
    write_real_m5_report,
)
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
    assert set(tables["forecast_metrics"].columns) >= {
        "coverage_q_0.80",
        "calibration_error_q_0.80",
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
        "Rank Disagreement Examples",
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


def test_real_m5_report_builds_empirical_subset_from_local_csvs(tmp_path: Path) -> None:
    config_path = _write_m5_fixture(tmp_path)
    report_config = RealM5ReportConfig(
        data_config_path=config_path,
        cost_scenario_path=Path("configs/cost_scenarios.yaml"),
        categories=("FOODS",),
        departments=("FOODS_1",),
        stores=("CA_1",),
        max_items=2,
        horizon_days=4,
        calibration_window_days=4,
        moving_average_window=3,
        scenario_names=("balanced", "high_stockout_penalty"),
        lead_time_days=1,
        initial_inventory=0.0,
    )

    report = build_real_m5_report(report_config)

    assert "Real M5 Subset Report" in report.markdown
    assert "local M5 CSVs" in report.markdown
    assert "2 item-store series" in report.markdown
    assert "M5 does not provide real inventory logs" in report.markdown
    assert "heuristic_point_envelope" in report.markdown
    assert "residual_calibrated_quantile" in report.markdown
    assert "split_conformal_interval" in report.markdown
    assert "moving_average_3_residual_calibrated" in report.markdown
    assert "moving_average_3_split_conformal" in report.markdown
    assert "synthetic demo" not in report.markdown
    assert not report.tables["rmse_vs_inventory_cost"].empty
    assert "interval_coverage_0.80" in report.tables["forecast_metrics"].columns

    output_path = tmp_path / "reports" / "m5_subset_report.md"
    written = write_real_m5_report(report_config, output_path)
    assert output_path.read_text(encoding="utf-8") == written.markdown


def _write_m5_fixture(tmp_path: Path) -> Path:
    data_dir = tmp_path / "raw" / "m5"
    data_dir.mkdir(parents=True)

    dates = pd.date_range("2020-01-01", periods=14, freq="D")
    calendar = pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "wm_yr_wk": [12001] * 7 + [12002] * 7,
            "weekday": [date.day_name() for date in dates],
            "wday": [(index % 7) + 1 for index in range(14)],
            "month": [date.month for date in dates],
            "year": [date.year for date in dates],
            "d": [f"d_{index}" for index in range(1, 15)],
            "event_name_1": [pd.NA] * 14,
            "event_type_1": [pd.NA] * 14,
            "event_name_2": [pd.NA] * 14,
            "event_type_2": [pd.NA] * 14,
            "snap_CA": [0] * 14,
            "snap_TX": [0] * 14,
            "snap_WI": [0] * 14,
        }
    )
    calendar.to_csv(data_dir / "calendar.csv", index=False)

    sales = pd.DataFrame(
        [
            {
                "id": "FOODS_1_001_CA_1_validation",
                "item_id": "FOODS_1_001",
                "dept_id": "FOODS_1",
                "cat_id": "FOODS",
                "store_id": "CA_1",
                "state_id": "CA",
                **{
                    f"d_{index}": value
                    for index, value in enumerate(
                        [5, 6, 5, 7, 6, 8, 7, 9, 10, 9, 11, 10, 12, 11],
                        start=1,
                    )
                },
            },
            {
                "id": "FOODS_1_002_CA_1_validation",
                "item_id": "FOODS_1_002",
                "dept_id": "FOODS_1",
                "cat_id": "FOODS",
                "store_id": "CA_1",
                "state_id": "CA",
                **{
                    f"d_{index}": value
                    for index, value in enumerate(
                        [2, 1, 0, 3, 2, 1, 4, 3, 5, 4, 6, 5, 7, 6],
                        start=1,
                    )
                },
            },
        ]
    )
    sales.to_csv(data_dir / "sales_train_validation.csv", index=False)

    prices = pd.DataFrame(
        [
            {"store_id": "CA_1", "item_id": "FOODS_1_001", "wm_yr_wk": 12001, "sell_price": 2.0},
            {"store_id": "CA_1", "item_id": "FOODS_1_001", "wm_yr_wk": 12002, "sell_price": 2.1},
            {"store_id": "CA_1", "item_id": "FOODS_1_002", "wm_yr_wk": 12001, "sell_price": 1.0},
            {"store_id": "CA_1", "item_id": "FOODS_1_002", "wm_yr_wk": 12002, "sell_price": 1.1},
        ]
    )
    prices.to_csv(data_dir / "sell_prices.csv", index=False)

    config_path = tmp_path / "data_subset.yaml"
    config_path.write_text(
        "\n".join(
            [
                "dataset:",
                f"  data_dir: {data_dir}",
                "  sales_file: sales_train_validation.csv",
                "  calendar_file: calendar.csv",
                "  prices_file: sell_prices.csv",
                "subset:",
                "  categories:",
                "    - FOODS",
                "  departments:",
                "    - FOODS_1",
                "  stores:",
                "    - CA_1",
                "  max_items: 2",
                "forecast:",
                "  rolling_split:",
                "    train_days: 8",
                "    validation_days: 2",
                "    test_days: 4",
                "    step_days: 4",
                "feature_policy:",
                "  intermittent_lookback_days: 4",
            ]
        ),
        encoding="utf-8",
    )
    return config_path
