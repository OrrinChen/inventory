from __future__ import annotations

import numpy as np
import pandas as pd

PRICE_KEY_COLUMNS = ["store_id", "item_id", "wm_yr_wk"]


def attach_price_features(demand: pd.DataFrame, prices: pd.DataFrame | None) -> pd.DataFrame:
    """Attach current and lagged price features without backfilling from the future."""
    output = demand.copy()

    if prices is None:
        output["sell_price"] = np.nan
    else:
        missing = set(PRICE_KEY_COLUMNS + ["sell_price"]) - set(prices.columns)
        if missing:
            raise ValueError(f"prices is missing required columns: {sorted(missing)}")
        output = output.merge(
            prices[PRICE_KEY_COLUMNS + ["sell_price"]],
            on=PRICE_KEY_COLUMNS,
            how="left",
            validate="many_to_one",
        )

    output = output.sort_values(["id", "date"]).reset_index(drop=True)
    output["sell_price_available"] = output["sell_price"].notna().astype(object)
    output["sell_price_lag_1"] = output.groupby("id", sort=False)["sell_price"].shift(1)
    output["sell_price_lag_7"] = output.groupby("id", sort=False)["sell_price"].shift(7)
    output["sell_price_rolling_mean_7"] = output.groupby("id", sort=False)["sell_price"].transform(
        lambda values: values.shift(1).rolling(window=7, min_periods=1).mean()
    )

    return output
