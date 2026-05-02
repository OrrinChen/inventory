from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReplenishmentConstraints:
    """Shared constraints for one replenishment allocation decision."""

    budget_limit: float
    storage_capacity_units: float
    order_capacity_units: float
    unit_order_cost: float = 1.0
    service_level_floor: float = 0.0

    def __post_init__(self) -> None:
        for field_name in [
            "budget_limit",
            "storage_capacity_units",
            "order_capacity_units",
            "unit_order_cost",
        ]:
            value = float(getattr(self, field_name))
            if value <= 0:
                raise ValueError(f"{field_name} must be positive")
        if self.service_level_floor < 0 or self.service_level_floor > 1:
            raise ValueError("service_level_floor must be between 0 and 1")

    @property
    def max_affordable_units(self) -> float:
        return self.budget_limit / self.unit_order_cost

    @property
    def max_constrained_units(self) -> float:
        return min(
            self.max_affordable_units,
            self.storage_capacity_units,
            self.order_capacity_units,
        )

    def budget_utilization(self, allocated_units: float) -> float:
        return float((allocated_units * self.unit_order_cost) / self.budget_limit)

    def capacity_utilization(self, allocated_units: float) -> float:
        return float(allocated_units / self.storage_capacity_units)

    def order_capacity_utilization(self, allocated_units: float) -> float:
        return float(allocated_units / self.order_capacity_units)
