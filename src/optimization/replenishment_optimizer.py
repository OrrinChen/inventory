from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.inventory.cost_model import CostConfig
from src.optimization.constraints import ReplenishmentConstraints


@dataclass(frozen=True)
class AllocationResult:
    """Detailed allocation table plus one-row summary metrics."""

    allocation: pd.DataFrame
    summary: dict[str, float | str]


@dataclass(frozen=True)
class ConstrainedReplenishmentArtifact:
    """Markdown plus source tables for the Phase 11 constrained replenishment report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def build_replenishment_candidates(
    forecast: pd.DataFrame,
    costs: CostConfig,
    constraints: ReplenishmentConstraints,
    current_inventory: Mapping[str, float] | None = None,
    group_column: str = "id",
    forecast_column: str = "forecast",
    priority_column: str = "priority_weight",
) -> pd.DataFrame:
    """Aggregate policy-ready forecast rows into SKU-level replenishment candidates."""
    _validate_forecast(forecast, group_column, forecast_column)
    current_inventory = dict(current_inventory or {})
    critical_ratio = _critical_ratio(costs)
    quantile_columns = _quantile_columns(forecast)
    selected_quantile, selected_column = _select_quantile_column(quantile_columns, critical_ratio)

    records = []
    for group_id, group in forecast.groupby(group_column, sort=True):
        expected_demand = float(group[forecast_column].astype(float).sum())
        target_units = float(group[selected_column].astype(float).sum())
        inventory_position = float(current_inventory.get(str(group_id), 0.0))
        target_order = max(target_units - inventory_position, 0.0)
        priority_weight = (
            float(group[priority_column].dropna().iloc[0])
            if priority_column in group.columns and not group[priority_column].dropna().empty
            else 1.0
        )
        uncertainty_source = (
            str(group["forecast_uncertainty_source"].dropna().iloc[0])
            if "forecast_uncertainty_source" in group.columns
            and not group["forecast_uncertainty_source"].dropna().empty
            else "unknown"
        )
        records.append(
            {
                group_column: group_id,
                "expected_demand": expected_demand,
                "target_order_quantity": target_order,
                "independent_newsvendor_order": target_order,
                "independent_service_level_order": target_order,
                "selected_quantile": selected_quantile,
                "forecast_uncertainty_source": uncertainty_source,
                "priority_weight": priority_weight,
                "unit_order_cost": constraints.unit_order_cost,
                "unit_storage_units": 1.0,
                "unit_stockout_cost": costs.stockout_cost_per_unit,
                "unit_holding_cost": costs.holding_cost_per_unit,
                "minimum_service_units": target_order * constraints.service_level_floor,
            }
        )
    return pd.DataFrame(records).sort_values(group_column).reset_index(drop=True)


def allocate_greedy(
    candidates: pd.DataFrame,
    constraints: ReplenishmentConstraints,
    method_name: str = "constrained_greedy",
) -> AllocationResult:
    """Allocate scarce units by filling candidates in stable SKU order."""
    _validate_candidates(candidates)
    remaining_units = int(constraints.max_constrained_units)
    allocations = []
    for _, row in candidates.sort_values("id").iterrows():
        target = int(row["target_order_quantity"])
        allocated = float(min(target, remaining_units))
        remaining_units -= int(allocated)
        allocations.append({**row.to_dict(), "allocated_order_quantity": allocated})
    allocation = pd.DataFrame(allocations)
    return _allocation_result(allocation, constraints, method_name)


def optimize_replenishment_allocation(
    candidates: pd.DataFrame,
    constraints: ReplenishmentConstraints,
    method_name: str = "constrained_optimization",
) -> AllocationResult:
    """Allocate units to the highest marginal shortage-cost reduction first."""
    _validate_candidates(candidates)
    allocation = candidates.copy()
    allocation["allocated_order_quantity"] = 0.0
    remaining_units = int(constraints.max_constrained_units)

    while remaining_units > 0:
        best_index = _best_marginal_candidate_index(allocation)
        if best_index is None:
            break
        allocation.loc[best_index, "allocated_order_quantity"] += 1.0
        remaining_units -= 1

    return _allocation_result(allocation, constraints, method_name)


def compare_replenishment_allocations(
    candidates: pd.DataFrame,
    constraints: ReplenishmentConstraints,
) -> pd.DataFrame:
    """Compare unconstrained independent policies with constrained allocation methods."""
    independent_newsvendor = _independent_result(
        candidates,
        constraints,
        order_column="independent_newsvendor_order",
        method_name="independent_newsvendor",
    )
    independent_service_level = _independent_result(
        candidates,
        constraints,
        order_column="independent_service_level_order",
        method_name="independent_service_level",
    )
    greedy = allocate_greedy(candidates, constraints)
    optimized = optimize_replenishment_allocation(candidates, constraints)

    summaries = [
        independent_newsvendor.summary,
        independent_service_level.summary,
        greedy.summary,
        optimized.summary,
    ]
    table = pd.DataFrame(summaries)
    oracle_cost = float(
        table.loc[
            table["method"].eq("independent_newsvendor"),
            "constrained_total_cost",
        ].iloc[0]
    )
    greedy_cost = float(
        table.loc[
            table["method"].eq("constrained_greedy"),
            "constrained_total_cost",
        ].iloc[0]
    )
    table["regret_vs_unconstrained_oracle"] = table["constrained_total_cost"] - oracle_cost
    table["cost_saving_vs_greedy"] = greedy_cost - table["constrained_total_cost"]
    table.loc[table["method"].eq("constrained_greedy"), "cost_saving_vs_greedy"] = 0.0
    return table.sort_values("method").reset_index(drop=True)


def render_constrained_replenishment_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: Constrained Replenishment Report",
) -> str:
    """Render the Phase 11 constrained replenishment report."""
    if "allocation_comparison" not in tables:
        raise ValueError("tables must include allocation_comparison")
    comparison = tables["allocation_comparison"]
    if comparison.empty:
        raise ValueError("allocation_comparison table must not be empty")

    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        (
            "## Shared Constraints\n\n"
            "This report extends independent SKU policies into a constrained replenishment "
            "decision under shared budget and capacity limits. The same forecast/quantile schema "
            "used by the inventory policies feeds the allocation candidates."
        ),
        "## Allocation Comparison\n\n" + _markdown_table(comparison),
        (
            "## Interpretation\n\n"
            "The constrained optimizer prioritizes units with the largest marginal shortage-cost "
            "reduction. This shows how uncertainty-aware forecasts change allocation when "
            "resources are scarce: high-priority or calibrated-demand SKUs can receive units "
            "before lower-impact independent orders."
        ),
        (
            "## Known Limitations\n\n"
            "- The optimization is a transparent greedy marginal-benefit allocator, not a full "
            "MILP.\n"
            "- Costs remain simulated scenario outcomes, not true Walmart replenishment costs.\n"
            "- The committed report is a synthetic no-data artifact."
        ),
        (
            "## Reproducibility\n\n"
            "```bash\n"
            "python3 -m src.optimization.replenishment_optimizer --demo "
            "--report-output reports/constrained_replenishment_report.md "
            "--table-output reports/tables/constrained_replenishment.csv\n"
            "```"
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def build_demo_constrained_replenishment_artifact() -> ConstrainedReplenishmentArtifact:
    """Build a synthetic no-data constrained replenishment report artifact."""
    constraints = ReplenishmentConstraints(
        budget_limit=9.0,
        storage_capacity_units=9.0,
        order_capacity_units=9.0,
        service_level_floor=0.75,
    )
    candidates = build_replenishment_candidates(
        forecast=_demo_forecast(),
        costs=CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=10.0),
        constraints=constraints,
    )
    comparison = compare_replenishment_allocations(candidates, constraints)
    tables = {"allocation_comparison": comparison}
    markdown = render_constrained_replenishment_report(tables)
    return ConstrainedReplenishmentArtifact(markdown=markdown, tables=tables)


def write_constrained_replenishment_artifacts(
    artifact: ConstrainedReplenishmentArtifact,
    report_output: Path,
    table_output: Path,
) -> None:
    """Write the Phase 11 Markdown report and source CSV table."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    table_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["allocation_comparison"].to_csv(table_output, index=False)


def _independent_result(
    candidates: pd.DataFrame,
    constraints: ReplenishmentConstraints,
    order_column: str,
    method_name: str,
) -> AllocationResult:
    allocation = candidates.copy()
    allocation["allocated_order_quantity"] = allocation[order_column].astype(float)
    return _allocation_result(allocation, constraints, method_name)


def _allocation_result(
    allocation: pd.DataFrame,
    constraints: ReplenishmentConstraints,
    method_name: str,
) -> AllocationResult:
    allocation = allocation.copy()
    allocation["shortage_units"] = (
        allocation["target_order_quantity"].astype(float)
        - allocation["allocated_order_quantity"].astype(float)
    ).clip(lower=0.0)
    allocation["overage_units"] = (
        allocation["allocated_order_quantity"].astype(float)
        - allocation["expected_demand"].astype(float)
    ).clip(lower=0.0)
    allocation["stockout_cost"] = (
        allocation["shortage_units"]
        * allocation["unit_stockout_cost"].astype(float)
        * allocation["priority_weight"].astype(float)
    )
    allocation["holding_cost"] = allocation["overage_units"] * allocation[
        "unit_holding_cost"
    ].astype(float)
    allocation["total_cost"] = allocation["stockout_cost"] + allocation["holding_cost"]
    allocation["service_level_violation"] = allocation["allocated_order_quantity"].astype(
        float
    ) < allocation["minimum_service_units"].astype(float)

    allocated_units = float(allocation["allocated_order_quantity"].sum())
    summary = {
        "method": method_name,
        "allocated_units": allocated_units,
        "budget_utilization": constraints.budget_utilization(allocated_units),
        "capacity_utilization": constraints.capacity_utilization(allocated_units),
        "order_capacity_utilization": constraints.order_capacity_utilization(allocated_units),
        "constrained_total_cost": float(allocation["total_cost"].sum()),
        "stockout_cost": float(allocation["stockout_cost"].sum()),
        "holding_cost": float(allocation["holding_cost"].sum()),
        "service_level_violation_rate": float(allocation["service_level_violation"].mean()),
    }
    return AllocationResult(allocation=allocation.reset_index(drop=True), summary=summary)


def _best_marginal_candidate_index(allocation: pd.DataFrame) -> int | None:
    remaining = allocation[
        allocation["allocated_order_quantity"].astype(float)
        < allocation["target_order_quantity"].astype(float)
    ].copy()
    if remaining.empty:
        return None
    remaining["marginal_value"] = remaining["unit_stockout_cost"].astype(float) * remaining[
        "priority_weight"
    ].astype(float)
    return int(remaining.sort_values(["marginal_value", "id"], ascending=[False, True]).index[0])


def _critical_ratio(costs: CostConfig) -> float:
    denominator = costs.stockout_cost_per_unit + costs.holding_cost_per_unit
    if denominator <= 0:
        raise ValueError("holding and stockout costs cannot both be zero")
    return float(costs.stockout_cost_per_unit / denominator)


def _quantile_columns(forecast: pd.DataFrame) -> dict[float, str]:
    columns = {}
    for column in forecast.columns:
        if not column.startswith("q_"):
            continue
        try:
            quantile = float(column.removeprefix("q_"))
        except ValueError:
            continue
        if 0 < quantile < 1:
            columns[round(quantile, 6)] = column
    return columns


def _select_quantile_column(
    quantile_columns: dict[float, str],
    target_quantile: float,
) -> tuple[float, str]:
    if not quantile_columns:
        return 0.50, "forecast"
    available = sorted(quantile_columns)
    selected = next(
        (quantile for quantile in available if quantile >= target_quantile),
        available[-1],
    )
    return selected, quantile_columns[selected]


def _validate_forecast(forecast: pd.DataFrame, group_column: str, forecast_column: str) -> None:
    missing = {group_column, forecast_column} - set(forecast.columns)
    if missing:
        raise ValueError(f"forecast missing required columns: {sorted(missing)}")
    if forecast.empty:
        raise ValueError("forecast must not be empty")


def _validate_candidates(candidates: pd.DataFrame) -> None:
    required = {
        "id",
        "expected_demand",
        "target_order_quantity",
        "priority_weight",
        "unit_stockout_cost",
        "unit_holding_cost",
        "minimum_service_units",
    }
    missing = required - set(candidates.columns)
    if missing:
        raise ValueError(f"candidates missing required columns: {sorted(missing)}")
    if candidates.empty:
        raise ValueError("candidates must not be empty")


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_forecast() -> pd.DataFrame:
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


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build Phase 11 constrained replenishment artifacts."
    )
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/constrained_replenishment_report.md"),
        help="Markdown report output path.",
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=Path("reports/tables/constrained_replenishment.csv"),
        help="Constrained replenishment CSV output path.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    artifact = build_demo_constrained_replenishment_artifact()
    write_constrained_replenishment_artifacts(
        artifact=artifact,
        report_output=args.report_output,
        table_output=args.table_output,
    )
    print(f"wrote {args.report_output}")
    print(f"wrote {args.table_output}")


if __name__ == "__main__":
    main()
