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
    assert (tmp_path / "artifacts" / "plots" / "rmse_rank_vs_inventory_cost_rank.png").exists()
    assert (tmp_path / "artifacts" / "plots" / "rank_disagreement_by_lead_time.png").exists()
    assert (tmp_path / "artifacts" / "plots" / "cost_regret_by_uncertainty_source.png").exists()
    assert (tmp_path / "artifacts" / "plots" / "stockout_cost_vs_fill_rate.png").exists()
    assert (tmp_path / "reports" / "final_report.md").exists()
    assert (tmp_path / "reports" / "bootstrap_stability_report.md").exists()
    assert any((tmp_path / "artifacts" / "report_tables").glob("*.csv"))

    manifest = json.loads(package.manifest_path.read_text(encoding="utf-8"))

    assert manifest["project"] == "Decision-Focused Inventory Optimization under Uncertainty"
    assert manifest["thesis"] == "forecast accuracy != decision quality"
    assert "simulated scenario outcomes" in manifest["inventory_cost_statement"]
    formal_grid = manifest["phase8_evidence_status"]["formal_full_grid"]
    assert formal_grid["max_items"] in {100, 250, 500}
    assert Path(formal_grid["artifact"]).exists()
    assert (
        manifest["phase8_evidence_status"]["formal_table_policy"]
        == "Smoke-grid evidence is excluded from formal decision-regret and plot refreshes "
        "unless a caller explicitly requests a smoke-grid analysis."
    )
    assert len(manifest["reports"]) == 11
    assert {report["name"] for report in manifest["reports"]} == {
        "final_report",
        "m5_scale_stability",
        "lightgbm_decision",
        "decision_regret",
        "rolling_decision_regret",
        "phase8_runtime",
        "constrained_replenishment",
        "backorder_vs_lost_sales",
        "calendar_regime_stress",
        "bootstrap_stability",
        "rolling_horizon",
    }
    assert all(report["reproduction_command"] for report in manifest["reports"])
    assert all(report["limitations"] for report in manifest["reports"])
    assert all(Path(report["path"]).exists() for report in manifest["reports"])
    assert len(manifest["plot_artifacts"]) >= 5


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
    assert any(
        "rolling_decision_regret__rolling_decision_regret.csv" in path
        for path in report_table_paths
    )
    assert any("phase8_runtime__phase8_runtime_hotspots.csv" in path for path in report_table_paths)
    assert any("rolling_horizon__rolling_horizon_daily.csv" in path for path in report_table_paths)


def test_final_evidence_package_preserves_existing_empirical_reports(tmp_path: Path) -> None:
    config_path = _write_config(tmp_path)
    raw_config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    raw_config["outputs"]["preserve_existing_reports"] = True
    config_path.write_text(yaml.safe_dump(raw_config, sort_keys=False), encoding="utf-8")
    config = load_final_evidence_config(config_path)
    reports = tmp_path / "reports"
    tables = reports / "tables"
    tables.mkdir(parents=True)
    (reports / "lightgbm_decision_report.md").write_text(
        "# Native LightGBM\n\nlocal ignored M5 CSVs\n",
        encoding="utf-8",
    )
    (reports / "decision_regret_report.md").write_text(
        "# Real Evidence Selection Analysis\n\nrefreshed decision-evidence rows\n",
        encoding="utf-8",
    )
    pd_table = "model,total_cost\nnative_lightgbm,1.0\n"
    (tables / "lightgbm_forecast_metrics.csv").write_text(pd_table, encoding="utf-8")
    (tables / "lightgbm_rmse_vs_inventory_cost.csv").write_text(pd_table, encoding="utf-8")
    (tables / "selection_regret.csv").write_text(
        "max_items,lead_time_days,scenario,selected_by_rmse_cost,selected_by_decision_cost\n"
        "20,1,balanced,2.0,1.0\n",
        encoding="utf-8",
    )

    build_final_evidence_package(config)

    assert "local ignored M5 CSVs" in (reports / "lightgbm_decision_report.md").read_text(
        encoding="utf-8"
    )
    assert "refreshed decision-evidence rows" in (reports / "decision_regret_report.md").read_text(
        encoding="utf-8"
    )
