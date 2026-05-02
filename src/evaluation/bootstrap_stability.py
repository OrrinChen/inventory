from __future__ import annotations

import argparse
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class BootstrapStabilityConfig:
    """Configuration for repeated subset stability analysis."""

    random_seeds: tuple[int, ...] = (11, 23, 37, 41, 53)
    sample_fraction: float = 0.75
    sample_with_replacement: bool = True
    item_column: str = "item_id"
    store_column: str = "store_id"
    category_column: str = "category_id"
    cutoff_column: str = "forecast_cutoff"

    def __post_init__(self) -> None:
        if not self.random_seeds:
            raise ValueError("random_seeds must not be empty")
        if self.sample_fraction <= 0:
            raise ValueError("sample_fraction must be positive")


@dataclass(frozen=True)
class BootstrapStabilityArtifact:
    """Markdown plus source tables for Phase 14 bootstrap stability evidence."""

    markdown: str
    tables: dict[str, pd.DataFrame]


def run_bootstrap_stability(
    evidence: pd.DataFrame,
    config: BootstrapStabilityConfig | None = None,
) -> pd.DataFrame:
    """Run repeated row bootstrap samples over an existing decision-evidence table."""
    config = config or BootstrapStabilityConfig()
    _validate_evidence(evidence, config)
    records = []
    sample_size = max(1, math.ceil(len(evidence) * config.sample_fraction))

    for seed in config.random_seeds:
        sample = evidence.sample(
            n=sample_size,
            replace=config.sample_with_replacement,
            random_state=int(seed),
        )
        records.append(
            {
                "random_seed": int(seed),
                "subset_rule": _subset_rule(config, sample_size),
                "sample_size": int(len(sample)),
                "item_count": _unique_count(sample, config.item_column),
                "store_count": _unique_count(sample, config.store_column),
                "category_count": _unique_count(sample, config.category_column),
                "cutoff_window_count": _unique_count(sample, config.cutoff_column),
                "sampled_items": _joined_unique_values(sample, config.item_column),
                "sampled_stores": _joined_unique_values(sample, config.store_column),
                "sampled_categories": _joined_unique_values(sample, config.category_column),
                "sampled_cutoff_windows": _joined_unique_values(sample, config.cutoff_column),
                "rank_disagreement_rate": float(
                    sample["rank_disagreement_flag"].astype(bool).mean()
                ),
                "cost_regret_mean": float(sample["cost_regret_vs_best"].astype(float).mean()),
                "stockout_cost_reduction_mean": float(
                    sample["stockout_cost_reduction"].astype(float).mean()
                ),
                "fill_rate_delta_mean": float(sample["fill_rate_delta"].astype(float).mean()),
            }
        )

    return pd.DataFrame(records).sort_values("random_seed").reset_index(drop=True)


def build_stability_summary(bootstrap_runs: pd.DataFrame) -> pd.DataFrame:
    """Summarize bootstrap run distributions with means, std, and percentile intervals."""
    _validate_bootstrap_runs(bootstrap_runs)
    metric_columns = {
        "rank_disagreement_rate": "rank_disagreement_rate",
        "cost_regret_vs_best": "cost_regret_mean",
        "stockout_cost_reduction": "stockout_cost_reduction_mean",
        "fill_rate_delta": "fill_rate_delta_mean",
    }
    records = []
    for metric_name, column in metric_columns.items():
        values = bootstrap_runs[column].astype(float)
        records.append(
            {
                "metric": metric_name,
                "mean": float(values.mean()),
                "std": float(values.std(ddof=0)),
                "ci_lower": float(values.quantile(0.025)),
                "ci_upper": float(values.quantile(0.975)),
                "n_bootstrap_runs": int(len(values)),
                "random_seeds": ",".join(str(seed) for seed in bootstrap_runs["random_seed"]),
            }
        )
    return pd.DataFrame(records)


def build_bootstrap_stability_tables(
    evidence: pd.DataFrame,
    config: BootstrapStabilityConfig | None = None,
) -> dict[str, pd.DataFrame]:
    """Build run-level and summary tables for Phase 14 stability evidence."""
    runs = run_bootstrap_stability(evidence, config)
    summary = build_stability_summary(runs)
    return {
        "bootstrap_runs": runs,
        "bootstrap_summary": summary,
    }


def render_bootstrap_stability_report(
    tables: Mapping[str, pd.DataFrame],
    title: str = "Decision-Focused Inventory Optimization: Bootstrap Stability Report",
) -> str:
    """Render the Phase 14 bootstrap stability report."""
    _validate_bootstrap_tables(tables)
    runs = tables["bootstrap_runs"]
    summary = tables["bootstrap_summary"]
    sections = [
        f"# {title}",
        "## Problem Framing\n\nThe core thesis remains `forecast accuracy != decision quality`.",
        (
            "## Repeated Subset Design\n\n"
            "This report repeatedly resamples the existing decision-evidence table using recorded "
            "random seeds and a documented subset rule. The goal is to check whether rank "
            "disagreement evidence depends on a single hand-picked subset."
        ),
        "## Bootstrap Summary\n\n" + _markdown_table(summary),
        "## Bootstrap Runs\n\n" + _markdown_table(runs),
        (
            "## Interpretation\n\n"
            "The means, standard deviations, and confidence intervals describe variation across "
            "repeated item/store/category/cutoff samples. These intervals are stability checks, "
            "not causal confidence intervals."
        ),
        (
            "## Known Limitations\n\n"
            "- The committed report is a synthetic no-data artifact.\n"
            "- Repeated-run summaries do not prove causality or real Walmart inventory impact.\n"
            "- Real robustness evidence requires rerunning this on larger local M5 subsets."
        ),
        (
            "## Reproducibility\n\n"
            "```bash\n"
            "python3 -m src.evaluation.bootstrap_stability --demo "
            "--report-output reports/bootstrap_stability_report.md "
            "--summary-output reports/tables/bootstrap_summary.csv "
            "--runs-output reports/tables/bootstrap_runs.csv\n"
            "```"
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def build_demo_bootstrap_stability_artifact() -> BootstrapStabilityArtifact:
    """Build a synthetic no-data Phase 14 bootstrap stability artifact."""
    tables = build_bootstrap_stability_tables(
        _demo_evidence(),
        BootstrapStabilityConfig(random_seeds=(7, 11, 19, 23), sample_fraction=0.75),
    )
    markdown = render_bootstrap_stability_report(tables)
    return BootstrapStabilityArtifact(markdown=markdown, tables=tables)


def write_bootstrap_stability_artifacts(
    artifact: BootstrapStabilityArtifact,
    report_output: Path,
    summary_output: Path,
    runs_output: Path,
) -> None:
    """Write Phase 14 Markdown and source CSV artifacts."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    summary_output.parent.mkdir(parents=True, exist_ok=True)
    runs_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(artifact.markdown, encoding="utf-8")
    artifact.tables["bootstrap_summary"].to_csv(summary_output, index=False)
    artifact.tables["bootstrap_runs"].to_csv(runs_output, index=False)


def _validate_evidence(evidence: pd.DataFrame, config: BootstrapStabilityConfig) -> None:
    required = {
        "rank_disagreement_flag",
        "cost_regret_vs_best",
        "stockout_cost_reduction",
        "fill_rate_delta",
        config.item_column,
        config.store_column,
        config.category_column,
        config.cutoff_column,
    }
    missing = required - set(evidence.columns)
    if missing:
        raise ValueError(f"evidence missing required columns: {sorted(missing)}")
    if evidence.empty:
        raise ValueError("evidence must not be empty")


def _validate_bootstrap_runs(bootstrap_runs: pd.DataFrame) -> None:
    required = {
        "random_seed",
        "rank_disagreement_rate",
        "cost_regret_mean",
        "stockout_cost_reduction_mean",
        "fill_rate_delta_mean",
    }
    missing = required - set(bootstrap_runs.columns)
    if missing:
        raise ValueError(f"bootstrap_runs missing required columns: {sorted(missing)}")
    if bootstrap_runs.empty:
        raise ValueError("bootstrap_runs must not be empty")


def _validate_bootstrap_tables(tables: Mapping[str, pd.DataFrame]) -> None:
    required = {"bootstrap_runs", "bootstrap_summary"}
    missing = required - set(tables)
    if missing:
        raise ValueError(f"tables missing required entries: {sorted(missing)}")
    _validate_bootstrap_runs(tables["bootstrap_runs"])
    if tables["bootstrap_summary"].empty:
        raise ValueError("bootstrap_summary must not be empty")


def _subset_rule(config: BootstrapStabilityConfig, sample_size: int) -> str:
    mode = "with replacement" if config.sample_with_replacement else "without replacement"
    return (
        f"row bootstrap {mode}; sample_fraction={config.sample_fraction}; "
        f"sample_size={sample_size}; metadata columns="
        f"{config.item_column},{config.store_column},{config.category_column},"
        f"{config.cutoff_column}"
    )


def _unique_count(frame: pd.DataFrame, column: str) -> int:
    return int(frame[column].nunique(dropna=True))


def _joined_unique_values(frame: pd.DataFrame, column: str) -> str:
    values = sorted(str(value) for value in frame[column].dropna().unique())
    return ",".join(values)


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)


def _demo_evidence() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "item_id": "FOODS_1_001",
                "store_id": "CA_1",
                "category_id": "FOODS",
                "forecast_cutoff": "2016-03-27",
                "rank_disagreement_flag": True,
                "cost_regret_vs_best": 30.0,
                "stockout_cost_reduction": 12.0,
                "fill_rate_delta": 0.08,
            },
            {
                "item_id": "FOODS_1_002",
                "store_id": "CA_1",
                "category_id": "FOODS",
                "forecast_cutoff": "2016-03-27",
                "rank_disagreement_flag": False,
                "cost_regret_vs_best": 0.0,
                "stockout_cost_reduction": 0.0,
                "fill_rate_delta": 0.00,
            },
            {
                "item_id": "HOBBIES_1_001",
                "store_id": "CA_2",
                "category_id": "HOBBIES",
                "forecast_cutoff": "2016-02-28",
                "rank_disagreement_flag": True,
                "cost_regret_vs_best": 10.0,
                "stockout_cost_reduction": 5.0,
                "fill_rate_delta": 0.03,
            },
            {
                "item_id": "HOUSEHOLD_1_001",
                "store_id": "CA_3",
                "category_id": "HOUSEHOLD",
                "forecast_cutoff": "2016-01-31",
                "rank_disagreement_flag": True,
                "cost_regret_vs_best": 20.0,
                "stockout_cost_reduction": 8.0,
                "fill_rate_delta": 0.05,
            },
        ]
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build Phase 14 bootstrap stability artifacts.")
    parser.add_argument("--demo", action="store_true", help="Run a synthetic no-data demo.")
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/bootstrap_stability_report.md"),
        help="Markdown report output path.",
    )
    parser.add_argument(
        "--summary-output",
        type=Path,
        default=Path("reports/tables/bootstrap_summary.csv"),
        help="Bootstrap summary CSV output path.",
    )
    parser.add_argument(
        "--runs-output",
        type=Path,
        default=Path("reports/tables/bootstrap_runs.csv"),
        help="Bootstrap runs CSV output path.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if not args.demo:
        parser.print_help()
        return

    artifact = build_demo_bootstrap_stability_artifact()
    write_bootstrap_stability_artifacts(
        artifact=artifact,
        report_output=args.report_output,
        summary_output=args.summary_output,
        runs_output=args.runs_output,
    )
    print(f"wrote {args.report_output}")
    print(f"wrote {args.summary_output}")
    print(f"wrote {args.runs_output}")


if __name__ == "__main__":
    main()
