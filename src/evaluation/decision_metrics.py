from __future__ import annotations

import pandas as pd

from src.inventory.cost_model import summarize_inventory_trace


def inventory_decision_metrics(daily_trace: pd.DataFrame) -> dict[str, float]:
    """Return downstream inventory decision metrics for a daily simulation trace."""
    return summarize_inventory_trace(daily_trace)
