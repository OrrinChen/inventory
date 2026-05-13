"""Stress-scenario bottleneck diagnostics."""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from inventoryflowopt.data.demand_scenarios import DemandScenarioBundle, ScenarioDemandRow
from inventoryflowopt.models.sparse_activation import build_fulfillment_activation
from inventoryflowopt.network.schema import SyntheticNetwork
from inventoryflowopt.policies.heuristics import cheapest_eligible_warehouse_by_region
from inventoryflowopt.policies.schema import PolicyPlan


@dataclass(frozen=True)
class DiagnosticRow:
    """One stress diagnostic row."""

    scenario_name: str
    bottleneck: str
    entity_type: str
    entity_id: str
    metric_name: str
    metric_value: float
    severity: str
    evidence: str
    suggested_action: str

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


def apply_network_demand_stress(
    scenarios: DemandScenarioBundle,
    network: SyntheticNetwork,
) -> DemandScenarioBundle:
    """Scale demand by synthetic SKU and region stress multipliers.

    M5 provides demand signals only. Phase 8 stress configs are synthetic controlled experiments,
    so this helper applies the generated SKU demand weights and region multipliers before policy
    diagnostics are run.
    """
    sku_weight = {sku.sku_id: sku.demand_weight for sku in network.skus}
    region_multiplier = {region.region_id: region.demand_multiplier for region in network.regions}
    adjusted_rows = [
        replace(
            row,
            demand=round(
                row.demand
                * sku_weight.get(row.sku_id, 1.0)
                * region_multiplier.get(row.region_id, 1.0),
                4,
            ),
        )
        for row in scenarios.demand_rows
    ]
    return DemandScenarioBundle(
        train_scenarios=scenarios.train_scenarios,
        oos_scenarios=scenarios.oos_scenarios,
        train_probabilities=scenarios.train_probabilities,
        oos_probabilities=scenarios.oos_probabilities,
        demand_rows=adjusted_rows,
        split=scenarios.split,
    )


def build_stress_diagnostics(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    plan: PolicyPlan,
    *,
    scenario_name: str,
    activation_top_k: int = 1,
    top_n: int = 5,
) -> list[DiagnosticRow]:
    """Build Phase 8 bottleneck diagnostics for one stress run."""
    rows: list[DiagnosticRow] = []
    rows.extend(_capacity_rows(network, plan, scenario_name=scenario_name, top_n=top_n))
    rows.extend(_stockout_rows(network, scenarios, plan, scenario_name=scenario_name, top_n=top_n))
    rows.extend(_sla_rows(network, scenario_name=scenario_name, top_n=top_n))
    rows.extend(
        _sparse_removed_arc_rows(
            network,
            scenarios,
            scenario_name=scenario_name,
            activation_top_k=activation_top_k,
            top_n=top_n,
        )
    )
    return rows


def write_diagnostic_rows(
    rows: list[DiagnosticRow],
    output_dir: str | Path,
    *,
    filename: str = "diagnostics.csv",
) -> Path:
    """Write stress diagnostic rows."""
    if not rows:
        raise ValueError("cannot write empty diagnostics table")
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    path = target / filename
    table_rows = [row.to_row() for row in rows]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(table_rows[0]),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(table_rows)
    return path


def diagnostic_summary(rows: list[DiagnosticRow]) -> dict[str, Any]:
    """Return CLI-friendly diagnostic metadata."""
    return {
        "diagnostic_rows": len(rows),
        "bottlenecks": sorted({row.bottleneck for row in rows}),
        "high_severity_rows": sum(1 for row in rows if row.severity == "high"),
    }


def _capacity_rows(
    network: SyntheticNetwork,
    plan: PolicyPlan,
    *,
    scenario_name: str,
    top_n: int,
) -> list[DiagnosticRow]:
    sku_volume = {sku.sku_id: sku.volume for sku in network.skus}
    capacity = {
        warehouse.warehouse_id: warehouse.storage_capacity for warehouse in network.warehouses
    }
    used_volume: dict[str, float] = defaultdict(float)
    for row in plan.placement_rows:
        used_volume[row.warehouse_id] += row.quantity * sku_volume[row.sku_id]
    utilizations = [
        (
            used_volume[warehouse_id] / capacity[warehouse_id] if capacity[warehouse_id] else 0.0,
            warehouse_id,
            used_volume[warehouse_id],
            capacity[warehouse_id],
        )
        for warehouse_id in capacity
    ]
    rows: list[DiagnosticRow] = []
    for utilization, warehouse_id, used, cap in sorted(utilizations, reverse=True)[:top_n]:
        rows.append(
            DiagnosticRow(
                scenario_name=scenario_name,
                bottleneck="warehouse_capacity",
                entity_type="warehouse",
                entity_id=warehouse_id,
                metric_name="initial_placement_utilization",
                metric_value=round(utilization, 6),
                severity=_capacity_severity(utilization),
                evidence=(
                    f"{warehouse_id} initial placement uses {used:.2f} volume out of "
                    f"{cap:.2f} capacity ({100 * utilization:.1f}%)."
                ),
                suggested_action="increase capacity, relax activation, or rebalance placement",
            )
        )
    return rows


def _stockout_rows(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    plan: PolicyPlan,
    *,
    scenario_name: str,
    top_n: int,
) -> list[DiagnosticRow]:
    result = _oos_shortage_by_sku(network, scenarios, plan)
    rows: list[DiagnosticRow] = []
    for shortage, sku_id, demand in result[:top_n]:
        stockout_rate = 0.0 if demand == 0 else shortage / demand
        rows.append(
            DiagnosticRow(
                scenario_name=scenario_name,
                bottleneck="top_stockout_sku",
                entity_type="sku",
                entity_id=sku_id,
                metric_name="oos_shortage_units",
                metric_value=round(shortage, 6),
                severity=_stockout_severity(stockout_rate),
                evidence=(
                    f"{sku_id} has {shortage:.2f} OOS shortage units out of "
                    f"{demand:.2f} demand ({100 * stockout_rate:.1f}% shortage rate)."
                ),
                suggested_action="raise target stock, expand replenishment, or add service arcs",
            )
        )
    return rows


def _sla_rows(
    network: SyntheticNetwork,
    *,
    scenario_name: str,
    top_n: int,
) -> list[DiagnosticRow]:
    warehouses = {warehouse.warehouse_id for warehouse in network.warehouses}
    by_region: dict[str, list] = defaultdict(list)
    for row in network.warehouse_regions:
        by_region[row.region_id].append(row)

    scored = []
    for region in network.regions:
        rows = by_region[region.region_id]
        eligible = [row for row in rows if row.eligible]
        ineligible = [row for row in rows if not row.eligible]
        max_penalty = max((row.sla_penalty for row in ineligible), default=0.0)
        scored.append((len(eligible), -max_penalty, region.region_id, len(ineligible), max_penalty))

    diagnostics: list[DiagnosticRow] = []
    for eligible_count, negative_penalty, region_id, ineligible_count, max_penalty in sorted(
        scored
    )[:top_n]:
        del negative_penalty
        total = len(warehouses)
        diagnostics.append(
            DiagnosticRow(
                scenario_name=scenario_name,
                bottleneck="sla_bottleneck",
                entity_type="region",
                entity_id=region_id,
                metric_name="eligible_warehouse_count",
                metric_value=float(eligible_count),
                severity="high" if eligible_count <= 1 else "medium",
                evidence=(
                    f"{region_id} has {eligible_count}/{total} eligible warehouses; "
                    f"{ineligible_count} arcs carry SLA penalties up to {max_penalty:.2f}."
                ),
                suggested_action="relax SLA threshold or add candidate warehouse-region arcs",
            )
        )
    return diagnostics


def _sparse_removed_arc_rows(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    *,
    scenario_name: str,
    activation_top_k: int,
    top_n: int,
) -> list[DiagnosticRow]:
    region_ids = sorted({row.region_id for row in scenarios.demand_rows})
    dense = build_fulfillment_activation(
        network,
        region_ids=region_ids,
        activation_mode="dense",
        top_k=activation_top_k,
    )
    sparse = build_fulfillment_activation(
        network,
        region_ids=region_ids,
        activation_mode="sparse",
        top_k=activation_top_k,
    )
    scored = []
    for region_id in region_ids:
        removed = sorted(
            set(dense.active_by_region[region_id]) - set(sparse.active_by_region[region_id])
        )
        scored.append((len(removed), region_id, removed, len(dense.active_by_region[region_id])))

    rows: list[DiagnosticRow] = []
    for removed_count, region_id, removed, candidate_count in sorted(scored, reverse=True)[:top_n]:
        active_count = len(sparse.active_by_region[region_id])
        rows.append(
            DiagnosticRow(
                scenario_name=scenario_name,
                bottleneck="sparse_removed_arcs",
                entity_type="region",
                entity_id=region_id,
                metric_name="removed_warehouse_region_arcs",
                metric_value=float(removed_count),
                severity="high" if removed_count >= candidate_count - 1 else "medium",
                evidence=(
                    f"{region_id} keeps {active_count}/{candidate_count} eligible warehouses; "
                    f"removed warehouses: {','.join(removed) if removed else 'none'}."
                ),
                suggested_action="increase activation top-k if OOS cost or fill rate degrades",
            )
        )
    return rows


def _oos_shortage_by_sku(
    network: SyntheticNetwork,
    scenarios: DemandScenarioBundle,
    plan: PolicyPlan,
) -> list[tuple[float, str, float]]:
    region_to_warehouse = cheapest_eligible_warehouse_by_region(network)
    initial_inventory = {
        (row.sku_id, row.warehouse_id): row.quantity for row in plan.placement_rows
    }
    replenishment = defaultdict(float)
    for row in plan.replenishment_rows:
        replenishment[(row.sku_id, row.warehouse_id, row.day)] += row.quantity

    demand_by_sku: dict[str, float] = defaultdict(float)
    shortage_by_sku: dict[str, float] = defaultdict(float)
    for scenario in scenarios.oos_scenarios:
        inventory = defaultdict(float, initial_inventory)
        rows_by_period = _oos_rows_by_period(scenarios, scenario.scenario_id)
        for period in sorted(rows_by_period):
            for (sku_id, warehouse_id, day), quantity in replenishment.items():
                if day == period:
                    inventory[(sku_id, warehouse_id)] += quantity
            for row in rows_by_period[period]:
                warehouse_id = region_to_warehouse[row.region_id]
                key = (row.sku_id, warehouse_id)
                fulfilled = min(inventory[key], row.demand)
                shortage = row.demand - fulfilled
                inventory[key] -= fulfilled
                demand_by_sku[row.sku_id] += row.demand
                shortage_by_sku[row.sku_id] += shortage

    return sorted(
        [
            (round(shortage_by_sku[sku_id], 6), sku_id, round(demand, 6))
            for sku_id, demand in demand_by_sku.items()
        ],
        reverse=True,
    )


def _oos_rows_by_period(
    scenarios: DemandScenarioBundle,
    scenario_id: str,
) -> dict[int, list[ScenarioDemandRow]]:
    rows_by_period: dict[int, list[ScenarioDemandRow]] = defaultdict(list)
    for row in scenarios.demand_rows:
        if row.set_name == "oos" and row.scenario_id == scenario_id:
            rows_by_period[row.period].append(row)
    for rows in rows_by_period.values():
        rows.sort(key=lambda row: (row.sku_id, row.region_id))
    return rows_by_period


def _capacity_severity(utilization: float) -> str:
    if utilization >= 0.9:
        return "high"
    if utilization >= 0.7:
        return "medium"
    return "low"


def _stockout_severity(stockout_rate: float) -> str:
    if stockout_rate >= 0.2:
        return "high"
    if stockout_rate > 0:
        return "medium"
    return "low"
