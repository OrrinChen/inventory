from __future__ import annotations

from inventoryflowopt.config import load_config
from inventoryflowopt.data.demand_scenarios import sample_demand_scenarios
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.network.generator import generate_network
from inventoryflowopt.policies.base_stock import build_base_stock_policy
from inventoryflowopt.policies.newsvendor import build_newsvendor_policy
from inventoryflowopt.policies.schema import PolicyPlan, ReplenishmentRow


def test_base_stock_policy_outputs_nonnegative_capacity_feasible_plan() -> None:
    network, scenarios = _network_and_scenarios()

    plan = build_base_stock_policy(network, scenarios)

    assert plan.policy_name == "base_stock"
    assert plan.placement_rows
    assert plan.replenishment_rows
    assert min(row.quantity for row in plan.placement_rows) >= 0
    assert min(row.quantity for row in plan.replenishment_rows) >= 0
    assert _max_capacity_violation(network, plan) <= 1e-6


def test_newsvendor_policy_outputs_nonnegative_capacity_feasible_plan() -> None:
    network, scenarios = _network_and_scenarios()

    plan = build_newsvendor_policy(network, scenarios)

    assert plan.policy_name == "newsvendor"
    assert plan.placement_rows
    assert plan.replenishment_rows
    assert min(row.quantity for row in plan.placement_rows) >= 0
    assert min(row.quantity for row in plan.replenishment_rows) >= 0
    assert _max_capacity_violation(network, plan) <= 1e-6


def test_heuristic_policies_can_be_evaluated_on_oos_paths() -> None:
    network, scenarios = _network_and_scenarios()
    plan = build_base_stock_policy(network, scenarios)

    metrics = evaluate_policy_oos(network, scenarios, plan)

    assert metrics.policy_name == "base_stock"
    assert metrics.oos_scenarios == 2
    assert metrics.total_demand > 0
    assert metrics.fulfilled_units >= 0
    assert metrics.shortage_units >= 0
    assert 0 <= metrics.fill_rate <= 1
    assert metrics.total_cost >= 0


def test_oos_evaluator_applies_planned_replenishment() -> None:
    network, scenarios = _network_and_scenarios()
    plan = PolicyPlan(
        policy_name="replenishment_only_fixture",
        placement_rows=[],
        replenishment_rows=[
            ReplenishmentRow(
                policy_name="replenishment_only_fixture",
                sku_id="SKU_0001",
                fc_id="FC_01",
                warehouse_id=warehouse.warehouse_id,
                day=1,
                quantity=100.0,
            )
            for warehouse in network.warehouses
        ],
    )

    metrics = evaluate_policy_oos(network, scenarios, plan)

    assert metrics.fulfilled_units > 0
    assert metrics.fill_rate > 0


def _network_and_scenarios():
    config = load_config("configs/tiny.yaml")
    network = generate_network(config)
    sales = load_m5_sales_wide("examples/m5_sales_tiny.csv")
    observations = transform_sales_to_demand(sales)
    scenarios = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=3,
        oos_scenarios=2,
        seed=config.experiment.seed,
    )
    return network, scenarios


def _max_capacity_violation(network, plan) -> float:
    sku_volume = {sku.sku_id: sku.volume for sku in network.skus}
    capacity = {
        warehouse.warehouse_id: warehouse.storage_capacity for warehouse in network.warehouses
    }
    used = {warehouse_id: 0.0 for warehouse_id in capacity}
    for row in plan.placement_rows:
        used[row.warehouse_id] += row.quantity * sku_volume[row.sku_id]
    return max(used[warehouse_id] - capacity[warehouse_id] for warehouse_id in capacity)
