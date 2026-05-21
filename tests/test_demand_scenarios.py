from __future__ import annotations

import csv
from pathlib import Path

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import (
    sample_demand_scenarios,
    write_scenario_tables,
)
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide


def test_load_m5_sales_wide_fixture_has_nonnegative_daily_sales(tmp_path: Path) -> None:
    sales_path = _write_m5_fixture(tmp_path)

    rows = load_m5_sales_wide(sales_path)

    assert rows
    assert min(row.demand for row in rows) >= 0
    assert {row.item_id for row in rows} == {"FOODS_1_001", "FOODS_1_002"}
    assert {row.store_id for row in rows} == {"CA_1", "TX_1"}
    assert min(row.day_index for row in rows) == 1
    assert max(row.day_index for row in rows) == 28


def test_public_tiny_sales_fixture_loads() -> None:
    rows = load_m5_sales_wide("examples/m5_sales_tiny.csv")

    assert len(rows) == 112
    assert min(row.demand for row in rows) >= 0
    assert max(row.day_index for row in rows) == 28


def test_transform_sales_to_sku_region_demand_is_stable(tmp_path: Path) -> None:
    sales_path = _write_m5_fixture(tmp_path)

    first = transform_sales_to_demand(load_m5_sales_wide(sales_path))
    second = transform_sales_to_demand(load_m5_sales_wide(sales_path))

    assert first == second
    assert {row.sku_id for row in first} == {"SKU_0001", "SKU_0002"}
    assert {row.region_id for row in first} == {"R_01", "R_02"}


def test_sample_demand_scenarios_are_deterministic_and_nonoverlapping(tmp_path: Path) -> None:
    config = load_config("configs/tiny.yaml")
    observations = transform_sales_to_demand(load_m5_sales_wide(_write_m5_fixture(tmp_path)))

    first = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=3,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )
    second = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=3,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )

    assert first.to_table_rows() == second.to_table_rows()
    assert min(row.demand for row in first.demand_rows) >= 0
    assert sum(prob.probability for prob in first.train_probabilities) == 1.0
    assert sum(prob.probability for prob in first.oos_probabilities) == 1.0
    assert first.split.train_end_day < first.split.oos_start_day
    assert max(row.source_start_day for row in first.train_scenarios) <= first.split.train_end_day
    assert min(row.source_start_day for row in first.oos_scenarios) >= first.split.oos_start_day


def test_write_scenario_tables_outputs_expected_csvs(tmp_path: Path) -> None:
    config = load_config("configs/tiny.yaml")
    observations = transform_sales_to_demand(load_m5_sales_wide(_write_m5_fixture(tmp_path)))
    scenarios = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=2,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )

    written = write_scenario_tables(scenarios, tmp_path / "scenarios")

    assert {path.name for path in written} == {
        "demand_scenarios.csv",
        "scenario_probabilities.csv",
        "scenario_split.csv",
    }
    with (tmp_path / "scenarios" / "scenario_probabilities.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        rows = list(csv.DictReader(handle))
    assert rows
    assert {"set_name", "scenario_id", "probability"}.issubset(rows[0])


def _write_m5_fixture(tmp_path: Path) -> Path:
    path = tmp_path / "m5_sales_tiny.csv"
    day_columns = [f"d_{day}" for day in range(1, 29)]
    rows = [
        _sales_row("FOODS_1_001_CA_1", "FOODS_1_001", "CA_1", "CA", 1, day_columns),
        _sales_row("FOODS_1_001_TX_1", "FOODS_1_001", "TX_1", "TX", 2, day_columns),
        _sales_row("FOODS_1_002_CA_1", "FOODS_1_002", "CA_1", "CA", 3, day_columns),
        _sales_row("FOODS_1_002_TX_1", "FOODS_1_002", "TX_1", "TX", 4, day_columns),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["id", "item_id", "dept_id", "cat_id", "store_id", "state_id", *day_columns],
        )
        writer.writeheader()
        writer.writerows(rows)
    return path


def _sales_row(
    row_id: str,
    item_id: str,
    store_id: str,
    state_id: str,
    base: int,
    day_columns: list[str],
) -> dict[str, str | int]:
    row: dict[str, str | int] = {
        "id": row_id,
        "item_id": item_id,
        "dept_id": "FOODS_1",
        "cat_id": "FOODS",
        "store_id": store_id,
        "state_id": state_id,
    }
    for index, column in enumerate(day_columns, start=1):
        row[column] = base + (index % 5)
    return row
