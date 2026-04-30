from __future__ import annotations

import pandas as pd

from src.inventory.cost_model import CostConfig, summarize_inventory_trace


def test_cost_summary_reports_components_fill_rate_and_service_level() -> None:
    daily = pd.DataFrame(
        {
            "id": ["item_A", "item_A", "item_A"],
            "date": pd.date_range("2020-01-01", periods=3, freq="D"),
            "demand": [5.0, 4.0, 1.0],
            "fulfilled_demand": [5.0, 2.0, 1.0],
            "lost_sales": [0.0, 2.0, 0.0],
            "holding_cost": [1.0, 0.0, 3.0],
            "stockout_cost": [0.0, 20.0, 0.0],
            "ordering_cost": [0.0, 2.0, 0.0],
            "total_cost": [1.0, 22.0, 3.0],
        }
    )

    summary = summarize_inventory_trace(daily)

    assert summary["total_demand"] == 10.0
    assert summary["fulfilled_demand"] == 8.0
    assert summary["lost_sales"] == 2.0
    assert summary["fill_rate"] == 0.8
    assert summary["service_level"] == 2 / 3
    assert summary["holding_cost"] == 4.0
    assert summary["stockout_cost"] == 20.0
    assert summary["ordering_cost"] == 2.0
    assert summary["total_cost"] == 26.0


def test_cost_config_computes_daily_lost_sales_costs() -> None:
    costs = CostConfig(
        holding_cost_per_unit=1.5,
        stockout_cost_per_unit=10.0,
        ordering_cost_per_order=2.0,
    )

    assert costs.holding_cost(ending_on_hand=4) == 6.0
    assert costs.stockout_cost(lost_sales=3) == 30.0
    assert costs.ordering_cost(order_quantity=0) == 0.0
    assert costs.ordering_cost(order_quantity=5) == 2.0
