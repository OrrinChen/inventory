"""Report table builders."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Protocol

from inventoryflowopt.evaluation.saa_benchmark import SaaBenchmarkRow, SaaBenchmarkSummaryRow
from inventoryflowopt.evaluation.sparse_activation_ablation import (
    SparseActivationAblationRow,
    SparseActivationSummaryRow,
)


class ReportRow(Protocol):
    """CSV-serializable report row."""

    def to_row(self) -> dict:
        """Return a CSV/JSON-friendly row."""
        ...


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


def write_sparse_activation_ablation_table(
    rows: list[SparseActivationAblationRow],
    output_dir: str | Path,
    *,
    filename: str = "sparse_activation_ablation.csv",
) -> Path:
    """Write dense-vs-sparse activation raw rows."""
    return _write_rows(rows, output_dir, filename=filename)


def write_sparse_activation_summary_table(
    rows: list[SparseActivationSummaryRow],
    output_dir: str | Path,
    *,
    filename: str = "sparse_activation_summary.csv",
) -> Path:
    """Write dense-vs-sparse activation summary rows."""
    return _write_rows(rows, output_dir, filename=filename)


def _write_rows(
    rows: list[ReportRow],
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
        writer = csv.DictWriter(handle, fieldnames=list(table_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table_rows)
    return path
