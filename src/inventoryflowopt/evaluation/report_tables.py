"""Report table builders."""

from __future__ import annotations

import csv
from pathlib import Path

from inventoryflowopt.evaluation.saa_benchmark import SaaBenchmarkRow, SaaBenchmarkSummaryRow


def write_saa_benchmark_table(
    rows: list[SaaBenchmarkRow],
    output_dir: str | Path,
    *,
    filename: str = "saa_benchmark.csv",
) -> Path:
    """Write same-budget SAA benchmark rows."""
    return _write_rows(rows, output_dir, filename=filename)


def write_saa_benchmark_summary_table(
    rows: list[SaaBenchmarkSummaryRow],
    output_dir: str | Path,
    *,
    filename: str = "saa_benchmark_summary.csv",
) -> Path:
    """Write aggregated same-budget SAA benchmark rows."""
    return _write_rows(rows, output_dir, filename=filename)


def _write_rows(
    rows: list[SaaBenchmarkRow] | list[SaaBenchmarkSummaryRow],
    output_dir: str | Path,
    *,
    filename: str,
) -> Path:
    if not rows:
        raise ValueError(f"cannot write empty report table: {filename}")
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    path = target / filename
    table_rows = [row.to_row() for row in rows]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table_rows[0]))
        writer.writeheader()
        writer.writerows(table_rows)
    return path
