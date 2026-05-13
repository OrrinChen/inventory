"""Sparse SKU-warehouse fulfillment arc activation rules."""

from __future__ import annotations

from dataclasses import dataclass

from inventoryflowopt.network.schema import SyntheticNetwork


@dataclass(frozen=True)
class FulfillmentActivation:
    """Selected warehouse-region fulfillment arcs for an SAA model."""

    activation_mode: str
    top_k: int
    active_by_region: dict[str, list[str]]
    active_warehouses: list[str]
    candidate_warehouse_region_arcs: int
    active_warehouse_region_arcs: int


def build_fulfillment_activation(
    network: SyntheticNetwork,
    *,
    region_ids: list[str],
    activation_mode: str,
    top_k: int = 1,
) -> FulfillmentActivation:
    """Return dense or sparse warehouse choices for each demand region.

    Dense activation keeps every eligible warehouse-region arc. Sparse activation keeps only the
    `top_k` cheapest eligible warehouses per region using fulfillment cost plus SLA penalty. The
    rule is deliberately simple and deterministic so Phase 7 can isolate the dense-vs-sparse
    extensive-form ablation without introducing a new algorithmic claim.
    """
    if activation_mode not in {"dense", "sparse"}:
        raise ValueError("activation_mode must be 'dense' or 'sparse'")
    if top_k <= 0:
        raise ValueError("top_k must be positive")

    candidate_by_region = _eligible_warehouses_by_region(network, region_ids=region_ids)
    if activation_mode == "dense":
        active_by_region = candidate_by_region
    else:
        active_by_region = {
            region_id: _top_k_warehouses(network, region_id, warehouses, top_k)
            for region_id, warehouses in candidate_by_region.items()
        }

    return FulfillmentActivation(
        activation_mode=activation_mode,
        top_k=top_k,
        active_by_region=active_by_region,
        active_warehouses=sorted(_active_warehouses(active_by_region)),
        candidate_warehouse_region_arcs=sum(len(value) for value in candidate_by_region.values()),
        active_warehouse_region_arcs=sum(len(value) for value in active_by_region.values()),
    )


def _eligible_warehouses_by_region(
    network: SyntheticNetwork,
    *,
    region_ids: list[str],
) -> dict[str, list[str]]:
    requested_regions = set(region_ids)
    mapping: dict[str, list[str]] = {region_id: [] for region_id in region_ids}
    for row in network.warehouse_regions:
        if row.region_id in requested_regions and row.eligible:
            mapping[row.region_id].append(row.warehouse_id)
    missing = [region_id for region_id, warehouses in mapping.items() if not warehouses]
    if missing:
        raise ValueError(f"regions without eligible warehouses: {missing}")
    return {region_id: sorted(warehouses) for region_id, warehouses in mapping.items()}


def _active_warehouses(active_by_region: dict[str, list[str]]) -> set[str]:
    return {warehouse_id for warehouses in active_by_region.values() for warehouse_id in warehouses}


def _top_k_warehouses(
    network: SyntheticNetwork,
    region_id: str,
    warehouses: list[str],
    top_k: int,
) -> list[str]:
    cost_by_warehouse = {
        row.warehouse_id: row.fulfillment_cost + row.sla_penalty
        for row in network.warehouse_regions
        if row.region_id == region_id and row.warehouse_id in set(warehouses)
    }
    return [
        warehouse_id
        for warehouse_id in sorted(
            warehouses,
            key=lambda value: (cost_by_warehouse[value], value),
        )[: min(top_k, len(warehouses))]
    ]
