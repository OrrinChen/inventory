from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class PipelineOrder:
    """A replenishment order scheduled to arrive on a future date."""

    order_date: pd.Timestamp
    arrival_date: pd.Timestamp
    quantity: float


class OrderPipeline:
    """Track outstanding replenishment orders and receive arrivals by date."""

    def __init__(self) -> None:
        self._orders: list[PipelineOrder] = []

    def place(
        self,
        order_date: pd.Timestamp | str,
        arrival_date: pd.Timestamp | str,
        quantity: float,
    ) -> None:
        if quantity < 0:
            raise ValueError("order quantity must be non-negative")
        if quantity == 0:
            return

        self._orders.append(
            PipelineOrder(
                order_date=pd.Timestamp(order_date),
                arrival_date=pd.Timestamp(arrival_date),
                quantity=float(quantity),
            )
        )

    def receive(self, current_date: pd.Timestamp | str) -> float:
        date = pd.Timestamp(current_date)
        arriving = [order for order in self._orders if order.arrival_date == date]
        self._orders = [order for order in self._orders if order.arrival_date != date]
        return float(sum(order.quantity for order in arriving))

    def pending_quantity(self) -> float:
        return float(sum(order.quantity for order in self._orders))
