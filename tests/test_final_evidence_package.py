from __future__ import annotations

import json
from pathlib import Path

import yaml

from src.evaluation.run_all_reports import (
    build_final_evidence_package,
    load_final_evidence_config,
)


def _write_config(tmp_path: Path) -> Path:
    config = {
        "outputs": {
            "report_dir": str(tmp_path / "reports"),
            "artifact_dir": str(tmp_path / "artifacts"),
            "manifest_path": str(tmp_path / "artifacts" / "manifest.json"),
            "run_config_dir": str(tmp_path / "artifacts" / "run_configs"),
            "report_table_dir": str(tmp_path / "artifacts" / "report_tables"),
            "plot_dir": str(tmp_path / "artifacts" / "plots"),
            "preserve_existing_reports": False,
        }
    }
    path = tmp_path / "final_o1.yaml"
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    return path


def test_final_evidence_package_writes_manifest_reports_and_artifact_dirs(tmp_path: Path) -> None:
    config = load_final_evidence_config(_write_config(tmp_path))

    package = build_final_evidence_package(config)

    assert package.manifest_path == tmp_path / "artifacts" / "manifest.json"
    assert package.manifest_path.exists()
    assert (tmp_path / "artifacts" / "run_configs" / "final_o1.yaml").exists()
    assert (tmp_path / "artifacts" / "plots" / "README.md").exists()
    assert (tmp_path / "reports" / "final_report.md").exists()
    assert (tmp_path / "reports" / "bootstrap_stability_report.md").exists()
    assert any((tmp_path / "artifacts" / "report_tables").glob("*.csv"))

    manifest = json.loads(package.manifest_path.read_text(encoding="utf-8"))

    assert manifest["project"] == "Decision-Focused Inventory Optimization under Uncertainty"
    assert manifest["thesis"] == "forecast accuracy != decision quality"
    assert "simulated scenario outcomes" in manifest["inventory_cost_statement"]
    assert len(manifest["reports"]) == 9
    assert {report["name"] for report in manifest["reports"]} == {
        "final_report",
        "m5_scale_stability",
        "lightgbm_decision",
        "decision_regret",
        "constrained_replenishment",
        "backorder_vs_lost_sales",
        "calendar_regime_stress",
        "bootstrap_stability",
        "rolling_horizon",
    }
    assert all(report["reproduction_command"] for report in manifest["reports"])
    assert all(report["limitations"] for report in manifest["reports"])
    assert all(Path(report["path"]).exists() for report in manifest["reports"])


def test_final_evidence_package_copies_run_configs_and_records_source_tables(
    tmp_path: Path,
) -> None:
    config = load_final_evidence_config(_write_config(tmp_path))

    package = build_final_evidence_package(config)
    manifest = json.loads(package.manifest_path.read_text(encoding="utf-8"))

    copied_config_names = {Path(path).name for path in manifest["run_configs"]}
    assert {
        "final_o1.yaml",
        "cost_scenarios.yaml",
        "bootstrap_stability.yaml",
    } <= copied_config_names

    report_table_paths = [
        table_path for report in manifest["reports"] for table_path in report["source_tables"]
    ]
    assert report_table_paths
    assert all(Path(path).exists() for path in report_table_paths)
    assert any("final_report__rmse_vs_inventory_cost.csv" in path for path in report_table_paths)
    assert any("rolling_horizon__rolling_horizon_daily.csv" in path for path in report_table_paths)
