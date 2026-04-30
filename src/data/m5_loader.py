from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from src.data.calendar_features import calendar_day_columns, prepare_calendar_features
from src.data.hierarchy import DataSubsetConfig, aggregate_demand, filter_sales_subset
from src.data.price_features import attach_price_features

__all__ = [
    "DataSubsetConfig",
    "M5DataPaths",
    "M5Frames",
    "add_intermittent_demand_features",
    "aggregate_demand",
    "build_item_store_demand",
    "data_paths_from_config",
    "load_m5_frames",
    "load_subset_config",
    "subset_from_config",
]


@dataclass(frozen=True)
class M5DataPaths:
    """Filesystem locations for M5 CSV files."""

    data_dir: Path
    sales_file: str = "sales_train_validation.csv"
    calendar_file: str = "calendar.csv"
    prices_file: str = "sell_prices.csv"

    @property
    def sales_path(self) -> Path:
        return self.data_dir / self.sales_file

    @property
    def calendar_path(self) -> Path:
        return self.data_dir / self.calendar_file

    @property
    def prices_path(self) -> Path:
        return self.data_dir / self.prices_file


@dataclass(frozen=True)
class M5Frames:
    """Loaded M5 source frames."""

    sales: pd.DataFrame
    calendar: pd.DataFrame
    prices: pd.DataFrame


def load_subset_config(path: Path) -> Mapping[str, Any]:
    """Load a YAML subset config without applying it."""
    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if not isinstance(config, Mapping):
        raise ValueError(f"subset config must be a mapping: {path}")
    return config


def data_paths_from_config(config: Mapping[str, Any]) -> M5DataPaths:
    """Build M5 paths from the `dataset` section of a config mapping."""
    dataset = config.get("dataset", {})
    if not isinstance(dataset, Mapping):
        raise ValueError("dataset config must be a mapping")

    return M5DataPaths(
        data_dir=Path(str(dataset.get("data_dir", "data/raw/m5"))),
        sales_file=str(dataset.get("sales_file", "sales_train_validation.csv")),
        calendar_file=str(dataset.get("calendar_file", "calendar.csv")),
        prices_file=str(dataset.get("prices_file", "sell_prices.csv")),
    )


def subset_from_config(config: Mapping[str, Any]) -> DataSubsetConfig:
    """Build a deterministic subset config from the `subset` section."""
    subset = config.get("subset", {})
    if not isinstance(subset, Mapping):
        raise ValueError("subset config must be a mapping")

    return DataSubsetConfig(
        items=_optional_sequence(subset.get("items")),
        departments=_optional_sequence(subset.get("departments")),
        categories=_optional_sequence(subset.get("categories")),
        stores=_optional_sequence(subset.get("stores")),
        states=_optional_sequence(subset.get("states")),
        max_items=_optional_int(subset.get("max_items")),
    )


def load_m5_frames(paths: M5DataPaths) -> M5Frames:
    """Load M5 sales, calendar, and prices CSVs."""
    expected_paths = [paths.sales_path, paths.calendar_path, paths.prices_path]
    missing_paths = [path for path in expected_paths if not path.exists()]
    if missing_paths:
        formatted = ", ".join(str(path) for path in missing_paths)
        raise FileNotFoundError(f"missing M5 CSV files: {formatted}")

    sales = pd.read_csv(paths.sales_path)
    calendar = pd.read_csv(paths.calendar_path, parse_dates=["date"])
    prices = pd.read_csv(paths.prices_path)

    return M5Frames(sales=sales, calendar=calendar, prices=prices)


def build_item_store_demand(
    sales: pd.DataFrame,
    calendar: pd.DataFrame,
    prices: pd.DataFrame | None = None,
    subset: DataSubsetConfig | None = None,
    intermittent_lookback_days: int = 28,
) -> pd.DataFrame:
    """Build a leakage-safe item-store daily demand table from M5 wide sales data."""
    selected_sales = filter_sales_subset(sales, subset)
    demand_columns = calendar_day_columns(selected_sales.columns)
    if not demand_columns:
        raise ValueError("sales has no M5 day columns like d_1, d_2, ...")

    id_columns = [column for column in selected_sales.columns if column not in demand_columns]
    long = selected_sales.melt(
        id_vars=id_columns,
        value_vars=demand_columns,
        var_name="d",
        value_name="demand",
    )
    long["demand"] = pd.to_numeric(long["demand"], errors="raise")

    calendar_features = prepare_calendar_features(calendar)
    missing_days = set(long["d"].unique()) - set(calendar_features["d"])
    if missing_days:
        raise ValueError(f"calendar is missing demand days: {sorted(missing_days)[:5]}")

    demand = long.merge(calendar_features, on="d", how="left", validate="many_to_one")
    demand = attach_price_features(demand, prices)
    demand = add_intermittent_demand_features(demand, lookback_days=intermittent_lookback_days)

    sort_columns = ["id", "date"] if "id" in demand.columns else ["item_id", "store_id", "date"]
    return demand.sort_values(sort_columns).reset_index(drop=True)


def add_intermittent_demand_features(demand: pd.DataFrame, lookback_days: int) -> pd.DataFrame:
    """Add demand sparsity features that only use prior observed demand."""
    if lookback_days <= 0:
        raise ValueError("lookback_days must be positive")

    output = demand.sort_values(["id", "date"]).reset_index(drop=True).copy()
    zero_indicator = output["demand"].eq(0).astype(float)
    rate_column = f"zero_demand_rate_lag_{lookback_days}"
    flag_column = f"is_intermittent_lag_{lookback_days}"
    output[rate_column] = zero_indicator.groupby(output["id"], sort=False).transform(
        lambda values: values.shift(1).rolling(lookback_days, min_periods=1).mean()
    )
    output[rate_column] = output[rate_column].fillna(0.0)
    output[flag_column] = (output[rate_column] >= 0.5).astype(object)
    return output


def _optional_sequence(value: Any) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value]


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Load M5 data and build an item-store demand table."
    )
    parser.add_argument("--config", type=Path, default=Path("configs/data_subset.yaml"))
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--preview-rows", type=int, default=5)
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    config = load_subset_config(args.config) if args.config.exists() else {}
    paths = data_paths_from_config(config)
    if args.data_dir is not None:
        paths = M5DataPaths(
            data_dir=args.data_dir,
            sales_file=paths.sales_file,
            calendar_file=paths.calendar_file,
            prices_file=paths.prices_file,
        )

    frames = load_m5_frames(paths)
    demand = build_item_store_demand(
        frames.sales,
        frames.calendar,
        frames.prices,
        subset=subset_from_config(config),
    )
    print(demand.head(args.preview_rows).to_string(index=False))


if __name__ == "__main__":
    main()
