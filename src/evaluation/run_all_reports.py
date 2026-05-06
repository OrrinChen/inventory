from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from src.evaluation.bootstrap_stability import build_demo_bootstrap_stability_artifact
from src.evaluation.decision_regret import build_demo_decision_regret_artifact
from src.evaluation.lightgbm_decision import (
    _structural_smoke_model_factory,
    build_demo_lightgbm_decision_artifact,
)
from src.evaluation.phase8_runtime import (
    build_phase8_runtime_hotspots,
    render_phase8_runtime_report,
)
from src.evaluation.regime_stress import build_demo_regime_stress_artifact
from src.evaluation.rolling_decision_regret import (
    build_demo_rolling_decision_regret_artifact,
)
from src.evaluation.rolling_horizon import build_demo_rolling_horizon_artifact
from src.evaluation.scale_stability import build_demo_scale_stability_artifact
from src.inventory.backorder_simulator import build_demo_backorder_artifact
from src.optimization.replenishment_optimizer import build_demo_constrained_replenishment_artifact
from src.reports.plots import build_final_plot_artifacts
from src.reports.report_builder import ReportArtifact, build_demo_report


@dataclass(frozen=True)
class FinalEvidenceConfig:
    """Filesystem configuration for the Phase 15 final evidence package."""

    config_path: Path = Path("configs/final_o1.yaml")
    report_dir: Path = Path("reports")
    artifact_dir: Path = Path("artifacts")
    manifest_path: Path = Path("artifacts/manifest.json")
    run_config_dir: Path = Path("artifacts/run_configs")
    report_table_dir: Path = Path("artifacts/report_tables")
    plot_dir: Path = Path("artifacts/plots")
    preserve_existing_reports: bool = True


@dataclass(frozen=True)
class FinalEvidencePackage:
    """Materialized final evidence package and manifest path."""

    manifest_path: Path
    manifest: dict[str, Any]


@dataclass(frozen=True)
class ReportSpec:
    """One final evidence report specification."""

    name: str
    output_name: str
    reproduction_command: str
    limitations: tuple[str, ...]
    mode: str


def load_final_evidence_config(path: Path = Path("configs/final_o1.yaml")) -> FinalEvidenceConfig:
    """Load the Phase 15 final evidence package config."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    outputs = (raw or {}).get("outputs", {})
    return FinalEvidenceConfig(
        config_path=path,
        report_dir=Path(outputs.get("report_dir", "reports")),
        artifact_dir=Path(outputs.get("artifact_dir", "artifacts")),
        manifest_path=Path(outputs.get("manifest_path", "artifacts/manifest.json")),
        run_config_dir=Path(outputs.get("run_config_dir", "artifacts/run_configs")),
        report_table_dir=Path(outputs.get("report_table_dir", "artifacts/report_tables")),
        plot_dir=Path(outputs.get("plot_dir", "artifacts/plots")),
        preserve_existing_reports=bool(outputs.get("preserve_existing_reports", True)),
    )


def build_final_evidence_package(
    config: FinalEvidenceConfig | None = None,
) -> FinalEvidencePackage:
    """Generate reports, source tables, copied configs, and the Phase 15 manifest."""
    config = config or load_final_evidence_config()
    _prepare_output_dirs(config)

    report_entries = []
    for spec in _report_specs():
        artifact = _build_report_artifact(spec, config)
        report_path = config.report_dir / spec.output_name
        source_tables = _write_report_and_tables(
            artifact=artifact,
            report_path=report_path,
            report_name=spec.name,
            report_table_dir=config.report_table_dir,
        )
        report_entries.append(
            {
                "name": spec.name,
                "path": str(report_path),
                "mode": spec.mode,
                "reproduction_command": spec.reproduction_command,
                "source_tables": [str(path) for path in source_tables],
                "limitations": list(spec.limitations),
            }
        )

    run_configs = _copy_run_configs(config)
    plot_artifacts = _build_plot_artifacts(config)
    manifest = _build_manifest(
        report_entries=report_entries,
        run_configs=run_configs,
        plot_artifacts=plot_artifacts,
    )
    config.manifest_path.parent.mkdir(parents=True, exist_ok=True)
    config.manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return FinalEvidencePackage(manifest_path=config.manifest_path, manifest=manifest)


def _prepare_output_dirs(config: FinalEvidenceConfig) -> None:
    config.report_dir.mkdir(parents=True, exist_ok=True)
    config.artifact_dir.mkdir(parents=True, exist_ok=True)
    config.run_config_dir.mkdir(parents=True, exist_ok=True)
    config.report_table_dir.mkdir(parents=True, exist_ok=True)
    config.plot_dir.mkdir(parents=True, exist_ok=True)


def _report_specs() -> tuple[ReportSpec, ...]:
    return (
        ReportSpec(
            name="final_report",
            output_name="final_report.md",
            mode="synthetic_demo",
            reproduction_command=(
                "python3 -m src.reports.report_builder --demo --output reports/final_report.md"
            ),
            limitations=(
                "Synthetic no-data report path; use local M5 commands for empirical refresh.",
                "Inventory costs are simulated scenario outcomes.",
            ),
        ),
        ReportSpec(
            name="m5_scale_stability",
            output_name="m5_scale_stability_report.md",
            mode="chunked_expanded_foods_500_full_grid_with_250_smoke_probe",
            reproduction_command=(
                "python3 -m src.evaluation.scale_stability --from-merged-chunks "
                "--max-items 500 --department FOODS_1 --department FOODS_2 "
                "--department FOODS_3 "
                "--report-output reports/m5_scale_stability_report.md --table-dir reports/tables"
            ),
            limitations=(
                "Formal full-grid evidence is currently the completed chunked 500-item "
                "expanded-FOODS local-M5 run.",
                "The 500-item run uses FOODS_1/FOODS_2/FOODS_3 within FOODS for "
                "CA_1/CA_2/CA_3 because the historical FOODS_1-only scope cannot supply "
                "500 unique items.",
                "The 500-item artifact is chunked simulated-cost evidence, not a monolithic "
                "full-M5 or true Walmart inventory-cost run.",
                "The earlier 250-item smoke-grid probe is superseded by full-grid evidence "
                "and remains excluded from formal decision-regret and plot refreshes by "
                "default.",
            ),
        ),
        ReportSpec(
            name="lightgbm_decision",
            output_name="lightgbm_decision_report.md",
            mode="native_local_m5_or_structural_smoke",
            reproduction_command=(
                "python3 -m src.evaluation.lightgbm_decision --real-m5 --max-items 20 "
                "--lead-time-days 3 --output reports/lightgbm_decision_report.md "
                "--table-dir reports/tables"
            ),
            limitations=(
                "Native local-M5 report requires lightgbm, scikit-learn, and libomp on macOS.",
                "Not an M5 leaderboard result.",
            ),
        ),
        ReportSpec(
            name="decision_regret",
            output_name="decision_regret_report.md",
            mode="real_evidence_selection_analysis_or_synthetic_demo",
            reproduction_command=(
                "python3 -m src.evaluation.decision_regret "
                "--from-scale-table reports/tables/m5_scale_stability.csv "
                "--report-output reports/decision_regret_report.md "
                "--table-output reports/tables/selection_regret.csv"
            ),
            limitations=(
                "Real-evidence mode is a selection analysis over refreshed decision-evidence rows "
                "when no separate validation/test split exists.",
                "Oracle comparisons are retrospective upper bounds, not deployable selectors.",
            ),
        ),
        ReportSpec(
            name="rolling_decision_regret",
            output_name="rolling_decision_regret_report.md",
            mode="local_m5_rolling_validation_test_or_synthetic_demo",
            reproduction_command=(
                "python3 -m src.evaluation.rolling_decision_regret --real-m5 "
                "--max-items 20 --lead-time-days 1 "
                "--report-output reports/rolling_decision_regret_report.md "
                "--table-output reports/tables/rolling_decision_regret.csv"
            ),
            limitations=(
                "Committed artifact is a local 20-item M5 rolling validation/test run when "
                "ignored M5 CSVs are available; the synthetic demo path validates CI without raw "
                "data.",
                "Oracle comparisons are retrospective test-window benchmarks, not deployable "
                "selectors.",
            ),
        ),
        ReportSpec(
            name="phase8_runtime",
            output_name="phase8_runtime_report.md",
            mode="phase8c_8d_runtime_hotspots_or_static_demo",
            reproduction_command=(
                "python3 -m src.evaluation.phase8_runtime "
                "--report-output reports/phase8_runtime_report.md "
                "--hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark"
            ),
            limitations=(
                "Hotspot report depends on available Phase 8 profile artifacts.",
                "Benchmark rows are small-fixture runtime checks, not full-M5 runtime proof.",
                "250-item smoke-grid runtime is a bounded scaling probe, not 250-item "
                "full-grid evidence.",
            ),
        ),
        ReportSpec(
            name="constrained_replenishment",
            output_name="constrained_replenishment_report.md",
            mode="synthetic_demo",
            reproduction_command=(
                "python3 -m src.optimization.replenishment_optimizer --demo "
                "--report-output reports/constrained_replenishment_report.md "
                "--table-output reports/tables/constrained_replenishment.csv"
            ),
            limitations=(
                "Synthetic no-data artifact validates allocation mechanics.",
                "The optimizer is a transparent marginal-benefit allocator, not a full MILP.",
            ),
        ),
        ReportSpec(
            name="backorder_vs_lost_sales",
            output_name="backorder_vs_lost_sales_report.md",
            mode="synthetic_demo",
            reproduction_command=(
                "python3 -m src.inventory.backorder_simulator --demo "
                "--report-output reports/backorder_vs_lost_sales_report.md "
                "--table-output reports/tables/backorder_vs_lost_sales.csv"
            ),
            limitations=(
                "Synthetic no-data artifact validates fulfillment-mode mechanics.",
                "Backorders are aggregate FIFO delayed demand, not customer-level records.",
            ),
        ),
        ReportSpec(
            name="calendar_regime_stress",
            output_name="calendar_regime_stress_report.md",
            mode="synthetic_demo",
            reproduction_command=(
                "python3 -m src.evaluation.regime_stress --demo "
                "--report-output reports/calendar_regime_stress_report.md "
                "--table-output reports/tables/calendar_regime_stress.csv"
            ),
            limitations=(
                "Synthetic no-data artifact validates regime-stress mechanics.",
                "Regime slices are historical evaluation windows, not causal effect estimates.",
            ),
        ),
        ReportSpec(
            name="bootstrap_stability",
            output_name="bootstrap_stability_report.md",
            mode="synthetic_demo",
            reproduction_command=(
                "python3 -m src.evaluation.bootstrap_stability --demo "
                "--report-output reports/bootstrap_stability_report.md "
                "--summary-output reports/tables/bootstrap_summary.csv "
                "--runs-output reports/tables/bootstrap_runs.csv"
            ),
            limitations=(
                "Synthetic no-data artifact validates robustness mechanics.",
                "Intervals are repeated-sample stability summaries, not causal intervals.",
            ),
        ),
        ReportSpec(
            name="rolling_horizon",
            output_name="rolling_horizon_report.md",
            mode="synthetic_demo",
            reproduction_command=(
                "python3 -m src.evaluation.rolling_horizon --demo "
                "--report-output reports/rolling_horizon_report.md "
                "--table-output reports/tables/rolling_horizon.csv"
            ),
            limitations=(
                "Synthetic no-data artifact validates online rolling-horizon mechanics.",
                "Forecast refresh uses a transparent moving-average baseline.",
            ),
        ),
    )


def _build_report_artifact(spec: ReportSpec, config: FinalEvidenceConfig) -> ReportArtifact:
    if (
        spec.name == "m5_scale_stability"
        and config.preserve_existing_reports
        and (config.report_dir / spec.output_name).exists()
    ):
        return _existing_scale_stability_artifact(config.report_dir / spec.output_name)
    if (
        spec.name == "lightgbm_decision"
        and config.preserve_existing_reports
        and (config.report_dir / spec.output_name).exists()
    ):
        existing = _existing_lightgbm_artifact(config.report_dir / spec.output_name)
        if existing is not None:
            return existing
    if (
        spec.name == "decision_regret"
        and config.preserve_existing_reports
        and (config.report_dir / spec.output_name).exists()
    ):
        existing = _existing_single_table_artifact(
            report_path=config.report_dir / spec.output_name,
            table_name="selection_regret",
            table_path=config.report_dir / "tables" / "selection_regret.csv",
        )
        if existing is not None:
            return existing
    if (
        spec.name == "phase8_runtime"
        and config.preserve_existing_reports
        and (config.report_dir / spec.output_name).exists()
    ):
        existing = _existing_runtime_artifact(config.report_dir / spec.output_name)
        if existing is not None:
            return existing
    if (
        spec.name == "rolling_decision_regret"
        and config.preserve_existing_reports
        and (config.report_dir / spec.output_name).exists()
    ):
        existing = _existing_single_table_artifact(
            report_path=config.report_dir / spec.output_name,
            table_name="rolling_decision_regret",
            table_path=config.report_dir / "tables" / "rolling_decision_regret.csv",
        )
        if existing is not None:
            return existing
    if spec.name == "final_report":
        return build_demo_report()
    if spec.name == "m5_scale_stability":
        artifact = build_demo_scale_stability_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "lightgbm_decision":
        artifact = build_demo_lightgbm_decision_artifact(
            model_factory=_structural_smoke_model_factory,
        )
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "decision_regret":
        artifact = build_demo_decision_regret_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "rolling_decision_regret":
        artifact = build_demo_rolling_decision_regret_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "phase8_runtime":
        hotspots = build_phase8_runtime_hotspots(
            pd.DataFrame(
                [
                    {
                        "max_items": 100,
                        "chunk_index": 0,
                        "lead_time_days": 1,
                        "cost_scenario": "all",
                        "uncertainty_source": "all",
                        "forecast_model": "all",
                        "policy_name": "all",
                        "stage": "simulate_policy",
                        "elapsed_seconds": 90.0,
                        "row_count": 108,
                        "item_store_series_count": 75,
                    },
                    {
                        "max_items": 100,
                        "chunk_index": 0,
                        "lead_time_days": "all",
                        "cost_scenario": "all",
                        "uncertainty_source": "all",
                        "forecast_model": "all",
                        "policy_name": "all",
                        "stage": "build_forecasts",
                        "elapsed_seconds": 10.0,
                        "row_count": 6300,
                        "item_store_series_count": 75,
                    },
                ]
            )
        )
        benchmark = pd.DataFrame(
            [
                {
                    "benchmark_name": "phase8_summary_only_static_demo",
                    "baseline_runtime_seconds": 2.0,
                    "optimized_runtime_seconds": 1.0,
                    "speedup": 2.0,
                    "notes": "static final-package demo; run phase8_runtime --benchmark locally",
                }
            ]
        )
        return ReportArtifact(
            markdown=render_phase8_runtime_report(hotspots, benchmark),
            tables={
                "phase8_runtime_hotspots": hotspots,
                "phase8_runtime_benchmark": benchmark,
            },
        )
    if spec.name == "constrained_replenishment":
        artifact = build_demo_constrained_replenishment_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "backorder_vs_lost_sales":
        artifact = build_demo_backorder_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "calendar_regime_stress":
        artifact = build_demo_regime_stress_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "bootstrap_stability":
        artifact = build_demo_bootstrap_stability_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    if spec.name == "rolling_horizon":
        artifact = build_demo_rolling_horizon_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    raise ValueError(f"unknown report spec: {spec.name}")


def _existing_scale_stability_artifact(report_path: Path) -> ReportArtifact:
    table_dir = report_path.parent / "tables"
    table_paths = {
        "m5_scale_stability": table_dir / "m5_scale_stability.csv",
        "rank_disagreement_by_lead_time": table_dir / "rank_disagreement_by_lead_time.csv",
        "rank_disagreement_by_cost_scenario": (
            table_dir / "rank_disagreement_by_cost_scenario.csv"
        ),
    }
    tables = {name: pd.read_csv(path) for name, path in table_paths.items() if path.exists()}
    if not tables:
        artifact = build_demo_scale_stability_artifact()
        return ReportArtifact(markdown=artifact.markdown, tables=artifact.tables)
    return ReportArtifact(markdown=report_path.read_text(encoding="utf-8"), tables=tables)


def _existing_lightgbm_artifact(report_path: Path) -> ReportArtifact | None:
    table_dir = report_path.parent / "tables"
    table_paths = {
        "forecast_metrics": table_dir / "lightgbm_forecast_metrics.csv",
        "rmse_vs_inventory_cost": table_dir / "lightgbm_rmse_vs_inventory_cost.csv",
    }
    if not all(path.exists() for path in table_paths.values()):
        return None
    return ReportArtifact(
        markdown=report_path.read_text(encoding="utf-8"),
        tables={name: pd.read_csv(path) for name, path in table_paths.items()},
    )


def _existing_single_table_artifact(
    report_path: Path,
    table_name: str,
    table_path: Path,
) -> ReportArtifact | None:
    if not table_path.exists():
        return None
    return ReportArtifact(
        markdown=report_path.read_text(encoding="utf-8"),
        tables={table_name: pd.read_csv(table_path)},
    )


def _existing_runtime_artifact(report_path: Path) -> ReportArtifact | None:
    table_dir = report_path.parent / "tables"
    table_paths = {
        "phase8_runtime_hotspots": table_dir / "phase8_runtime_hotspots.csv",
        "phase8_runtime_benchmark": table_dir / "phase8_runtime_benchmark.csv",
    }
    existing = {name: pd.read_csv(path) for name, path in table_paths.items() if path.exists()}
    if not existing:
        return None
    return ReportArtifact(markdown=report_path.read_text(encoding="utf-8"), tables=existing)


def _write_report_and_tables(
    artifact: ReportArtifact,
    report_path: Path,
    report_name: str,
    report_table_dir: Path,
) -> list[Path]:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_table_dir.mkdir(parents=True, exist_ok=True)
    report_path.write_text(artifact.markdown, encoding="utf-8")
    source_tables = []
    for table_name, table in artifact.tables.items():
        table_path = report_table_dir / f"{report_name}__{table_name}.csv"
        table.to_csv(table_path, index=False)
        source_tables.append(table_path)
    return source_tables


def _copy_run_configs(config: FinalEvidenceConfig) -> list[str]:
    config_paths = [config.config_path, *_default_config_paths()]
    copied_paths = []
    seen_names = set()
    for source in config_paths:
        if not source.exists() or source.name in seen_names:
            continue
        destination = config.run_config_dir / source.name
        shutil.copyfile(source, destination)
        copied_paths.append(str(destination))
        seen_names.add(source.name)
    return copied_paths


def _default_config_paths() -> tuple[Path, ...]:
    return (
        Path("configs/data_subset.yaml"),
        Path("configs/cost_scenarios.yaml"),
        Path("configs/forecast_models.yaml"),
        Path("configs/inventory_policies.yaml"),
        Path("configs/stress_tests.yaml"),
        Path("configs/lightgbm_forecast.yaml"),
        Path("configs/replenishment_constraints.yaml"),
        Path("configs/fulfillment_modes.yaml"),
        Path("configs/regime_stress.yaml"),
        Path("configs/bootstrap_stability.yaml"),
        Path("configs/rolling_horizon.yaml"),
    )


def _build_plot_artifacts(config: FinalEvidenceConfig) -> list[str]:
    table_path = config.report_table_dir / "m5_scale_stability__m5_scale_stability.csv"
    if not table_path.exists():
        readme = _write_plot_fallback_readme(
            config.plot_dir,
            "Missing m5_scale_stability source table; plot rendering was skipped.",
        )
        return [str(readme)]
    try:
        paths = build_final_plot_artifacts(table_path=table_path, plot_dir=config.plot_dir)
    except ValueError as exc:
        readme = _write_plot_fallback_readme(config.plot_dir, str(exc))
        return [str(readme)]
    return [str(config.plot_dir / "README.md"), *[str(path) for path in paths]]


def _write_plot_fallback_readme(plot_dir: Path, reason: str) -> Path:
    plot_dir.mkdir(parents=True, exist_ok=True)
    readme = plot_dir / "README.md"
    readme.write_text(
        "\n".join(
            [
                "# Plot Artifacts",
                "",
                "PNG chart rendering was skipped.",
                f"Reason: {reason}",
                "The CSV files under `artifacts/report_tables/` remain the plot-ready sources.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return readme


def _build_manifest(
    report_entries: list[dict[str, Any]],
    run_configs: list[str],
    plot_artifacts: list[str],
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "project": "Decision-Focused Inventory Optimization under Uncertainty",
        "project_id": "O1 Inventory",
        "thesis": "forecast accuracy != decision quality",
        "inventory_cost_statement": (
            "All inventory costs in this package are simulated scenario outcomes based on M5 "
            "demand or synthetic no-data fixtures, not true Walmart inventory logs."
        ),
        "evidence_scope_statement": (
            "The current formal Phase 8 evidence is a chunked 500-item expanded-FOODS local-M5 "
            "run over FOODS_1/FOODS_2/FOODS_3 and CA_1/CA_2/CA_3. It is not a monolithic "
            "full-M5 run and not production inventory optimization."
        ),
        "rolling_regret_statement": (
            "Phase 10B rolling validation/test decision regret is a smaller separate local-M5 "
            "artifact; same-surface decision regret is refreshed from the formal Phase 8 "
            "scale-stability table."
        ),
        "reports": report_entries,
        "phase8_evidence_status": _phase8_evidence_status_manifest(),
        "run_configs": run_configs,
        "plot_artifacts": plot_artifacts,
        "validation_commands": [
            "python3 -m pytest -q",
            "python3 -m ruff check .",
            "python3 -m ruff format --check .",
            "git diff --check -- .",
            "git status --short -- data/raw/m5",
        ],
    }


def _phase8_evidence_status_manifest() -> dict[str, Any]:
    """Record the current formal/smoke Phase 8 evidence boundary."""
    full_100 = Path("artifacts/phase8_scale/merged/m5_scale_stability_100.csv")
    smoke_250 = Path("artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv")
    full_250 = Path("artifacts/phase8_scale/merged/m5_scale_stability_250.csv")
    full_500 = Path("artifacts/phase8_scale/merged/m5_scale_stability_500.csv")
    formal_table = Path("reports/tables/m5_scale_stability.csv")
    completed_full_grids = [
        (max_items, artifact)
        for max_items, artifact in ((100, full_100), (250, full_250), (500, full_500))
        if artifact.exists()
    ]
    formal_max_items, formal_artifact = (
        max(completed_full_grids, key=lambda entry: entry[0])
        if completed_full_grids
        else (100, full_100)
    )
    return {
        "formal_full_grid": {
            "max_items": formal_max_items,
            "status": "completed" if formal_artifact.exists() else "not_run",
            "artifact": str(formal_artifact),
            "source_table": str(formal_table),
            "scope": (
                {
                    "categories": ["FOODS"],
                    "departments": ["FOODS_1", "FOODS_2", "FOODS_3"],
                    "stores": ["CA_1", "CA_2", "CA_3"],
                    "scope_note": (
                        "Expanded FOODS scope is required for max_items=500 because the "
                        "historical FOODS_1-only scope has fewer than 500 unique items."
                    ),
                }
                if formal_max_items == 500
                else {
                    "categories": ["FOODS"],
                    "departments": ["FOODS_1"],
                    "stores": ["CA_1", "CA_2", "CA_3"],
                    "scope_note": "Historical bounded FOODS_1 local-M5 subset.",
                }
            ),
            "notes": (
                "Formal decision-regret and plot refreshes use completed full-grid evidence by "
                "default. The evidence is chunked simulated-cost evidence under configurable "
                "lead-time and cost assumptions, not a monolithic full-M5 or true Walmart "
                "inventory-cost run."
            ),
        },
        "bounded_smoke_grid": {
            "max_items": 250,
            "status": "smoke_completed" if smoke_250.exists() else "not_run",
            "artifact": str(smoke_250),
            "full_grid_artifact_exists": full_250.exists(),
            "superseded_by_full_grid": full_250.exists(),
            "notes": (
                "Smoke-grid chunks are stored under separate grid-mode/config-hash paths and "
                "must not be treated as formal 250-item full-grid evidence."
            ),
        },
        "not_run": []
        if full_500.exists()
        else [
            {
                "max_items": 500,
                "status": "not_run",
                "artifact": str(full_500),
            }
        ],
        "formal_table_policy": (
            "Smoke-grid evidence is excluded from formal decision-regret and plot refreshes "
            "unless a caller explicitly requests a smoke-grid analysis."
        ),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build the Phase 15 final evidence package.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/final_o1.yaml"),
        help="Final evidence package YAML config.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    package = build_final_evidence_package(load_final_evidence_config(args.config))
    print(f"wrote {package.manifest_path}")


if __name__ == "__main__":
    main()
