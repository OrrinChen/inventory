"""Configuration loading for InventoryFlowOpt."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class ExperimentConfig:
    """Top-level experiment metadata."""

    name: str
    seed: int


@dataclass(frozen=True)
class NetworkConfig:
    """Synthetic fulfillment network size."""

    num_skus: int
    num_fcs: int
    num_warehouses: int
    num_regions: int
    horizon_days: int


@dataclass(frozen=True)
class ScenarioConfig:
    """Scenario sampling controls."""

    train_scenarios: int
    oos_scenarios: int
    scenario_budget: int


@dataclass(frozen=True)
class StressConfig:
    """Synthetic stress knobs."""

    capacity_tightness: float
    sla_tightness: float
    demand_scale: float
    stockout_penalty_scale: float
    long_tail_sku_ratio: float
    regional_skew: float


@dataclass(frozen=True)
class SolverConfig:
    """Solver defaults for later optimization phases."""

    default: str
    time_limit_seconds: int


@dataclass(frozen=True)
class OutputConfig:
    """Output directories."""

    generated_dir: Path
    report_dir: Path


@dataclass(frozen=True)
class InventoryFlowOptConfig:
    """Fully parsed InventoryFlowOpt config."""

    experiment: ExperimentConfig
    network: NetworkConfig
    scenarios: ScenarioConfig
    stress: StressConfig
    solver: SolverConfig
    outputs: OutputConfig


def load_config(path: str | Path) -> InventoryFlowOptConfig:
    """Load and validate an InventoryFlowOpt YAML config."""
    config_path = Path(path)
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"config must be a mapping: {config_path}")
    return InventoryFlowOptConfig(
        experiment=_experiment_config(_required_mapping(raw, "experiment")),
        network=_network_config(_required_mapping(raw, "network")),
        scenarios=_scenario_config(_required_mapping(raw, "scenarios")),
        stress=_stress_config(_required_mapping(raw, "stress")),
        solver=_solver_config(_required_mapping(raw, "solver")),
        outputs=_output_config(_required_mapping(raw, "outputs")),
    )


def config_summary(config: InventoryFlowOptConfig) -> dict[str, Any]:
    """Return a stable summary for CLI output and tests."""
    return {
        "experiment": config.experiment.name,
        "seed": config.experiment.seed,
        "network": {
            "skus": config.network.num_skus,
            "fcs": config.network.num_fcs,
            "warehouses": config.network.num_warehouses,
            "regions": config.network.num_regions,
            "horizon_days": config.network.horizon_days,
        },
        "scenarios": {
            "train": config.scenarios.train_scenarios,
            "oos": config.scenarios.oos_scenarios,
            "budget": config.scenarios.scenario_budget,
        },
        "solver": config.solver.default,
        "outputs": {
            "generated_dir": str(config.outputs.generated_dir),
            "report_dir": str(config.outputs.report_dir),
        },
    }


def _required_mapping(raw: dict[str, Any], key: str) -> dict[str, Any]:
    value = raw.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"missing config section: {key}")
    return value


def _experiment_config(raw: dict[str, Any]) -> ExperimentConfig:
    return ExperimentConfig(name=str(raw["name"]), seed=_positive_int(raw, "seed", allow_zero=True))


def _network_config(raw: dict[str, Any]) -> NetworkConfig:
    return NetworkConfig(
        num_skus=_positive_int(raw, "num_skus"),
        num_fcs=_positive_int(raw, "num_fcs"),
        num_warehouses=_positive_int(raw, "num_warehouses"),
        num_regions=_positive_int(raw, "num_regions"),
        horizon_days=_positive_int(raw, "horizon_days"),
    )


def _scenario_config(raw: dict[str, Any]) -> ScenarioConfig:
    return ScenarioConfig(
        train_scenarios=_positive_int(raw, "train_scenarios"),
        oos_scenarios=_positive_int(raw, "oos_scenarios"),
        scenario_budget=_positive_int(raw, "scenario_budget"),
    )


def _stress_config(raw: dict[str, Any]) -> StressConfig:
    return StressConfig(
        capacity_tightness=_nonnegative_float(raw, "capacity_tightness"),
        sla_tightness=_nonnegative_float(raw, "sla_tightness"),
        demand_scale=_nonnegative_float(raw, "demand_scale"),
        stockout_penalty_scale=_nonnegative_float(raw, "stockout_penalty_scale"),
        long_tail_sku_ratio=_bounded_float(raw, "long_tail_sku_ratio"),
        regional_skew=_bounded_float(raw, "regional_skew"),
    )


def _solver_config(raw: dict[str, Any]) -> SolverConfig:
    return SolverConfig(
        default=str(raw["default"]),
        time_limit_seconds=_positive_int(raw, "time_limit_seconds"),
    )


def _output_config(raw: dict[str, Any]) -> OutputConfig:
    return OutputConfig(
        generated_dir=Path(str(raw["generated_dir"])),
        report_dir=Path(str(raw["report_dir"])),
    )


def _positive_int(raw: dict[str, Any], key: str, *, allow_zero: bool = False) -> int:
    value = int(raw[key])
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"{key} must be positive")
    return value


def _nonnegative_float(raw: dict[str, Any], key: str) -> float:
    value = float(raw[key])
    if value < 0:
        raise ValueError(f"{key} must be nonnegative")
    return value


def _bounded_float(raw: dict[str, Any], key: str) -> float:
    value = _nonnegative_float(raw, key)
    if value > 1:
        raise ValueError(f"{key} must be between 0 and 1")
    return value
