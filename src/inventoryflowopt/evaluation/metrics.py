"""Business metric schema and writers."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class OosMetrics:
    """Out-of-sample policy evaluation metrics."""

    policy_name: str
    oos_scenarios: int
    total_demand: float
    fulfilled_units: float
    shortage_units: float
    fill_rate: float
    holding_cost: float
    stockout_cost: float
    total_cost: float

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


def write_metrics(
    metrics: OosMetrics,
    output_dir: str | Path,
    *,
    filename: str = "oos_metrics.csv",
) -> Path:
    """Write one-row OOS metrics CSV."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    path = target / filename
    row = metrics.to_row()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    return path
