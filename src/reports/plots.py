from __future__ import annotations

import pandas as pd


def prepare_xy_table(
    frame: pd.DataFrame,
    x: str,
    y: str,
    label: str | None = None,
) -> pd.DataFrame:
    """Return a minimal plot-ready x/y table without depending on plotting libraries."""
    required = {x, y}
    if label is not None:
        required.add(label)
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"frame is missing plot columns: {sorted(missing)}")

    columns = [x, y] + ([label] if label is not None else [])
    return frame[columns].copy()
