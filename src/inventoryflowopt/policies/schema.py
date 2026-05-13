"""Policy plan schema and CSV writing utilities."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PlacementRow:
    """Initial stock placement for one SKU at one warehouse."""

    policy_name: str
    sku_id: str
    warehouse_id: str
    quantity: float


@dataclass(frozen=True)
class ReplenishmentRow:
    """Planned non-solver replenishment from an FC to a warehouse."""

    policy_name: str
    sku_id: str
    fc_id: str
    warehouse_id: str
    day: int
    quantity: float


@dataclass(frozen=True)
class PolicyPlan:
    """Heuristic inventory plan."""

    policy_name: str
    placement_rows: list[PlacementRow]
    replenishment_rows: list[ReplenishmentRow]

    def to_table_rows(self) -> dict[str, list[dict[str, Any]]]:
        """Return stable row dictionaries for output tables."""
        return {
            "placement": [asdict(row) for row in self.placement_rows],
            "replenishment": [asdict(row) for row in self.replenishment_rows],
        }


def write_policy_tables(plan: PolicyPlan, output_dir: str | Path) -> list[Path]:
    """Write placement and replenishment tables as CSV files."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    rows_by_table = plan.to_table_rows()
    written: list[Path] = []
    for table_name in ("placement", "replenishment"):
        path = target / f"{table_name}.csv"
        _write_csv(path, rows_by_table[table_name])
        written.append(path)
    return written


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty policy table: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
