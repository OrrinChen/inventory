from __future__ import annotations

import pandas as pd

from src.evaluation.regime_stress import (
    build_demo_regime_stress_artifact,
    detect_calendar_regime_slices,
    render_regime_stress_report,
    run_calendar_regime_stress,
)
from src.inventory.cost_model import CostConfig
from src.inventory.policies import ForecastOrderUpToPolicy, ServiceLevelPolicy


def _demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=6, freq="D")
    return pd.DataFrame(
        {
            "id": ["item_A"] * len(dates),
            "date": dates,
            "demand": [4.0, 4.0, 10.0, 12.0, 5.0, 4.0],
            "event_name_1": [pd.NA, pd.NA, "Holiday", "Holiday", pd.NA, pd.NA],
            "event_type_1": [pd.NA, pd.NA, "National", "National", pd.NA, pd.NA],
            "snap_CA": [0, 1, 0, 0, 0, 0],
            "sell_price": [2.0, 2.0, 1.5, 1.5, 2.0, 2.0],
            "sell_price_lag_7": [2.0, 2.0, 2.0, 2.0, 2.0, 2.0],
            "demand_rolling_std_lag_7": [0.5, 0.5, 3.0, 3.0, 0.5, 0.5],
            "zero_demand_rate_lag_28": [0.0, 0.0, 0.0, 0.0, 0.75, 0.75],
            "category_demand_zscore_lag_7": [0.2, 0.1, 2.5, 2.7, 0.2, 0.1],
        }
    )


def _forecasts() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=7, freq="D")
    rows = []
    for model, source, base, upper in [
        ("point_envelope", "heuristic_point_envelope", 4.0, 4.5),
        ("conformal", "split_conformal_interval", 4.0, 12.0),
    ]:
        for horizon, date in enumerate(dates, start=1):
            rows.append(
                {
                    "id": "item_A",
                    "date": date,
                    "horizon": horizon,
                    "forecast": base,
                    "q_0.50": base,
                    "q_0.80": upper,
                    "q_0.90": upper,
                    "q_0.95": upper,
                    "forecast_uncertainty_source": source,
                    "model": model,
                }
            )
    return pd.DataFrame(rows)


def test_detect_calendar_regime_slices_uses_known_calendar_and_lagged_signals() -> None:
    slices = detect_calendar_regime_slices(_demand())
    by_name = {slice_.name: slice_ for slice_ in slices}

    assert set(by_name) >= {
        "event_day",
        "snap_day",
        "price_change",
        "high_demand_volatility",
        "intermittent_demand",
        "category_spike",
    }
    assert by_name["event_day"].start_date == pd.Timestamp("2020-01-03")
    assert by_name["event_day"].end_date == pd.Timestamp("2020-01-04")
    assert "event_name_1" in by_name["event_day"].known_signal_columns
    assert "demand" not in by_name["high_demand_volatility"].known_signal_columns
    assert "demand_rolling_std_lag_7" in by_name["high_demand_volatility"].known_signal_columns
    assert all(not slice_.uses_future_actual_demand for slice_ in slices)


def test_calendar_regime_stress_compares_uncertainty_methods_on_identical_windows() -> None:
    event_slice = [
        slice_ for slice_ in detect_calendar_regime_slices(_demand()) if slice_.name == "event_day"
    ]
    result = run_calendar_regime_stress(
        demand=_demand(),
        forecasts=_forecasts(),
        policies=[
            ForecastOrderUpToPolicy(name="point", forecast_window_days=1),
            ServiceLevelPolicy(name="service_90", forecast_window_days=1, target_service_level=0.9),
        ],
        regime_slices=event_slice,
        cost_scenarios={
            "high_stockout": CostConfig(
                holding_cost_per_unit=1.0,
                stockout_cost_per_unit=10.0,
            )
        },
        initial_inventory=0.0,
        lead_time_days=1,
    )
    summary = result.summary

    assert set(summary["forecast_uncertainty_source"]) == {
        "heuristic_point_envelope",
        "split_conformal_interval",
    }
    assert set(summary["policy"]) == {"point", "service_90"}
    assert summary["window_start"].nunique() == 1
    assert summary["window_end"].nunique() == 1
    assert summary["regime_name"].unique().tolist() == ["event_day"]
    assert "total_cost_rank" in summary.columns


def test_regime_stress_report_documents_known_signals_and_simulated_costs() -> None:
    artifact = build_demo_regime_stress_artifact()
    markdown = render_regime_stress_report(artifact.tables)

    assert "forecast accuracy != decision quality" in markdown
    assert "known calendar fields" in markdown
    assert "lagged demand features" in markdown
    assert "split_conformal_interval" in markdown
    assert "simulated scenario outcomes" in markdown


def test_demo_regime_stress_artifact_contains_source_table() -> None:
    artifact = build_demo_regime_stress_artifact()
    table = artifact.tables["calendar_regime_stress"]

    assert not table.empty
    assert set(table.columns) >= {
        "regime_name",
        "known_signal_columns",
        "forecast_uncertainty_source",
        "policy",
        "total_cost",
        "fill_rate",
        "stockout_cost",
    }
