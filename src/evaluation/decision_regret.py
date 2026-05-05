from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class DecisionRegretArtifact:
    """Markdown plus source tables for the Phase 10 decision-regret report."""

    markdown: str
    tables: dict[str, pd.DataFrame]


REAL_EVIDENCE_GROUP_COLUMNS = ("max_items", "lead_time_days", "scenario")
REAL_EVIDENCE_CANDIDATE_COLUMNS = ("model", "policy", "forecast_uncertainty_source")


def build_selection_regret_table(
    validation_table: pd.DataFrame,
    test_table: pd.DataFrame,
    group_columns: Iterable[str] | None = None,
    candidate_columns: Iterable[str] | None = None,
    objective_column: str = "total_cost",
    rmse_column: str = "rmse",
    pinball_column: str = "pinball_loss_q_0.80",
    calibration_column: str = "calibration_error_q_0.80",
    validation_label: str = "validation",
    test_label: str = "test",
) -> pd.DataFrame:
    """Select forecast-policy pairs on validation data and evaluate regret on test data.

    The oracle is intentionally computed on the test table and labelled as a retrospective upper
    bound. It is not a deployable selector; it is the denominator for regret analysis.
    """
    groups = list(group_columns or ["scenario"])
    candidates = list(candidate_columns or ["model", "policy"])
    required_validation = set(groups + candidates) | {
        objective_column,
        rmse_column,
        pinball_column,
        calibration_column,
    }
    required_test = set(groups + candidates) | {objective_column}
    _validate_columns(validation_table, required_validation, "validation_table")
    _validate_columns(test_table, required_test, "test_table")

    validation = validation_table.copy()
    test = test_table.copy()
    records = []
    for group_values, validation_group in validation.groupby(groups, dropna=False, sort=True):
        group_values = _as_tuple(group_values)
        test_group = _matching_group(test, groups, group_values)
        if test_group.empty:
            raise ValueError(f"missing test group for {dict(zip(groups, group_values))}")

        oracle_row = _first_sorted(test_group, [objective_column] + candidates)
        rmse_row = _first_sorted(validation_group, [rmse_column, objective_column] + candidates)
        pinball_row = _first_sorted(
            validation_group,
            [pinball_column, objective_column] + candidates,
        )
        calibration_row = _first_sorted(
            validation_group,
            [calibration_column, objective_column] + candidates,
        )
        decision_row = _first_sorted(validation_group, [objective_column] + candidates)

        rmse_test = _test_row_for_candidate(test_group, rmse_row, candidates)
        pinball_test = _test_row_for_candidate(test_group, pinball_row, candidates)
        calibration_test = _test_row_for_candidate(test_group, calibration_row, candidates)
        decision_test = _test_row_for_candidate(test_group, decision_row, candidates)
        oracle_cost = float(oracle_row[objective_column])
        decision_cost = float(decision_test[objective_column])
        rmse_cost = float(rmse_test[objective_column])

        record: dict[str, object] = dict(zip(groups, group_values))
        record.update(
            {
                "validation_period": validation_label,
                "test_period": test_label,
                "oracle_label": "retrospective_test_oracle_upper_bound",
                "oracle_best_cost": oracle_cost,
                "oracle_model": oracle_row.get("model", ""),
                "oracle_policy": oracle_row.get("policy", ""),
                "regret_vs_oracle": decision_cost - oracle_cost,
                "rmse_regret_vs_oracle": rmse_cost - oracle_cost,
                "pinball_regret_vs_oracle": float(pinball_test[objective_column]) - oracle_cost,
                "calibration_regret_vs_oracle": (
                    float(calibration_test[objective_column]) - oracle_cost
                ),
                "regret_reduction_vs_rmse_selection": rmse_cost - decision_cost,
                "policy_selection_stability": _policy_selection_stability(
                    [rmse_row, pinball_row, calibration_row, decision_row],
                    decision_row,
                ),
            }
        )
        record.update(
            _selection_columns(
                "selected_by_rmse",
                validation_row=rmse_row,
                test_row=rmse_test,
                objective_column=objective_column,
            )
        )
        record.update(
            _selection_columns(
                "selected_by_pinball",
                validation_row=pinball_row,
                test_row=pinball_test,
                objective_column=objective_column,
            )
        )
        record.update(
            _selection_columns(
                "selected_by_calibration",
                validation_row=calibration_row,
                test_row=calibration_test,
                objective_column=objective_column,
            )
        )
        record.update(
            _selection_columns(
                "selected_by_decision",
                validation_row=decision_row,
                test_row=decision_test,
                objective_column=objective_column,
            )
        )
        records.append(record)

    return pd.DataFrame(records).sort_values(groups).reset_index(drop=True)


def render_decision_regret_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: Decision Regret Report",
    setup_description: str | None = None,
    reproducibility_command: str = (
        "python3 -m src.evaluation.decision_regret --demo "
        "--report-output reports/decision_regret_report.md "
        "--table-output reports/tables/selection_regret.csv"
    ),
) -> str:
    """Render the Phase 10 decision-regret Markdown report."""
    if "selection_regret" not in tables:
        raise ValueError("tables must include selection_regret")
    selection_regret = tables["selection_regret"]
    if selection_regret.empty:
        raise ValueError("selection_regret table must not be empty")

    setup = setup_description or (
        "Forecast-policy pairs are selected using validation-period metrics, then evaluated "
        "on a held-out test period. The oracle row is a retrospective upper bound computed "
        "from test outcomes and is not a deployable selection strategy."
    )

    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        "## Validation-to-Test Setup\n\n" + setup,
        "## Selection Regret\n\n" + _markdown_table(_selection_view(selection_regret)),
        (
            "## Interpretation\n\n"
            "`selected_by_rmse_cost` shows the test-period cost incurred when selecting by "
            "forecast error alone. `selected_by_decision_cost` shows the test-period cost after "
            "selecting by downstream validation inventory cost. "
            "`regret_reduction_vs_rmse_selection` measures how much regret the decision-focused "
            "selector removes relative to RMSE-only selection."
        ),
        (
            "## Known Limitations\n\n"
            "- Oracle comparisons are retrospective upper bounds, not operational policies.\n"
            "- Results depend on the supplied validation/test split and simulated cost scenario.\n"
            "- Inventory costs remain simulated outcomes, not real Walmart replenishment logs."
        ),
        (f"## Reproducibility\n\n```bash\n{reproducibility_command}\n```"),
    ]
    return "\n\n".join(sections).strip() + "\n"


def build_demo_decision_regret_artifact() -> DecisionRegretArtifact:
    """Build a synthetic no-data Phase 10 report artifact."""
    selection_regret = build_selection_regret_table(
        validation_table=_demo_validation_table(),
        test_table=_demo_test_table(),
        validation_label="synthetic_validation_window",
        test_label="synthetic_test_window",
    )
    tables = {"selection_regret": selection_regret}
    markdown = render_decision_regret_report(tables)
    return DecisionRegretArtifact(markdown=markdown, tables=tables)


def build_real_evidence_decision_regret_artifact(
    scale_table: pd.DataFrame,
) -> DecisionRegretArtifact:
    """Build decision-selection analysis from refreshed Phase 8 scale evidence rows.

    The Phase 8 table is a single refreshed evidence surface, not a true rolling
    validation/test split. This artifact intentionally labels the setup as a selection analysis
    over the refreshed rows so it is not mistaken for a deployable out-of-sample selector.
    """
    prepared = _prepare_scale_table_for_selection(scale_table)
    selection_regret = build_selection_regret_table(
        validation_table=prepared,
        test_table=prepared,
        group_columns=REAL_EVIDENCE_GROUP_COLUMNS,
        candidate_columns=REAL_EVIDENCE_CANDIDATE_COLUMNS,
        pinball_column="pinball_loss_q_0.80",
        calibration_column="calibration_error",
        validation_label="refreshed_decision_evidence_rows",
        test_label="same_refreshed_decision_evidence_rows",
    )
    tables = {"selection_regret": selection_regret}
    markdown = render_decision_regret_report(
        tables,
        title="Decision-Focused Inventory Optimization: Real Evidence Selection Analysis",
        setup_description=(
            "This is a selection analysis over refreshed decision-evidence rows from the "
            "Phase 8 M5 scale-stability table. The current Phase 8 artifact does not contain "
            "a separate rolling validation/test split, so validation and test labels refer to "
            "the same refreshed decision-evidence surface. The oracle remains a retrospective "
            "upper bound and is not a deployable policy."
        ),
        reproducibility_command=(
            "python3 -m src.evaluation.decision_regret "
            "--from-scale-table reports/tables/m5_scale_stability.csv "
            "--report-output reports/decision_regret_report.md "
            "--table-output reports/tables/selection_regret.csv"
        ),
    )
    return DecisionRegretArtifact(markdown=markdown, tables=tables)


def write_decision_regret_artifacts(
    artifact: DecisionRegretArtifact,
    report_output: Path,
    table_output: Path,
) -> None:
    """Write the Phase 10 Markdown report and source CSV table."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    table_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["selection_regret"].to_csv(table_output, index=False)


def _prepare_scale_table_for_selection(scale_table: pd.DataFrame) -> pd.DataFrame:
    scale_table = _filter_formal_evidence_rows(scale_table)
    required = set(REAL_EVIDENCE_GROUP_COLUMNS + REAL_EVIDENCE_CANDIDATE_COLUMNS) | {
        "rmse",
        "total_cost",
        "calibration_error",
        "pinball_loss_q_0.80",
    }
    missing = required - set(scale_table.columns)
    if missing:
        raise ValueError(
            "scale_table missing required real-evidence selection columns. "
            "Rerun scale_stability after the evidence-refresh update. "
            f"Missing: {sorted(missing)}"
        )
    return scale_table[list(required)].copy()


def _filter_formal_evidence_rows(scale_table: pd.DataFrame) -> pd.DataFrame:
    if "grid_mode" not in scale_table.columns:
        return scale_table.copy()
    formal = scale_table[~scale_table["grid_mode"].astype(str).eq("smoke")].copy()
    if formal.empty:
        raise ValueError("scale_table contains only smoke-grid rows; no formal evidence rows found")
    return formal


def _selection_columns(
    prefix: str,
    validation_row: pd.Series,
    test_row: pd.Series,
    objective_column: str,
) -> dict[str, object]:
    return {
        f"{prefix}_model": validation_row.get("model", ""),
        f"{prefix}_policy": validation_row.get("policy", ""),
        f"{prefix}_source": validation_row.get("forecast_uncertainty_source", ""),
        f"{prefix}_validation_cost": float(validation_row[objective_column]),
        f"{prefix}_cost": float(test_row[objective_column]),
    }


def _policy_selection_stability(selection_rows: list[pd.Series], reference_row: pd.Series) -> float:
    if "policy" not in reference_row.index:
        return float("nan")
    reference_policy = reference_row["policy"]
    agreement_count = sum(row.get("policy", object()) == reference_policy for row in selection_rows)
    return float(agreement_count / len(selection_rows))


def _matching_group(
    frame: pd.DataFrame, group_columns: list[str], values: tuple[object, ...]
) -> pd.DataFrame:
    mask = pd.Series(True, index=frame.index)
    for column, value in zip(group_columns, values):
        mask &= frame[column].eq(value)
    return frame[mask].copy()


def _test_row_for_candidate(
    test_group: pd.DataFrame,
    validation_row: pd.Series,
    candidate_columns: list[str],
) -> pd.Series:
    mask = pd.Series(True, index=test_group.index)
    for column in candidate_columns:
        mask &= test_group[column].eq(validation_row[column])
    matches = test_group[mask]
    if matches.empty:
        candidate = {column: validation_row[column] for column in candidate_columns}
        raise ValueError(f"missing test row for selected validation candidate: {candidate}")
    return _first_sorted(matches, candidate_columns)


def _validate_columns(frame: pd.DataFrame, required: set[str], frame_name: str) -> None:
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{frame_name} missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError(f"{frame_name} must not be empty")


def _first_sorted(frame: pd.DataFrame, columns: list[str]) -> pd.Series:
    return frame.sort_values(columns).iloc[0]


def _as_tuple(value: object) -> tuple[object, ...]:
    if isinstance(value, tuple):
        return value
    return (value,)


def _selection_view(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "max_items",
        "lead_time_days",
        "scenario",
        "validation_period",
        "test_period",
        "oracle_label",
        "oracle_best_cost",
        "selected_by_rmse_model",
        "selected_by_rmse_policy",
        "selected_by_rmse_cost",
        "selected_by_pinball_cost",
        "selected_by_calibration_cost",
        "selected_by_decision_model",
        "selected_by_decision_policy",
        "selected_by_decision_cost",
        "regret_vs_oracle",
        "rmse_regret_vs_oracle",
        "regret_reduction_vs_rmse_selection",
        "policy_selection_stability",
    ]
    return frame[[column for column in columns if column in frame.columns]]


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_validation_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 8.0,
                "calibration_error_q_0.80": 0.50,
                "total_cost": 110.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 3.0,
                "pinball_loss_q_0.80": 2.0,
                "calibration_error_q_0.80": 0.10,
                "total_cost": 60.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error_q_0.80": 0.20,
                "total_cost": 30.0,
            },
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 2.0,
                "pinball_loss_q_0.80": 1.0,
                "calibration_error_q_0.80": 0.05,
                "total_cost": 40.0,
            },
        ]
    )


def _demo_test_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "scenario": "high_stockout",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 9.0,
                "calibration_error_q_0.80": 0.55,
                "total_cost": 130.0,
            },
            {
                "scenario": "high_stockout",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 3.0,
                "pinball_loss_q_0.80": 2.5,
                "calibration_error_q_0.80": 0.12,
                "total_cost": 70.0,
            },
            {
                "scenario": "balanced",
                "policy": "point_safety_stock",
                "model": "lowest_rmse",
                "forecast_uncertainty_source": "heuristic_point_envelope",
                "rmse": 1.0,
                "pinball_loss_q_0.80": 4.0,
                "calibration_error_q_0.80": 0.20,
                "total_cost": 32.0,
            },
            {
                "scenario": "balanced",
                "policy": "newsvendor",
                "model": "calibrated_quantile",
                "forecast_uncertainty_source": "residual_calibrated_quantile",
                "rmse": 2.0,
                "pinball_loss_q_0.80": 1.0,
                "calibration_error_q_0.80": 0.05,
                "total_cost": 44.0,
            },
        ]
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build Phase 10 decision-regret artifacts.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument(
        "--from-scale-table",
        type=Path,
        default=None,
        help=(
            "Build selection analysis from a refreshed Phase 8 scale-stability CSV. "
            "This is not a separate validation/test split."
        ),
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/decision_regret_report.md"),
        help="Markdown report output path.",
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=Path("reports/tables/selection_regret.csv"),
        help="Selection-regret CSV output path.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if args.demo and args.from_scale_table is not None:
        parser.error("choose only one of --demo or --from-scale-table")
    if not args.demo and args.from_scale_table is None:
        parser.print_help()
        return

    artifact = (
        build_demo_decision_regret_artifact()
        if args.demo
        else build_real_evidence_decision_regret_artifact(pd.read_csv(args.from_scale_table))
    )
    write_decision_regret_artifacts(
        artifact=artifact,
        report_output=args.report_output,
        table_output=args.table_output,
    )
    print(f"wrote {args.report_output}")
    print(f"wrote {args.table_output}")


if __name__ == "__main__":
    main()
