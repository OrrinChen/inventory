from __future__ import annotations

import pandas as pd
import pytest

from src.inventory.cost_model import CostConfig
from src.optimization.constraints import ReplenishmentConstraints
from src.optimization.replenishment_optimizer import (
    allocate_greedy,
    build_demo_constrained_replenishment_artifact,
    build_replenishment_candidates,
    compare_replenishment_allocations,
    optimize_replenishment_allocation,
    render_constrained_replenishment_report,
)


def _forecast() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": "sku_A",
                "date": "2020-01-01",
                "horizon": 1,
                "forecast": 8.0,
                "q_0.80": 8.0,
                "q_0.90": 8.0,
                "forecast_uncertainty_source": "point_envelope",
            },
            {
                "id": "sku_B",
                "date": "2020-01-01",
                "horizon": 1,
                "forecast": 5.0,
                "q_0.80": 5.0,
                "q_0.90": 5.0,
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "priority_weight": 4.0,
            },
            {
                "id": "sku_C",
                "date": "2020-01-01",
                "horizon": 1,
                "forecast": 4.0,
                "q_0.80": 4.0,
                "q_0.90": 4.0,
                "forecast_uncertainty_source": "split_conformal_interval",
                "priority_weight": 3.0,
            },
        ]
    )


def _constraints() -> ReplenishmentConstraints:
    return ReplenishmentConstraints(
        budget_limit=9.0,
        storage_capacity_units=9.0,
        order_capacity_units=9.0,
        unit_order_cost=1.0,
        service_level_floor=0.75,
    )


def test_replenishment_candidates_consume_policy_ready_forecast_schema() -> None:
    candidates = build_replenishment_candidates(
        forecast=_forecast(),
        costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        constraints=_constraints(),
    ).set_index("id")

    assert candidates.loc["sku_A", "selected_quantile"] == 0.90
    assert candidates.loc["sku_A", "expected_demand"] == 8.0
    assert candidates.loc["sku_A", "target_order_quantity"] == 8.0
    assert candidates.loc["sku_A", "minimum_service_units"] == 6.0
    assert candidates.loc["sku_B", "priority_weight"] == 4.0
    assert candidates.loc["sku_C", "forecast_uncertainty_source"] == "split_conformal_interval"


def test_replenishment_constraints_reject_invalid_values() -> None:
    with pytest.raises(ValueError, match="budget_limit"):
        ReplenishmentConstraints(
            budget_limit=-1.0,
            storage_capacity_units=10.0,
            order_capacity_units=10.0,
        )

    with pytest.raises(ValueError, match="service_level_floor"):
        ReplenishmentConstraints(
            budget_limit=10.0,
            storage_capacity_units=10.0,
            order_capacity_units=10.0,
            service_level_floor=1.5,
        )


def test_greedy_allocation_respects_shared_budget_and_capacity() -> None:
    candidates = build_replenishment_candidates(
        _forecast(),
        costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        constraints=_constraints(),
    )

    result = allocate_greedy(candidates, _constraints())
    allocation = result.allocation.set_index("id")

    assert allocation["allocated_order_quantity"].sum() == 9.0
    assert allocation.loc["sku_A", "allocated_order_quantity"] == 8.0
    assert allocation.loc["sku_B", "allocated_order_quantity"] == 1.0
    assert result.summary["budget_utilization"] == 1.0
    assert result.summary["capacity_utilization"] == 1.0
    assert result.summary["order_capacity_utilization"] == 1.0
    assert round(result.summary["service_level_violation_rate"], 6) == 0.666667


def test_optimization_allocation_improves_cost_vs_greedy_under_same_constraints() -> None:
    candidates = build_replenishment_candidates(
        _forecast(),
        costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        constraints=_constraints(),
    )
    greedy = allocate_greedy(candidates, _constraints())
    optimized = optimize_replenishment_allocation(candidates, _constraints())
    comparison = compare_replenishment_allocations(candidates, _constraints())
    indexed = comparison.set_index("method")

    assert optimized.summary["constrained_total_cost"] < greedy.summary["constrained_total_cost"]
    assert optimized.allocation.set_index("id").loc["sku_B", "allocated_order_quantity"] == 5.0
    assert optimized.allocation.set_index("id").loc["sku_C", "allocated_order_quantity"] == 4.0
    assert set(comparison["method"]) == {
        "independent_newsvendor",
        "independent_service_level",
        "constrained_greedy",
        "constrained_optimization",
    }
    assert indexed.loc["independent_newsvendor", "regret_vs_unconstrained_oracle"] == 0.0
    assert indexed.loc["constrained_optimization", "cost_saving_vs_greedy"] > 0.0
    assert indexed.loc["constrained_optimization", "budget_utilization"] == 1.0


def test_constrained_replenishment_report_explains_uncertainty_and_constraints() -> None:
    candidates = build_replenishment_candidates(
        _forecast(),
        costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        constraints=_constraints(),
    )
    comparison = compare_replenishment_allocations(candidates, _constraints())
    markdown = render_constrained_replenishment_report({"allocation_comparison": comparison})

    assert "forecast accuracy != decision quality" in markdown
    assert "budget and capacity" in markdown
    assert "uncertainty-aware forecasts change allocation" in markdown
    assert "constrained_optimization" in markdown


def test_demo_constrained_replenishment_artifact_contains_report_and_table() -> None:
    artifact = build_demo_constrained_replenishment_artifact()

    assert set(artifact.tables) == {"allocation_comparison"}
    assert "Constrained Replenishment" in artifact.markdown
    assert "service_level_violation_rate" in artifact.tables["allocation_comparison"].columns
