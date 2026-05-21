"""Demand scenario sampling and table writing."""

from __future__ import annotations

import csv
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from inventoryflowopt.data.demand_transform import DemandObservation
from inventoryflowopt.data.scenario_split import ScenarioSplit, build_scenario_split


@dataclass(frozen=True)
class ScenarioHeader:
    """Metadata for one sampled historical demand window."""

    set_name: str
    scenario_id: str
    source_start_day: int
    source_end_day: int


@dataclass(frozen=True)
class ScenarioProbability:
    """Scenario probability within the train or OOS set."""

    set_name: str
    scenario_id: str
    probability: float


@dataclass(frozen=True)
class ScenarioDemandRow:
    """One SKU-region-period demand value inside a sampled scenario."""

    set_name: str
    scenario_id: str
    sku_id: str
    region_id: str
    period: int
    source_day: int
    demand: float


@dataclass(frozen=True)
class DemandScenarioBundle:
    """Scenario metadata, probabilities, demand rows, and split information."""

    train_scenarios: list[ScenarioHeader]
    oos_scenarios: list[ScenarioHeader]
    train_probabilities: list[ScenarioProbability]
    oos_probabilities: list[ScenarioProbability]
    demand_rows: list[ScenarioDemandRow]
    split: ScenarioSplit

    def to_table_rows(self) -> dict[str, list[dict[str, Any]]]:
        """Return stable table rows for CSV writing and tests."""
        return {
            "demand_scenarios": [asdict(row) for row in self.demand_rows],
            "scenario_probabilities": [
                asdict(row) for row in [*self.train_probabilities, *self.oos_probabilities]
            ],
            "scenario_split": [asdict(self.split)],
        }


TABLE_ORDER = ("demand_scenarios", "scenario_probabilities", "scenario_split")


def sample_demand_scenarios(
    observations: list[DemandObservation],
    *,
    horizon_days: int,
    train_scenarios: int,
    oos_scenarios: int,
    seed: int,
) -> DemandScenarioBundle:
    """Sample train and OOS historical-window scenarios from SKU-region demand."""
    if train_scenarios <= 0 or oos_scenarios <= 0:
        raise ValueError("train_scenarios and oos_scenarios must be positive")
    split = build_scenario_split(observations, horizon_days=horizon_days)
    rng = random.Random(seed)
    train_starts = _sample_starts(
        rng,
        start_day=split.train_start_day,
        end_day=split.train_end_day - horizon_days + 1,
        count=train_scenarios,
    )
    oos_starts = _sample_starts(
        rng,
        start_day=split.oos_start_day,
        end_day=split.oos_end_day - horizon_days + 1,
        count=oos_scenarios,
    )

    sku_regions = sorted({(row.sku_id, row.region_id) for row in observations})
    demand_lookup = {(row.sku_id, row.region_id, row.day_index): row.demand for row in observations}
    train_headers = _headers("train", train_starts, horizon_days)
    oos_headers = _headers("oos", oos_starts, horizon_days)
    demand_rows = _demand_rows(
        [*train_headers, *oos_headers],
        sku_regions=sku_regions,
        demand_lookup=demand_lookup,
        horizon_days=horizon_days,
    )
    return DemandScenarioBundle(
        train_scenarios=train_headers,
        oos_scenarios=oos_headers,
        train_probabilities=_probabilities(train_headers),
        oos_probabilities=_probabilities(oos_headers),
        demand_rows=demand_rows,
        split=split,
    )


def write_scenario_tables(bundle: DemandScenarioBundle, output_dir: str | Path) -> list[Path]:
    """Write demand scenario tables as CSV files and return paths written."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    rows_by_table = bundle.to_table_rows()
    written: list[Path] = []
    for table_name in TABLE_ORDER:
        path = target / f"{table_name}.csv"
        _write_csv(path, rows_by_table[table_name])
        written.append(path)
    return written


def scenario_summary(bundle: DemandScenarioBundle, output_dir: str | Path) -> dict[str, Any]:
    """Return a stable scenario-sampling summary for CLI output."""
    rows_by_table = bundle.to_table_rows()
    return {
        "output_dir": str(output_dir),
        "tables_written": len(TABLE_ORDER),
        "train_scenarios": len(bundle.train_scenarios),
        "oos_scenarios": len(bundle.oos_scenarios),
        "demand_rows": len(bundle.demand_rows),
        "split": asdict(bundle.split),
        "row_counts": {table_name: len(rows) for table_name, rows in rows_by_table.items()},
    }


def _sample_starts(
    rng: random.Random,
    *,
    start_day: int,
    end_day: int,
    count: int,
) -> list[int]:
    if end_day < start_day:
        raise ValueError("not enough source days to sample scenarios")
    candidates = list(range(start_day, end_day + 1))
    return [rng.choice(candidates) for _ in range(count)]


def _headers(
    set_name: str,
    starts: list[int],
    horizon_days: int,
) -> list[ScenarioHeader]:
    return [
        ScenarioHeader(
            set_name=set_name,
            scenario_id=f"{set_name}_{index + 1:03d}",
            source_start_day=start_day,
            source_end_day=start_day + horizon_days - 1,
        )
        for index, start_day in enumerate(starts)
    ]


def _probabilities(headers: list[ScenarioHeader]) -> list[ScenarioProbability]:
    probability = 1.0 / len(headers)
    rows = [
        ScenarioProbability(
            set_name=header.set_name,
            scenario_id=header.scenario_id,
            probability=probability,
        )
        for header in headers
    ]
    residual = 1.0 - sum(row.probability for row in rows[:-1])
    return [*rows[:-1], ScenarioProbability(rows[-1].set_name, rows[-1].scenario_id, residual)]


def _demand_rows(
    headers: list[ScenarioHeader],
    *,
    sku_regions: list[tuple[str, str]],
    demand_lookup: dict[tuple[str, str, int], float],
    horizon_days: int,
) -> list[ScenarioDemandRow]:
    rows: list[ScenarioDemandRow] = []
    for header in headers:
        for period in range(1, horizon_days + 1):
            source_day = header.source_start_day + period - 1
            for sku_id, region_id in sku_regions:
                demand = demand_lookup.get((sku_id, region_id, source_day), 0.0)
                rows.append(
                    ScenarioDemandRow(
                        set_name=header.set_name,
                        scenario_id=header.scenario_id,
                        sku_id=sku_id,
                        region_id=region_id,
                        period=period,
                        source_day=source_day,
                        demand=round(demand, 4),
                    )
                )
    return rows


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty table: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
