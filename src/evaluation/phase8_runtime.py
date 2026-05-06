from __future__ import annotations

import argparse
import re
import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd

from src.evaluation.main_experiment import build_baseline_forecast_set, run_main_experiment
from src.inventory.cost_model import CostConfig

RUNTIME_GROUP_COLUMNS = [
    "grid_mode",
    "config_hash",
    "stage",
    "max_items",
    "chunk_index",
    "lead_time_days",
    "cost_scenario",
    "uncertainty_source",
    "forecast_model",
    "policy_name",
]

RUNTIME_HOTSPOT_COLUMNS = [
    *RUNTIME_GROUP_COLUMNS,
    "elapsed_seconds",
    "percent_of_total_runtime",
    "row_count",
    "item_store_series_count",
]


def load_phase8_profile_rows(
    artifact_dir: Path = Path("artifacts/phase8_scale"),
    profile_output: Path | None = Path("artifacts/profile/phase8_runtime_profile.csv"),
) -> pd.DataFrame:
    """Load Phase 8 runtime profile rows, inferring chunk metadata from chunk dirs."""
    frames = []
    profile_paths = [
        *sorted(artifact_dir.glob("runs/*/max_items_*/config_*/chunk_*/profile.csv")),
        *sorted(artifact_dir.glob("runs/max_items_*/chunk_*/profile.csv")),
    ]
    for profile_path in profile_paths:
        frame = pd.read_csv(profile_path)
        frame["max_items"] = _max_items_from_path(profile_path, frame)
        frame["chunk_index"] = _chunk_index_from_path(profile_path)
        frame["grid_mode"] = _grid_mode_from_path(profile_path, frame)
        frame["config_hash"] = _config_hash_from_path(profile_path, frame)
        frames.append(frame)

    if not frames and profile_output is not None and profile_output.exists():
        frames.append(pd.read_csv(profile_output))
    if not frames:
        return pd.DataFrame(columns=RUNTIME_HOTSPOT_COLUMNS)
    return _normalize_profile_columns(pd.concat(frames, ignore_index=True))


def build_phase8_runtime_hotspots(profile_rows: pd.DataFrame) -> pd.DataFrame:
    """Aggregate raw Phase 8 profile rows into hotspot slices."""
    profile = _normalize_profile_columns(profile_rows)
    if profile.empty:
        return pd.DataFrame(columns=RUNTIME_HOTSPOT_COLUMNS)

    grouped = (
        profile.groupby(RUNTIME_GROUP_COLUMNS, dropna=False)
        .agg(
            elapsed_seconds=("elapsed_seconds", "sum"),
            row_count=("row_count", "sum"),
            item_store_series_count=("item_store_series_count", "max"),
        )
        .reset_index()
    )
    total = float(grouped["elapsed_seconds"].sum())
    grouped["percent_of_total_runtime"] = (
        grouped["elapsed_seconds"] / total * 100.0 if total > 0 else 0.0
    )
    return (
        grouped[RUNTIME_HOTSPOT_COLUMNS]
        .sort_values(["elapsed_seconds", "stage"], ascending=[False, True])
        .reset_index(drop=True)
    )


def build_phase8_runtime_benchmark(repetitions: int = 1) -> pd.DataFrame:
    """Run a small trace-vs-summary-only benchmark for the Phase 8 simulator path."""
    if repetitions <= 0:
        raise ValueError("repetitions must be positive")
    demand = _benchmark_demand()
    cutoff = pd.Timestamp("2020-01-20")
    horizon = 10
    forecasts = build_baseline_forecast_set(
        demand=demand,
        cutoff_date=cutoff,
        horizon=horizon,
        moving_average_window=5,
        seasonal_period=7,
    )
    evaluation_demand = demand[
        (demand["date"] > cutoff) & (demand["date"] <= cutoff + pd.Timedelta(days=horizon))
    ].copy()
    scenarios = {"balanced": CostConfig(holding_cost_per_unit=1.0, stockout_cost_per_unit=3.0)}

    baseline_runtime = _time_repeated(
        repetitions,
        lambda: run_main_experiment(
            demand=evaluation_demand,
            forecasts=forecasts,
            cost_scenarios=scenarios,
            initial_inventory=10.0,
            lead_time_days=1,
            summary_only=False,
        ),
    )
    optimized_runtime = _time_repeated(
        repetitions,
        lambda: run_main_experiment(
            demand=evaluation_demand,
            forecasts=forecasts,
            cost_scenarios=scenarios,
            initial_inventory=10.0,
            lead_time_days=1,
            summary_only=True,
        ),
    )
    speedup = baseline_runtime / optimized_runtime if optimized_runtime > 0 else float("inf")
    return pd.DataFrame(
        [
            {
                "benchmark_name": "phase8_summary_only_fixture",
                "baseline_runtime_seconds": round(baseline_runtime, 6),
                "optimized_runtime_seconds": round(optimized_runtime, 6),
                "speedup": round(speedup, 6),
                "notes": (
                    "Trace-producing simulator vs summary-only simulator on a small "
                    "fixture; summary-only avoids daily trace materialization."
                ),
            }
        ]
    )


def render_phase8_runtime_report(
    hotspots: pd.DataFrame,
    benchmark: pd.DataFrame | None = None,
) -> str:
    """Render the Phase 8C runtime evidence report."""
    top = hotspots.head(15).copy()
    benchmark = benchmark if benchmark is not None else pd.DataFrame()
    total_seconds = (
        float(hotspots["elapsed_seconds"].sum()) if "elapsed_seconds" in hotspots else 0.0
    )
    sections = [
        "# Phase 8C Simulation Runtime Reduction Report",
        (
            "This report supports the O1 thesis `forecast accuracy != decision quality` by "
            "making the Phase 8 real-M5 evidence path easier to scale without adding new "
            "forecasting or optimization algorithms."
        ),
        "## Runtime Hotspots",
        f"Observed profiled runtime represented in this artifact: {total_seconds:.2f} seconds.",
        _markdown_table(top),
        "## Runtime Comparison",
        (
            "The table below compares available profiled evidence surfaces. "
            "`100-item full-grid historical runtime` refers to the previously completed "
            "chunked full-grid evidence. `250-item smoke-grid actual runtime` appears only "
            "after bounded smoke chunks have actually been run. Larger full-grid rows, such "
            "as 250-item or 500-item full runtime, appear only when corresponding completed "
            "profile artifacts exist."
        ),
        _markdown_table(_runtime_comparison_table(hotspots)),
        "## Repeated Computation Audit",
        "\n".join(
            [
                "- Forecast rows are already cacheable by max_items/chunk and guarded so "
                "smoke-grid uncertainty caches are not accepted for full-grid runs.",
                "- Uncertainty artifacts are split by uncertainty source under the forecast cache.",
                "- Report refreshes can reuse merged chunk artifacts and should not rerun "
                "simulation.",
                "- Simulation summaries are now cacheable with keys that include max_items, chunk, "
                "forecast model, uncertainty source, lead time, cost scenario, policy, horizon, "
                "split id, grid mode, and config hash.",
                "- The optimized summary-only simulator avoids materializing daily traces when "
                "Phase 8 only needs policy-level decision summaries.",
            ]
        ),
        "## Benchmark",
        _markdown_table(benchmark),
        "## Limitations",
        "\n".join(
            [
                "- Runtime comparison rows are derived from available profile artifacts; they "
                "should not be interpreted as monolithic full-M5 runtimes.",
                "- A 250-item smoke-grid row, when present, is a bounded scaling probe only "
                "and remains separate from full-grid evidence.",
                "- Completed 100/250/500 full-grid evidence, when present, is chunked "
                "local-M5 evidence rather than one monolithic run.",
                "- The 500-item full-grid runtime uses the expanded FOODS_1/FOODS_2/FOODS_3 "
                "scope when those profile artifacts are present.",
                "- Benchmark rows are small-fixture runtime checks, not a substitute for full "
                "M5 reruns.",
                "- Inventory costs remain simulated under configurable assumptions, not real "
                "Walmart logs.",
            ]
        ),
        "## Reproduction",
        "\n".join(
            [
                "```bash",
                "python3 -m src.evaluation.phase8_runtime "
                "--report-output reports/phase8_runtime_report.md "
                "--hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark",
                "```",
            ]
        ),
    ]
    return "\n\n".join(sections).strip() + "\n"


def write_phase8_runtime_artifacts(
    *,
    hotspots: pd.DataFrame,
    markdown: str,
    report_output: Path,
    hotspot_output: Path,
    benchmark: pd.DataFrame | None = None,
    benchmark_output: Path | None = None,
) -> None:
    """Write Phase 8C runtime report and source tables."""
    report_output.parent.mkdir(parents=True, exist_ok=True)
    hotspot_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.write_text(markdown, encoding="utf-8")
    hotspots.to_csv(hotspot_output, index=False)
    if benchmark is not None and benchmark_output is not None:
        benchmark_output.parent.mkdir(parents=True, exist_ok=True)
        benchmark.to_csv(benchmark_output, index=False)


def _normalize_profile_columns(frame: pd.DataFrame) -> pd.DataFrame:
    output = frame.copy()
    defaults: dict[str, object] = {
        "stage": "unknown",
        "max_items": 0,
        "chunk_index": "unknown",
        "grid_mode": "full",
        "config_hash": "legacy",
        "lead_time_days": "all",
        "cost_scenario": "all",
        "uncertainty_source": "all",
        "forecast_model": "all",
        "policy_name": "all",
        "elapsed_seconds": 0.0,
        "row_count": 0,
        "item_store_series_count": 0,
    }
    for column, default in defaults.items():
        if column not in output.columns:
            output[column] = default
        output[column] = output[column].fillna(default)
    output["elapsed_seconds"] = pd.to_numeric(output["elapsed_seconds"], errors="coerce").fillna(
        0.0
    )
    output["row_count"] = pd.to_numeric(output["row_count"], errors="coerce").fillna(0).astype(int)
    output["item_store_series_count"] = (
        pd.to_numeric(output["item_store_series_count"], errors="coerce").fillna(0).astype(int)
    )
    return output


def _max_items_from_path(profile_path: Path, frame: pd.DataFrame) -> int:
    match = re.search(r"max_items_(\d+)", str(profile_path))
    if match:
        return int(match.group(1))
    if "max_items" in frame.columns and not frame.empty:
        return int(frame["max_items"].iloc[0])
    return 0


def _chunk_index_from_path(profile_path: Path) -> int | str:
    match = re.search(r"chunk_(\d+)", str(profile_path))
    return int(match.group(1)) if match else "unknown"


def _grid_mode_from_path(profile_path: Path, frame: pd.DataFrame) -> str:
    match = re.search(r"runs/(full|smoke|custom)/", str(profile_path))
    if match:
        return match.group(1)
    if "grid_mode" in frame.columns and not frame.empty:
        return str(frame["grid_mode"].iloc[0])
    return "full"


def _config_hash_from_path(profile_path: Path, frame: pd.DataFrame) -> str:
    match = re.search(r"config_([^/]+)/chunk_", str(profile_path))
    if match:
        return match.group(1)
    if "config_hash" in frame.columns and not frame.empty:
        return str(frame["config_hash"].iloc[0])
    return "legacy"


def _runtime_comparison_table(hotspots: pd.DataFrame) -> pd.DataFrame:
    if hotspots.empty:
        return pd.DataFrame(
            columns=[
                "comparison",
                "max_items",
                "grid_mode",
                "elapsed_seconds",
                "item_store_series_count",
            ]
        )
    grouped = (
        hotspots.groupby(["max_items", "grid_mode"], dropna=False)
        .agg(
            elapsed_seconds=("elapsed_seconds", "sum"),
            item_store_series_count=("item_store_series_count", "max"),
        )
        .reset_index()
    )
    grouped["comparison"] = grouped.apply(_runtime_comparison_label, axis=1)
    return grouped[
        ["comparison", "max_items", "grid_mode", "elapsed_seconds", "item_store_series_count"]
    ].sort_values(["max_items", "grid_mode"])


def _runtime_comparison_label(row: pd.Series) -> str:
    if int(row["max_items"]) == 100 and str(row["grid_mode"]) == "full":
        return "100-item full-grid historical runtime"
    if int(row["max_items"]) == 250 and str(row["grid_mode"]) == "smoke":
        return "250-item smoke-grid actual runtime"
    return f"{int(row['max_items'])}-item {row['grid_mode']} runtime"


def _time_repeated(repetitions: int, run: Callable[[], object]) -> float:
    started = time.perf_counter()
    for _ in range(repetitions):
        run()
    return time.perf_counter() - started


def _benchmark_demand() -> pd.DataFrame:
    dates = pd.date_range("2020-01-01", periods=30, freq="D")
    frames = []
    for item_index, base in enumerate([8.0, 12.0, 6.0]):
        values = [base + float((day + item_index) % 5) for day in range(len(dates))]
        frames.append(
            pd.DataFrame(
                {
                    "id": f"item_{item_index}",
                    "date": dates,
                    "demand": values,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    formatted = frame.copy()
    for column in formatted.select_dtypes(include="number").columns:
        formatted[column] = formatted[column].map(
            lambda value: "NA" if pd.isna(value) else f"{value:.3f}"
        )
    columns = [str(column) for column in formatted.columns]
    rows = [
        ["NA" if pd.isna(value) else str(value) for value in row]
        for row in formatted.astype(object).itertuples(index=False, name=None)
    ]
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header, separator, *body])


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build Phase 8C runtime hotspot artifacts.")
    parser.add_argument("--profile-dir", type=Path, default=Path("artifacts/phase8_scale"))
    parser.add_argument(
        "--profile-output",
        type=Path,
        default=Path("artifacts/profile/phase8_runtime_profile.csv"),
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=Path("reports/phase8_runtime_report.md"),
    )
    parser.add_argument(
        "--hotspot-output",
        type=Path,
        default=Path("reports/tables/phase8_runtime_hotspots.csv"),
    )
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--benchmark-repetitions", type=int, default=1)
    parser.add_argument(
        "--benchmark-output",
        type=Path,
        default=Path("reports/tables/phase8_runtime_benchmark.csv"),
    )
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    profile_rows = load_phase8_profile_rows(args.profile_dir, args.profile_output)
    hotspots = build_phase8_runtime_hotspots(profile_rows)
    benchmark = (
        build_phase8_runtime_benchmark(args.benchmark_repetitions) if args.benchmark else None
    )
    markdown = render_phase8_runtime_report(hotspots, benchmark)
    write_phase8_runtime_artifacts(
        hotspots=hotspots,
        markdown=markdown,
        report_output=args.report_output,
        hotspot_output=args.hotspot_output,
        benchmark=benchmark,
        benchmark_output=args.benchmark_output if benchmark is not None else None,
    )
    print(args.report_output)


if __name__ == "__main__":
    main()
