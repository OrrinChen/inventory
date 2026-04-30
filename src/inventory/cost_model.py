from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class CostConfig:
    """Unit cost assumptions for simulated inventory outcomes."""

    holding_cost_per_unit: float
    stockout_cost_per_unit: float
    ordering_cost_per_order: float = 0.0

    def __post_init__(self) -> None:
        for field_name in [
            "holding_cost_per_unit",
            "stockout_cost_per_unit",
            "ordering_cost_per_order",
        ]:
            value = getattr(self, field_name)
            if value < 0:
                raise ValueError(f"{field_name} must be non-negative")

    def holding_cost(self, ending_on_hand: float) -> float:
        return float(max(ending_on_hand, 0.0) * self.holding_cost_per_unit)

    def stockout_cost(self, lost_sales: float) -> float:
        return float(max(lost_sales, 0.0) * self.stockout_cost_per_unit)

    def ordering_cost(self, order_quantity: float) -> float:
        if order_quantity <= 0:
            return 0.0
        return float(self.ordering_cost_per_order)


def summarize_inventory_trace(daily: pd.DataFrame) -> dict[str, float]:
    """Summarize a daily lost-sales simulation trace."""
    required = {
        "demand",
        "fulfilled_demand",
        "lost_sales",
        "holding_cost",
        "stockout_cost",
        "ordering_cost",
        "total_cost",
    }
    missing = required - set(daily.columns)
    if missing:
        raise ValueError(f"daily trace is missing required columns: {sorted(missing)}")
    if daily.empty:
        raise ValueError("daily trace must not be empty")

    total_demand = float(daily["demand"].sum())
    fulfilled_demand = float(daily["fulfilled_demand"].sum())
    lost_sales = float(daily["lost_sales"].sum())
    no_stockout_days = float(daily["lost_sales"].eq(0).sum())
    day_count = float(len(daily))

    return {
        "periods": day_count,
        "total_demand": total_demand,
        "fulfilled_demand": fulfilled_demand,
        "lost_sales": lost_sales,
        "fill_rate": fulfilled_demand / total_demand if total_demand > 0 else 1.0,
        "service_level": no_stockout_days / day_count,
        "holding_cost": float(daily["holding_cost"].sum()),
        "stockout_cost": float(daily["stockout_cost"].sum()),
        "ordering_cost": float(daily["ordering_cost"].sum()),
        "total_cost": float(daily["total_cost"].sum()),
        "tail_shortage_risk": _optional_sum(daily, "tail_shortage_risk"),
    }


def _optional_sum(frame: pd.DataFrame, column: str) -> float:
    if column not in frame.columns:
        return 0.0
    return float(frame[column].sum())
