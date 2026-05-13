"""Report table builders."""

from __future__ import annotations

import csv
from pathlib import Path

from inventoryflowopt.evaluation.saa_benchmark import SaaBenchmarkRow


def write_saa_benchmark_table(
    rows: list[SaaBenchmarkRow],
    output_dir: str | Path,
    *,
    filename: str = "saa_benchmark.csv",
) -> Path:
    """Write same-budget SAA benchmark rows."""
    if not rows:
        raise ValueError("cannot write empty SAA benchmark table")
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    path = target / filename
    table_rows = [row.to_row() for row in rows]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table_rows[0]))
        writer.writeheader()
        writer.writerows(table_rows)
    return path
