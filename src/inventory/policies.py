from __future__ import annotations

import argparse
import math
from dataclasses import dataclass

import pandas as pd

from src.inventory.cost_model import CostConfig


@dataclass(frozen=True)
class PolicyDecision:
    """Decision and diagnostics returned by an inventory policy."""

    order_quantity: float
    target_inventory_position: float
    safety_stock_units: float = 0.0
    selected_quantile: float | None = None
    tail_shortage_risk: float = 0.0


@dataclass(frozen=True)
class ForecastOrderUpToPolicy:
    """Daily order-up-to policy driven by point forecasts."""

    name: str
    forecast_window_days: int
    safety_stock_units: float = 0.0
    forecast_multiplier: float = 1.0

    def __post_init__(self) -> None:
        _validate_positive_int("forecast_window_days", self.forecast_window_days)
        _validate_non_negative("safety_stock_units", self.safety_stock_units)
        _validate_non_negative("forecast_multiplier", self.forecast_multiplier)

    def order_decision(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> PolicyDecision:
        window = _future_window(
            group_forecast,
            current_date,
            self.forecast_window_days,
            date_column,
        )
        forecast_demand = _sum_column(window, forecast_column)
        target_inventory_position = (
            forecast_demand * self.forecast_multiplier + self.safety_stock_units
        )
        return _decision(
            target_inventory_position=target_inventory_position,
            inventory_position=inventory_position,
            safety_stock_units=self.safety_stock_units,
        )

    def order_quantity(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> float:
        """Backward-compatible scalar order quantity API."""
        return self.order_decision(
            current_date,
            group_forecast,
            inventory_position,
            date_column,
            forecast_column,
        ).order_quantity


@dataclass(frozen=True)
class PointForecastSafetyStockPolicy(ForecastOrderUpToPolicy):
    """Point forecast policy with explicit and forecast-std-based safety stock."""

    safety_factor: float = 0.0
    forecast_std_column: str = "forecast_std"

    def __post_init__(self) -> None:
        super().__post_init__()
        _validate_non_negative("safety_factor", self.safety_factor)

    def order_decision(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> PolicyDecision:
        window = _future_window(
            group_forecast,
            current_date,
            self.forecast_window_days,
            date_column,
        )
        forecast_demand = _sum_column(window, forecast_column)
        std_safety_stock = _pooled_std_safety_stock(
            window,
            forecast_std_column=self.forecast_std_column,
            safety_factor=self.safety_factor,
        )
        safety_stock_units = self.safety_stock_units + std_safety_stock
        target_inventory_position = forecast_demand * self.forecast_multiplier + safety_stock_units
        return _decision(
            target_inventory_position=target_inventory_position,
            inventory_position=inventory_position,
            safety_stock_units=safety_stock_units,
        )


@dataclass(frozen=True)
class NewsvendorQuantilePolicy:
    """Newsvendor policy using the quantile implied by asymmetric unit costs."""

    name: str
    forecast_window_days: int
    costs: CostConfig

    def __post_init__(self) -> None:
        _validate_positive_int("forecast_window_days", self.forecast_window_days)

    @property
    def critical_ratio(self) -> float:
        denominator = self.costs.stockout_cost_per_unit + self.costs.holding_cost_per_unit
        if denominator <= 0:
            raise ValueError("holding and stockout costs cannot both be zero")
        return float(self.costs.stockout_cost_per_unit / denominator)

    def order_decision(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> PolicyDecision:
        window = _future_window(
            group_forecast,
            current_date,
            self.forecast_window_days,
            date_column,
        )
        selected_quantile, quantile_column = _select_quantile_column(window, self.critical_ratio)
        target_inventory_position = _sum_column(window, quantile_column)
        return _decision(
            target_inventory_position=target_inventory_position,
            inventory_position=inventory_position,
            selected_quantile=selected_quantile,
        )

    def order_quantity(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> float:
        return self.order_decision(
            current_date,
            group_forecast,
            inventory_position,
            date_column,
            forecast_column,
        ).order_quantity


@dataclass(frozen=True)
class ServiceLevelPolicy:
    """Order-up-to policy using a target service-level forecast quantile."""

    name: str
    forecast_window_days: int
    target_service_level: float

    def __post_init__(self) -> None:
        _validate_positive_int("forecast_window_days", self.forecast_window_days)
        _validate_quantile("target_service_level", self.target_service_level)

    def order_decision(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> PolicyDecision:
        window = _future_window(
            group_forecast,
            current_date,
            self.forecast_window_days,
            date_column,
        )
        selected_quantile, quantile_column = _select_quantile_column(
            window,
            self.target_service_level,
        )
        target_inventory_position = _sum_column(window, quantile_column)
        return _decision(
            target_inventory_position=target_inventory_position,
            inventory_position=inventory_position,
            selected_quantile=selected_quantile,
        )

    def order_quantity(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> float:
        return self.order_decision(
            current_date,
            group_forecast,
            inventory_position,
            date_column,
            forecast_column,
        ).order_quantity


@dataclass(frozen=True)
class CvarRobustPolicy:
    """CVaR-style policy that adds an upper-tail shortage-risk buffer."""

    name: str
    forecast_window_days: int
    base_quantile: float
    tail_quantiles: list[float]
    tail_risk_weight: float

    def __post_init__(self) -> None:
        _validate_positive_int("forecast_window_days", self.forecast_window_days)
        _validate_quantile("base_quantile", self.base_quantile)
        if not self.tail_quantiles:
            raise ValueError("tail_quantiles must not be empty")
        for quantile in self.tail_quantiles:
            _validate_quantile("tail_quantile", quantile)
            if quantile < self.base_quantile:
                raise ValueError("tail quantiles must be greater than or equal to base_quantile")
        _validate_non_negative("tail_risk_weight", self.tail_risk_weight)

    def order_decision(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> PolicyDecision:
        window = _future_window(
            group_forecast,
            current_date,
            self.forecast_window_days,
            date_column,
        )
        selected_quantile, base_column = _select_quantile_column(window, self.base_quantile)
        base_target = _sum_column(window, base_column)
        tail_targets = [
            _sum_column(window, _select_quantile_column(window, quantile)[1])
            for quantile in self.tail_quantiles
        ]
        tail_mean = float(sum(tail_targets) / len(tail_targets))
        tail_shortage_risk = max(tail_mean - base_target, 0.0)
        target_inventory_position = base_target + self.tail_risk_weight * tail_shortage_risk
        return _decision(
            target_inventory_position=target_inventory_position,
            inventory_position=inventory_position,
            selected_quantile=selected_quantile,
            tail_shortage_risk=tail_shortage_risk,
        )

    def order_quantity(
        self,
        current_date: pd.Timestamp,
        group_forecast: pd.DataFrame,
        inventory_position: float,
        date_column: str = "date",
        forecast_column: str = "forecast",
    ) -> float:
        return self.order_decision(
            current_date,
            group_forecast,
            inventory_position,
            date_column,
            forecast_column,
        ).order_quantity


def _future_window(
    group_forecast: pd.DataFrame,
    current_date: pd.Timestamp,
    forecast_window_days: int,
    date_column: str,
) -> pd.DataFrame:
    future = group_forecast.copy()
    future[date_column] = pd.to_datetime(future[date_column])
    window_start = current_date + pd.Timedelta(days=1)
    window_end = current_date + pd.Timedelta(days=forecast_window_days)
    return future[(future[date_column] >= window_start) & (future[date_column] <= window_end)]


def _sum_column(frame: pd.DataFrame, column: str) -> float:
    if column not in frame.columns:
        raise ValueError(f"forecast frame is missing required column: {column}")
    if frame.empty:
        return 0.0
    return float(frame[column].sum())


def _pooled_std_safety_stock(
    window: pd.DataFrame,
    forecast_std_column: str,
    safety_factor: float,
) -> float:
    if safety_factor == 0 or window.empty:
        return 0.0
    if forecast_std_column not in window.columns:
        raise ValueError(f"forecast frame is missing required column: {forecast_std_column}")
    variance_sum = float((window[forecast_std_column].astype(float) ** 2).sum())
    return safety_factor * math.sqrt(variance_sum)


def _select_quantile_column(frame: pd.DataFrame, target_quantile: float) -> tuple[float, str]:
    quantile_columns = _quantile_columns(frame)
    if not quantile_columns:
        raise ValueError("forecast frame has no quantile columns like q_0.80")

    available = sorted(quantile_columns)
    selected = next(
        (quantile for quantile in available if quantile >= target_quantile),
        available[-1],
    )
    return selected, quantile_columns[selected]


def _quantile_columns(frame: pd.DataFrame) -> dict[float, str]:
    columns: dict[float, str] = {}
    for column in frame.columns:
        if not column.startswith("q_"):
            continue
        raw = column.removeprefix("q_").replace("_", ".")
        try:
            quantile = float(raw)
        except ValueError:
            continue
        if 0 < quantile < 1:
            columns[round(quantile, 6)] = column
    return columns


def _decision(
    target_inventory_position: float,
    inventory_position: float,
    safety_stock_units: float = 0.0,
    selected_quantile: float | None = None,
    tail_shortage_risk: float = 0.0,
) -> PolicyDecision:
    return PolicyDecision(
        order_quantity=float(max(target_inventory_position - inventory_position, 0.0)),
        target_inventory_position=float(target_inventory_position),
        safety_stock_units=float(safety_stock_units),
        selected_quantile=selected_quantile,
        tail_shortage_risk=float(tail_shortage_risk),
    )


def _validate_positive_int(field_name: str, value: int) -> None:
    if value <= 0:
        raise ValueError(f"{field_name} must be positive")


def _validate_non_negative(field_name: str, value: float) -> None:
    if value < 0:
        raise ValueError(f"{field_name} must be non-negative")


def _validate_quantile(field_name: str, value: float) -> None:
    if value <= 0 or value >= 1:
        raise ValueError(f"{field_name} must be between 0 and 1")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inventory policy helper utilities.")
    parser.add_argument("--list", action="store_true", help="List implemented policy families.")
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    if args.list:
        print("point_safety_stock")
        print("newsvendor_quantile")
        print("service_level")
        print("cvar_robust")


if __name__ == "__main__":
    main()
