"""Model-size and solve diagnostics."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ModelStats:
    """Optimization model and solve diagnostics."""

    model_name: str
    solver_name: str
    termination_condition: str
    objective_value: float
    runtime_seconds: float
    variable_count: int
    constraint_count: int

    def to_row(self) -> dict[str, Any]:
        """Return a CSV/JSON-friendly row."""
        return asdict(self)


def write_model_stats(stats: ModelStats, output_dir: str | Path) -> Path:
    """Write one-row model stats CSV."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    path = target / "model_stats.csv"
    row = stats.to_row()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    return path
