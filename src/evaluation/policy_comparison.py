from __future__ import annotations

import pandas as pd


def rank_policies(
    summary: pd.DataFrame,
    group_columns: list[str] | None = None,
    metric: str = "total_cost",
) -> pd.DataFrame:
    """Add a within-scenario policy rank for a lower-is-better metric."""
    if metric not in summary.columns:
        raise ValueError(f"summary is missing metric column: {metric}")

    group_columns = group_columns or ["scenario"]
    missing = set(group_columns) - set(summary.columns)
    if missing:
        raise ValueError(f"summary is missing group columns: {sorted(missing)}")

    ranked = summary.copy()
    ranked[f"{metric}_rank"] = ranked.groupby(group_columns)[metric].rank(
        method="dense",
        ascending=True,
    )
    return ranked
