from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.m5_loader import (
    DataSubsetConfig,
    M5DataPaths,
    aggregate_demand,
    build_item_store_demand,
    load_m5_frames,
)
from src.data.split import RollingSplitConfig, make_rolling_splits


def _sales_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["FOODS_1_001_CA_1_validation", "FOODS_1_002_CA_1_validation"],
            "item_id": ["FOODS_1_001", "FOODS_1_002"],
            "dept_id": ["FOODS_1", "FOODS_1"],
            "cat_id": ["FOODS", "FOODS"],
            "store_id": ["CA_1", "CA_1"],
            "state_id": ["CA", "CA"],
            "d_1": [0, 2],
            "d_2": [0, 0],
            "d_3": [3, 0],
            "d_4": [0, 1],
            "d_5": [5, 0],
        }
    )


def _calendar_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "d": ["d_1", "d_2", "d_3", "d_4", "d_5"],
            "date": pd.date_range("2011-01-29", periods=5, freq="D"),
            "wm_yr_wk": [11101, 11101, 11101, 11102, 11102],
            "wday": [1, 2, 3, 4, 5],
            "month": [1, 1, 1, 2, 2],
            "year": [2011, 2011, 2011, 2011, 2011],
            "event_name_1": [None, None, "Promo", None, None],
            "event_type_1": [None, None, "Promotion", None, None],
            "snap_CA": [0, 0, 1, 0, 0],
        }
    )


def _price_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "store_id": ["CA_1", "CA_1", "CA_1", "CA_1"],
            "item_id": ["FOODS_1_001", "FOODS_1_001", "FOODS_1_002", "FOODS_1_002"],
            "wm_yr_wk": [11101, 11102, 11101, 11102],
            "sell_price": [2.00, 2.50, 3.00, 3.25],
        }
    )


def test_build_item_store_demand_creates_complete_daily_index_and_safe_features() -> None:
    demand = build_item_store_demand(
        _sales_frame(),
        _calendar_frame(),
        _price_frame(),
        subset=DataSubsetConfig(departments=["FOODS_1"], stores=["CA_1"]),
        intermittent_lookback_days=3,
    )

    assert len(demand) == 10
    assert set(demand["id"].unique()) == {
        "FOODS_1_001_CA_1_validation",
        "FOODS_1_002_CA_1_validation",
    }
    assert demand.groupby("id")["date"].nunique().to_dict() == {
        "FOODS_1_001_CA_1_validation": 5,
        "FOODS_1_002_CA_1_validation": 5,
    }

    item_1 = demand[demand["id"] == "FOODS_1_001_CA_1_validation"].sort_values("date")
    d4 = item_1[item_1["d"] == "d_4"].iloc[0]

    assert d4["demand"] == 0
    assert d4["zero_demand_rate_lag_3"] == 2 / 3
    assert d4["sell_price"] == 2.50
    assert d4["sell_price_lag_1"] == 2.00
    assert d4["is_event_day"] is False


def test_price_features_do_not_backfill_future_prices() -> None:
    future_only_prices = pd.DataFrame(
        {
            "store_id": ["CA_1"],
            "item_id": ["FOODS_1_001"],
            "wm_yr_wk": [11102],
            "sell_price": [2.50],
        }
    )

    demand = build_item_store_demand(
        _sales_frame().iloc[[0]],
        _calendar_frame(),
        future_only_prices,
        intermittent_lookback_days=2,
    )

    by_day = demand.sort_values("date").set_index("d")

    assert pd.isna(by_day.loc["d_1", "sell_price"])
    assert by_day.loc["d_1", "sell_price_available"] is False
    assert pd.isna(by_day.loc["d_3", "sell_price"])
    assert by_day.loc["d_4", "sell_price"] == 2.50
    assert pd.isna(by_day.loc["d_4", "sell_price_lag_1"])


def test_aggregate_demand_supports_item_store_department_and_category_levels() -> None:
    demand = build_item_store_demand(_sales_frame(), _calendar_frame(), _price_frame())

    by_store_dept = aggregate_demand(demand, ["store_id", "dept_id"])
    d1_total = by_store_dept[by_store_dept["d"] == "d_1"].iloc[0]

    assert d1_total["store_id"] == "CA_1"
    assert d1_total["dept_id"] == "FOODS_1"
    assert d1_total["demand"] == 2

    by_category = aggregate_demand(demand, ["cat_id"])

    assert set(by_category.columns) >= {"cat_id", "date", "d", "demand"}
    assert by_category[by_category["d"] == "d_5"]["demand"].iloc[0] == 5


def test_rolling_splits_are_ordered_non_overlapping_and_reproducible() -> None:
    dates = pd.date_range("2011-01-01", periods=10, freq="D")
    config = RollingSplitConfig(train_days=4, validation_days=2, test_days=2, step_days=1)

    first = make_rolling_splits(dates, config)
    second = make_rolling_splits(pd.DataFrame({"date": dates}), config)

    assert first == second
    assert len(first) == 3

    window = first[0]

    assert window.train_start == pd.Timestamp("2011-01-01")
    assert window.train_end == pd.Timestamp("2011-01-04")
    assert window.validation_start == pd.Timestamp("2011-01-05")
    assert window.validation_end == pd.Timestamp("2011-01-06")
    assert window.test_start == pd.Timestamp("2011-01-07")
    assert window.test_end == pd.Timestamp("2011-01-08")
    assert window.train_end < window.validation_start < window.test_start


def test_load_m5_frames_reads_csvs_and_applies_subset(tmp_path: Path) -> None:
    data_dir = tmp_path / "m5"
    data_dir.mkdir()
    _sales_frame().to_csv(data_dir / "sales_train_validation.csv", index=False)
    _calendar_frame().to_csv(data_dir / "calendar.csv", index=False)
    _price_frame().to_csv(data_dir / "sell_prices.csv", index=False)

    frames = load_m5_frames(M5DataPaths(data_dir=data_dir))
    demand = build_item_store_demand(
        frames.sales,
        frames.calendar,
        frames.prices,
        subset=DataSubsetConfig(items=["FOODS_1_002"], stores=["CA_1"]),
    )

    assert set(demand["item_id"]) == {"FOODS_1_002"}
    assert demand["demand"].sum() == 3
