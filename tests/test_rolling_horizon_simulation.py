from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.evaluation.rolling_horizon import (
    RollingHorizonConfig,
    build_demo_rolling_horizon_artifact,
    render_rolling_horizon_report,
    run_rolling_horizon_simulation,
    write_rolling_horizon_artifacts,
)
from src.inventory.cost_model import CostConfig
from src.inventory.policies import ForecastOrderUpToPolicy


def _demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=12, freq="D")
    return pd.DataFrame(
        {
            "id": ["sku_1"] * len(dates),
            "date": dates,
            "demand": [5, 6, 5, 8, 9, 7, 6, 11, 12, 10, 9, 8],
        }
    )


def test_rolling_horizon_simulation_records_forecast_origin_and_no_future_demand() -> None:
    result = run_rolling_horizon_simulation(
        demand=_demand(),
        policy=ForecastOrderUpToPolicy(name="daily_ma_order_up_to", forecast_window_days=2),
        costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=5.0),
        config=RollingHorizonConfig(
            evaluation_start="2020-01-06",
            evaluation_end="2020-01-10",
            forecast_horizon_days=3,
            moving_average_window_days=3,
            lead_time_days=2,
            initial_inventory=7.0,
        ),
    )

    assert len(result.daily) == 5
    assert result.daily["forecast_model"].eq("rolling_moving_average").all()
    assert (result.daily["forecast_history_end_date"] <= result.daily["date"]).all()
    assert (result.daily["forecast_origin_date"] == result.daily["date"]).all()
    assert result.daily["order_arrival_date"].dropna().gt(result.daily["date"].min()).all()
    assert result.daily["pipeline_units_after_order"].ge(0).all()
    assert result.summary["total_cost"] >= 0
    assert result.summary["lead_time_days"] == 2
    assert result.summary["forecast_replans"] == 5


def test_rolling_horizon_report_and_artifacts_are_honest_about_limits(tmp_path: Path) -> None:
    artifact = build_demo_rolling_horizon_artifact()
    markdown = render_rolling_horizon_report(artifact.tables)

    assert "Online Rolling-Horizon" in markdown
    assert "simulated scenario outcomes" in markdown
    assert "not true Walmart inventory" in markdown
    assert "forecast accuracy != decision quality" in markdown
    assert set(artifact.tables) == {"rolling_horizon_daily", "rolling_horizon_summary"}

    report_path = tmp_path / "rolling_horizon_report.md"
    table_path = tmp_path / "tables" / "rolling_horizon.csv"
    write_rolling_horizon_artifacts(artifact, report_path, table_path)

    assert report_path.exists()
    assert table_path.exists()
