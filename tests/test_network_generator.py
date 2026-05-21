from __future__ import annotations

import csv
from pathlib import Path

from inventoryflowopt.config import load_config
from inventoryflowopt.network.generator import generate_network, write_network_tables


def test_same_seed_generates_same_network() -> None:
    config = load_config("configs/tiny.yaml")

    first = generate_network(config)
    second = generate_network(config)

    assert first.to_table_rows() == second.to_table_rows()


def test_generated_costs_and_capacities_are_nonnegative() -> None:
    network = generate_network(load_config("configs/tiny.yaml"))
    rows_by_table = network.to_table_rows()

    nonnegative_fields = {
        "skus": ["volume", "holding_cost", "stockout_penalty", "demand_weight"],
        "fcs": ["daily_supply_capacity"],
        "warehouses": ["storage_capacity"],
        "regions": ["demand_multiplier"],
        "warehouse_regions": ["fulfillment_cost", "sla_penalty"],
        "replenishment_lanes": ["replenishment_cost", "daily_replenishment_capacity"],
    }
    for table_name, fields in nonnegative_fields.items():
        for row in rows_by_table[table_name]:
            for field in fields:
                assert float(row[field]) >= 0, (table_name, field, row)


def test_each_region_has_at_least_one_eligible_warehouse() -> None:
    network = generate_network(load_config("configs/tiny.yaml"))
    eligibility_by_region: dict[str, int] = {}
    for row in network.to_table_rows()["warehouse_regions"]:
        eligibility_by_region.setdefault(str(row["region_id"]), 0)
        eligibility_by_region[str(row["region_id"])] += int(row["eligible"])

    assert eligibility_by_region
    assert min(eligibility_by_region.values()) >= 1


def test_stress_knobs_change_capacity_sla_and_demand_scale(tmp_path: Path) -> None:
    base_text = Path("configs/tiny.yaml").read_text(encoding="utf-8")
    stressed_path = tmp_path / "stressed.yaml"
    stressed_path.write_text(
        base_text.replace("capacity_tightness: 1.0", "capacity_tightness: 0.5")
        .replace("sla_tightness: 1.0", "sla_tightness: 2.0")
        .replace("demand_scale: 1.0", "demand_scale: 1.5"),
        encoding="utf-8",
    )

    base = generate_network(load_config("configs/tiny.yaml")).to_table_rows()
    stressed = generate_network(load_config(stressed_path)).to_table_rows()

    base_capacity = sum(float(row["storage_capacity"]) for row in base["warehouses"])
    stressed_capacity = sum(float(row["storage_capacity"]) for row in stressed["warehouses"])
    assert stressed_capacity < base_capacity

    base_eligible = sum(int(row["eligible"]) for row in base["warehouse_regions"])
    stressed_eligible = sum(int(row["eligible"]) for row in stressed["warehouse_regions"])
    assert stressed_eligible < base_eligible

    base_demand = sum(float(row["demand_multiplier"]) for row in base["regions"])
    stressed_demand = sum(float(row["demand_multiplier"]) for row in stressed["regions"])
    assert stressed_demand > base_demand


def test_write_network_tables_outputs_expected_csvs(tmp_path: Path) -> None:
    network = generate_network(load_config("configs/tiny.yaml"))

    written = write_network_tables(network, tmp_path)

    expected_names = {
        "skus.csv",
        "fcs.csv",
        "warehouses.csv",
        "regions.csv",
        "warehouse_regions.csv",
        "replenishment_lanes.csv",
    }
    assert {path.name for path in written} == expected_names

    with (tmp_path / "warehouse_regions.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows
    assert {"warehouse_id", "region_id", "eligible", "fulfillment_cost", "sla_penalty"}.issubset(
        rows[0]
    )
