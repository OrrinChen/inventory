from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class ForecastOrderUpToPolicy:
    """Daily order-up-to policy driven by the already-generated forecast table."""

    name: str
    forecast_window_days: int
    safety_stock_units: float = 0.0
    forecast_multiplier: float = 1.0

    def __post_init__(self) -> None:
        if self.forecast_window_days <= 0:
            raise ValueError("forecast_window_days must be positive")
        if self.safety_stock_units < 0:
            raise ValueError("safety_stock_units must be non-negative")
        if self.forecast_multiplier < 0:
            raise ValueError("forecast_multiplier must be non-negative")

    def order_quantity(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> float:
        """Return an order quantity placed after current-day demand is fulfilled."""
        window_start = current_date + pd.Timedelta(days=1)
        window_end = current_date + pd.Timedelta(days=self.forecast_window_days)

        future = group_forecast.copy()
        future[date_column] = pd.to_datetime(future[date_column])
        in_window = future[
            (future[date_column] >= window_start)
            & (future[date_column] <= window_end)
        ]

        forecast_demand = float(in_window[forecast_column].sum()) if not in_window.empty else 0.0
        target_inventory_position = (
            forecast_demand * self.forecast_multiplier + self.safety_stock_units
        )
        return float(max(target_inventory_position - inventory_position, 0.0))
