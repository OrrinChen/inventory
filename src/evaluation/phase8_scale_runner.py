from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd

PROFILE_COLUMNS = [
    "run_id",
    "grid_mode",
    "config_hash",
    "max_items",
    "chunk_index",
    "store_count",
    "item_count",
    "item_store_series_count",
    "lead_time_days",
    "cost_scenario",
    "uncertainty_source",
    "forecast_model",
    "policy_name",
    "stage",
    "elapsed_seconds",
    "row_count",
]

CHUNK_STATUS_VALUES = {"pending", "running", "completed", "failed"}
FULL_GRID_MODE = "full"
SMOKE_GRID_MODE = "smoke"
LEGACY_CONFIG_HASH = "legacy"
SMOKE_GRID_LEAD_TIMES = (1,)
SMOKE_GRID_SCENARIOS = ("balanced",)
SMOKE_GRID_UNCERTAINTY_SOURCES = ("split_conformal_interval",)


@dataclass(frozen=True)
class Phase8ChunkConfig:
    """Filesystem and slice config for one Phase 8 scale chunk."""

    max_items: int
    chunk_index: int
    chunk_size: int
    artifact_dir: Path = Path("artifacts/phase8_scale")
    cache_dir: Path = Path("artifacts/cache")
    profile_output: Path = Path("artifacts/profile/phase8_runtime_profile.csv")
    lead_time_days_values: tuple[int, ...] = (1, 3, 7)
    scenario_names: tuple[str, ...] = (
        "balanced",
        "high_stockout_penalty",
        "high_overstock_penalty",
    )
    uncertainty_sources: tuple[str, ...] = (
        "heuristic_point_envelope",
        "residual_calibrated_quantile",
        "split_conformal_interval",
    )
    grid_mode: str = FULL_GRID_MODE
    config_hash: str = LEGACY_CONFIG_HASH
    run_id: str = "phase8_scale"

    def __post_init__(self) -> None:
        if self.grid_mode not in {FULL_GRID_MODE, SMOKE_GRID_MODE, "custom"}:
            raise ValueError(f"unsupported grid_mode: {self.grid_mode}")
        if not self.config_hash:
            raise ValueError("config_hash must not be empty")

    @property
    def item_start(self) -> int:
        return self.chunk_index * self.chunk_size

    @property
    def item_end(self) -> int:
        return min(self.max_items, self.item_start + self.chunk_size)


@dataclass
class RuntimeProfiler:
    """Collect lightweight Phase 8 runtime profile rows."""

    run_id: str
    rows: list[dict[str, object]] = field(default_factory=list)

    def record(
        self,
        *,
        grid_mode: str = FULL_GRID_MODE,
        config_hash: str = LEGACY_CONFIG_HASH,
        max_items: int,
        chunk_index: int | str = "all",
        store_count: int,
        item_count: int,
        item_store_series_count: int,
        lead_time_days: int | str,
        cost_scenario: str,
        uncertainty_source: str,
        forecast_model: str,
        policy_name: str,
        stage: str,
        elapsed_seconds: float,
        row_count: int,
    ) -> None:
        self.rows.append(
            {
                "run_id": self.run_id,
                "grid_mode": grid_mode,
                "config_hash": config_hash,
                "max_items": int(max_items),
                "chunk_index": chunk_index,
                "store_count": int(store_count),
                "item_count": int(item_count),
                "item_store_series_count": int(item_store_series_count),
                "lead_time_days": lead_time_days,
                "cost_scenario": cost_scenario,
                "uncertainty_source": uncertainty_source,
                "forecast_model": forecast_model,
                "policy_name": policy_name,
                "stage": stage,
                "elapsed_seconds": round(float(elapsed_seconds), 6),
                "row_count": int(row_count),
            }
        )

    def record_stage(
        self,
        *,
        config: Phase8ChunkConfig,
        stage: str,
        elapsed_seconds: float,
        row_count: int,
        item_count: int = 0,
        item_store_series_count: int = 0,
        store_count: int = 0,
        lead_time_days: int | str = "all",
        cost_scenario: str = "all",
        uncertainty_source: str = "all",
        forecast_model: str = "all",
        policy_name: str = "all",
    ) -> None:
        self.record(
            grid_mode=config.grid_mode,
            config_hash=config.config_hash,
            max_items=config.max_items,
            chunk_index=config.chunk_index,
            store_count=store_count,
            item_count=item_count,
            item_store_series_count=item_store_series_count,
            lead_time_days=lead_time_days,
            cost_scenario=cost_scenario,
            uncertainty_source=uncertainty_source,
            forecast_model=forecast_model,
            policy_name=policy_name,
            stage=stage,
            elapsed_seconds=elapsed_seconds,
            row_count=row_count,
        )

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows, columns=PROFILE_COLUMNS)


def chunk_run_dir(config: Phase8ChunkConfig) -> Path:
    """Return the artifact directory for a chunk."""
    if config.grid_mode == FULL_GRID_MODE and config.config_hash == LEGACY_CONFIG_HASH:
        return (
            config.artifact_dir
            / "runs"
            / f"max_items_{config.max_items}"
            / f"chunk_{config.chunk_index:03d}"
        )
    return (
        config.artifact_dir
        / "runs"
        / config.grid_mode
        / f"max_items_{config.max_items}"
        / f"config_{config.config_hash}"
        / f"chunk_{config.chunk_index:03d}"
    )


def write_chunk_artifacts(
    *,
    config: Phase8ChunkConfig,
    scale_rows: pd.DataFrame,
    forecast_metrics: pd.DataFrame,
    decision_metrics: pd.DataFrame,
    profile_rows: pd.DataFrame,
    status: str,
    failure_reason: str | None = None,
) -> Path:
    """Write one chunk directory with status and source tables."""
    if status not in CHUNK_STATUS_VALUES:
        raise ValueError(f"invalid chunk status: {status}")
    output_dir = chunk_run_dir(config)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "config.json").write_text(
        json.dumps(_chunk_config_payload(config), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    status_payload = {
        "status": status,
        "started_at": started_at,
        "finished_at": started_at if status in {"completed", "failed"} else None,
        "max_items": config.max_items,
        "item_start": config.item_start,
        "item_end": config.item_end,
        "grid_mode": config.grid_mode,
        "config_hash": config.config_hash,
        "lead_times": list(config.lead_time_days_values),
        "cost_scenarios": list(config.scenario_names),
        "uncertainty_sources": list(config.uncertainty_sources),
    }
    if failure_reason:
        status_payload["failure_reason"] = failure_reason
    (output_dir / "status.json").write_text(
        json.dumps(status_payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    forecast_metrics.to_csv(output_dir / "forecast_metrics.csv", index=False)
    decision_metrics.to_csv(output_dir / "decision_metrics.csv", index=False)
    scale_rows.to_csv(output_dir / "scale_rows.csv", index=False)
    profile_rows.to_csv(output_dir / "profile.csv", index=False)
    return output_dir


def append_profile_rows(profile_output: Path, rows: pd.DataFrame) -> None:
    """Append chunk profile rows to the global profile table."""
    if rows.empty:
        return
    profile_output.parent.mkdir(parents=True, exist_ok=True)
    header = not profile_output.exists()
    rows.reindex(columns=PROFILE_COLUMNS).to_csv(
        profile_output,
        mode="a",
        header=header,
        index=False,
    )


def merge_completed_chunks(
    *,
    artifact_dir: Path = Path("artifacts/phase8_scale"),
    max_items: int,
    output_dir: Path | None = None,
    include_incomplete: bool = False,
    grid_mode: str = FULL_GRID_MODE,
    config_hash: str | None = None,
) -> Path:
    """Merge chunk scale rows for one max_items value."""
    output_dir = output_dir or artifact_dir / "merged"
    frames = []
    for chunk_dir in _chunk_dirs(
        artifact_dir,
        max_items,
        grid_mode=grid_mode,
        config_hash=config_hash,
    ):
        status = _read_status(chunk_dir / "status.json")
        if status.get("status") != "completed" and not include_incomplete:
            continue
        scale_path = chunk_dir / "scale_rows.csv"
        if scale_path.exists():
            frames.append(pd.read_csv(scale_path))
    if not frames:
        raise ValueError(f"no mergeable chunks found for max_items={max_items}")
    merged = pd.concat(frames, ignore_index=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = "_smoke" if grid_mode == SMOKE_GRID_MODE else ""
    output_path = output_dir / f"m5_scale_stability_{max_items}{suffix}.csv"
    merged.to_csv(output_path, index=False)
    return output_path


def build_evidence_status_table(
    *,
    max_items_values: Sequence[int],
    current_scale_table: pd.DataFrame | None = None,
    artifact_dir: Path = Path("artifacts/phase8_scale"),
    expected_lead_time_days_values: Sequence[int] = (1, 3, 7),
    expected_scenario_names: Sequence[str] = (
        "balanced",
        "high_stockout_penalty",
        "high_overstock_penalty",
    ),
    expected_uncertainty_sources: Sequence[str] = (
        "heuristic_point_envelope",
        "residual_calibrated_quantile",
        "split_conformal_interval",
    ),
) -> pd.DataFrame:
    """Summarize which Phase 8 scales have completed or partial evidence."""
    current_scales = set()
    if current_scale_table is not None and "max_items" in current_scale_table:
        current_scales = set(current_scale_table["max_items"].dropna().astype(int).unique())

    records = []
    for max_items in max_items_values:
        merged_path = _merged_scale_path(artifact_dir, max_items, grid_mode=FULL_GRID_MODE)
        smoke_merged_path = _merged_scale_path(
            artifact_dir,
            max_items,
            grid_mode=SMOKE_GRID_MODE,
        )
        chunk_statuses = _chunk_statuses(artifact_dir, max_items, grid_mode=FULL_GRID_MODE)
        smoke_chunk_statuses = _chunk_statuses(
            artifact_dir,
            max_items,
            grid_mode=SMOKE_GRID_MODE,
        )
        completed_full_group = _completed_chunk_status_group(
            chunk_statuses,
            max_items=max_items,
            expected_lead_time_days_values=expected_lead_time_days_values,
            expected_scenario_names=expected_scenario_names,
            expected_uncertainty_sources=expected_uncertainty_sources,
        )
        artifact = ""
        notes = ""
        chunk_coverage = _completed_chunk_coverage(chunk_statuses, max_items)
        smoke_chunk_coverage = _completed_chunk_coverage(smoke_chunk_statuses, max_items)
        smoke_grid_complete = _chunk_grid_complete(
            smoke_chunk_statuses,
            expected_lead_time_days_values=SMOKE_GRID_LEAD_TIMES,
            expected_scenario_names=SMOKE_GRID_SCENARIOS,
            expected_uncertainty_sources=SMOKE_GRID_UNCERTAINTY_SOURCES,
        )
        if merged_path.exists() and (completed_full_group or not chunk_statuses):
            status = "completed"
            artifact = str(merged_path)
            if completed_full_group:
                group_hash, group_statuses = completed_full_group
                notes = (
                    "merged chunk artifact exists; "
                    f"{_completed_chunk_coverage(group_statuses, max_items)}; "
                    f"config_hash={group_hash}; grid_complete"
                )
            else:
                notes = "merged chunk artifact exists; no chunk status metadata found"
        elif merged_path.exists() and chunk_statuses:
            status = "partial"
            artifact = str(merged_path)
            notes = (
                "merged chunk artifact exists but evidence is incomplete; "
                f"{chunk_coverage}; {_chunk_grid_notes(chunk_statuses)}"
            )
        elif (
            smoke_merged_path.exists()
            and _chunk_coverage_complete(smoke_chunk_statuses, max_items)
            and smoke_grid_complete
        ):
            status = "smoke_completed"
            artifact = str(smoke_merged_path)
            notes = f"smoke merged artifact exists; {smoke_chunk_coverage}; smoke_grid_complete"
        elif max_items in current_scales:
            status = "completed"
            artifact = "reports/tables/m5_scale_stability.csv"
            notes = "current committed scale table includes this max_items value"
        elif _has_completed_chunk(chunk_statuses):
            status = "partial"
            artifact = str(artifact_dir / "runs" / f"max_items_{max_items}")
            notes = _status_notes(chunk_statuses)
        elif _has_completed_chunk(smoke_chunk_statuses):
            status = "partial"
            artifact = str(artifact_dir / "runs" / SMOKE_GRID_MODE / f"max_items_{max_items}")
            notes = _status_notes(smoke_chunk_statuses)
        elif _has_failed_or_running_chunk(chunk_statuses + smoke_chunk_statuses):
            status = "blocked"
            artifact = str(artifact_dir / "runs" / f"max_items_{max_items}")
            notes = _status_notes(chunk_statuses + smoke_chunk_statuses)
        else:
            status = "not_run"
            notes = "no chunk or merged artifact found"
        records.append(
            {
                "max_items": int(max_items),
                "status": status,
                "artifact": artifact,
                "notes": notes,
            }
        )
    return pd.DataFrame(records).sort_values("max_items").reset_index(drop=True)


def get_or_build_forecast_cache(
    *,
    cache_dir: Path,
    max_items: int,
    chunk_index: int,
    build_forecasts: Callable[[], pd.DataFrame],
    resume: bool,
    expected_uncertainty_sources: Sequence[str] | None = None,
    grid_mode: str = FULL_GRID_MODE,
    config_hash: str = LEGACY_CONFIG_HASH,
) -> pd.DataFrame:
    """Load cached forecast rows when available; otherwise build and persist them."""
    combined_path = _combined_forecast_cache_path(
        cache_dir,
        max_items,
        chunk_index,
        grid_mode=grid_mode,
        config_hash=config_hash,
    )
    if resume and combined_path.exists():
        cached = _read_forecast_cache(combined_path)
        if _forecast_cache_has_uncertainty_sources(
            cached,
            expected_uncertainty_sources=expected_uncertainty_sources,
        ):
            return cached

    forecasts = build_forecasts().copy()
    combined_path.parent.mkdir(parents=True, exist_ok=True)
    forecasts.to_csv(combined_path, index=False)
    _write_forecast_cache_splits(
        forecasts=forecasts,
        cache_dir=cache_dir,
        max_items=max_items,
        chunk_index=chunk_index,
        grid_mode=grid_mode,
        config_hash=config_hash,
    )
    return forecasts


def _write_forecast_cache_splits(
    *,
    forecasts: pd.DataFrame,
    cache_dir: Path,
    max_items: int,
    chunk_index: int,
    grid_mode: str,
    config_hash: str,
) -> None:
    if "forecast_uncertainty_source" not in forecasts.columns:
        return
    if grid_mode == FULL_GRID_MODE and config_hash == LEGACY_CONFIG_HASH:
        root = cache_dir / "uncertainty" / f"max_items_{max_items}" / f"chunk_{chunk_index:03d}"
    else:
        root = (
            cache_dir
            / "uncertainty"
            / grid_mode
            / f"max_items_{max_items}"
            / f"config_{config_hash}"
            / f"chunk_{chunk_index:03d}"
        )
    root.mkdir(parents=True, exist_ok=True)
    for source, group in forecasts.groupby("forecast_uncertainty_source", sort=True):
        group.to_csv(root / f"{source}.csv", index=False)


def _combined_forecast_cache_path(
    cache_dir: Path,
    max_items: int,
    chunk_index: int,
    grid_mode: str,
    config_hash: str,
) -> Path:
    if grid_mode == FULL_GRID_MODE and config_hash == LEGACY_CONFIG_HASH:
        return cache_dir / "forecasts" / f"max_items_{max_items}" / f"chunk_{chunk_index:03d}.csv"
    return (
        cache_dir
        / "forecasts"
        / grid_mode
        / f"max_items_{max_items}"
        / f"config_{config_hash}"
        / f"chunk_{chunk_index:03d}.csv"
    )


def _read_forecast_cache(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    if "date" in frame.columns:
        frame["date"] = frame["date"].astype(str)
    return frame


def _forecast_cache_has_uncertainty_sources(
    forecasts: pd.DataFrame,
    expected_uncertainty_sources: Sequence[str] | None,
) -> bool:
    if not expected_uncertainty_sources:
        return True
    if "forecast_uncertainty_source" not in forecasts.columns:
        return False
    observed = set(forecasts["forecast_uncertainty_source"].dropna().astype(str).unique())
    return set(map(str, expected_uncertainty_sources)) <= observed


def simulation_summary_cache_key(
    *,
    max_items: int,
    chunk_index: int,
    forecast_model: str,
    uncertainty_source: str,
    lead_time_days: int,
    cost_scenario: str,
    policy_name: str,
    horizon_days: int,
    split_id: str,
    config_hash: str,
    grid_mode: str,
) -> str:
    """Return a stable cache key for one Phase 8 simulation-summary slice."""
    payload = {
        "max_items": int(max_items),
        "chunk_index": int(chunk_index),
        "forecast_model": str(forecast_model),
        "uncertainty_source": str(uncertainty_source),
        "lead_time_days": int(lead_time_days),
        "cost_scenario": str(cost_scenario),
        "policy_name": str(policy_name),
        "horizon_days": int(horizon_days),
        "split_id": str(split_id),
        "config_hash": str(config_hash),
        "grid_mode": str(grid_mode),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:24]


def write_simulation_summary_cache(
    *,
    cache_dir: Path,
    cache_key: str,
    summary_rows: pd.DataFrame,
) -> Path:
    """Write cacheable simulation-summary rows for future Phase 8 reuse."""
    path = cache_dir / "simulation_summaries" / f"{cache_key}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    summary_rows.to_csv(path, index=False)
    return path


def read_simulation_summary_cache(path: Path) -> pd.DataFrame:
    """Read cached simulation-summary rows."""
    return pd.read_csv(path)


def cache_phase8_simulation_summaries(
    *,
    cache_dir: Path,
    rows: pd.DataFrame,
    max_items: int,
    chunk_index: int,
    horizon_days: int,
    split_id: str,
    config_hash: str,
    grid_mode: str,
) -> list[Path]:
    """Persist one cache artifact per result-affecting Phase 8 summary slice."""
    required = {
        "model",
        "forecast_uncertainty_source",
        "lead_time_days",
        "scenario",
        "policy",
    }
    missing = required - set(rows.columns)
    if missing:
        raise ValueError(f"simulation summary rows missing cache key columns: {sorted(missing)}")

    paths = []
    for _, row in rows.iterrows():
        cache_key = simulation_summary_cache_key(
            max_items=max_items,
            chunk_index=chunk_index,
            forecast_model=str(row["model"]),
            uncertainty_source=str(row["forecast_uncertainty_source"]),
            lead_time_days=int(row["lead_time_days"]),
            cost_scenario=str(row["scenario"]),
            policy_name=str(row["policy"]),
            horizon_days=horizon_days,
            split_id=split_id,
            config_hash=config_hash,
            grid_mode=grid_mode,
        )
        paths.append(
            write_simulation_summary_cache(
                cache_dir=cache_dir,
                cache_key=cache_key,
                summary_rows=pd.DataFrame([row.to_dict()]),
            )
        )
    return paths


def phase8_config_hash(payload: Mapping[str, object] | dict[str, object]) -> str:
    """Hash the relevant Phase 8 config fields that affect simulation outputs."""
    encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:24]


def _chunk_config_payload(config: Phase8ChunkConfig) -> dict[str, object]:
    payload = asdict(config)
    for key in ["artifact_dir", "cache_dir", "profile_output"]:
        payload[key] = str(payload[key])
    payload["item_start"] = config.item_start
    payload["item_end"] = config.item_end
    return payload


def _read_status(path: Path) -> dict[str, object]:
    if not path.exists():
        return {"status": "missing", "failure_reason": "missing status.json"}
    return json.loads(path.read_text(encoding="utf-8"))


def _chunk_statuses(
    artifact_dir: Path,
    max_items: int,
    grid_mode: str = FULL_GRID_MODE,
    config_hash: str | None = None,
) -> list[dict[str, object]]:
    return [
        _read_status(path / "status.json")
        for path in _chunk_dirs(
            artifact_dir,
            max_items,
            grid_mode=grid_mode,
            config_hash=config_hash,
        )
    ]


def _chunk_dirs(
    artifact_dir: Path,
    max_items: int,
    grid_mode: str,
    config_hash: str | None,
) -> list[Path]:
    roots = []
    if config_hash:
        roots.append(
            artifact_dir / "runs" / grid_mode / f"max_items_{max_items}" / f"config_{config_hash}"
        )
    else:
        roots.extend(
            sorted((artifact_dir / "runs" / grid_mode / f"max_items_{max_items}").glob("config_*"))
        )
    if grid_mode == FULL_GRID_MODE and (not config_hash or config_hash == LEGACY_CONFIG_HASH):
        roots.append(artifact_dir / "runs" / f"max_items_{max_items}")

    chunk_dirs: list[Path] = []
    for root in roots:
        chunk_dirs.extend(sorted(root.glob("chunk_*")))
    return chunk_dirs


def _merged_scale_path(artifact_dir: Path, max_items: int, grid_mode: str) -> Path:
    suffix = "_smoke" if grid_mode == SMOKE_GRID_MODE else ""
    return artifact_dir / "merged" / f"m5_scale_stability_{max_items}{suffix}.csv"


def _has_completed_chunk(statuses: Iterable[dict[str, object]]) -> bool:
    return any(status.get("status") == "completed" for status in statuses)


def _has_failed_or_running_chunk(statuses: Iterable[dict[str, object]]) -> bool:
    return any(status.get("status") in {"failed", "running", "pending"} for status in statuses)


def _status_notes(statuses: list[dict[str, object]]) -> str:
    if not statuses:
        return "no chunk status found"
    counts = pd.Series([status.get("status", "unknown") for status in statuses]).value_counts()
    parts = [f"{status}={count}" for status, count in counts.sort_index().items()]
    parts.append(_completed_chunk_coverage(statuses, _max_items_from_statuses(statuses)))
    reasons = [
        str(status.get("failure_reason")) for status in statuses if status.get("failure_reason")
    ]
    if reasons:
        parts.append("; ".join(reasons))
    return ", ".join(parts)


def _chunk_coverage_complete(statuses: list[dict[str, object]], max_items: int) -> bool:
    if not statuses:
        return True
    intervals = sorted(
        (
            int(status.get("item_start", 0)),
            int(status.get("item_end", 0)),
        )
        for status in statuses
        if status.get("status") == "completed"
    )
    cursor = 0
    for start, end in intervals:
        if start > cursor:
            return False
        cursor = max(cursor, end)
        if cursor >= max_items:
            return True
    return False


def _completed_chunk_status_group(
    statuses: list[dict[str, object]],
    *,
    max_items: int,
    expected_lead_time_days_values: Sequence[int],
    expected_scenario_names: Sequence[str],
    expected_uncertainty_sources: Sequence[str],
) -> tuple[str, list[dict[str, object]]] | None:
    """Return a single config-hash group that fully covers the requested grid."""
    for config_hash, group in _chunk_statuses_by_config_hash(statuses).items():
        if _chunk_coverage_complete(group, max_items) and _chunk_grid_complete(
            group,
            expected_lead_time_days_values=expected_lead_time_days_values,
            expected_scenario_names=expected_scenario_names,
            expected_uncertainty_sources=expected_uncertainty_sources,
        ):
            return config_hash, group
    return None


def _chunk_statuses_by_config_hash(
    statuses: list[dict[str, object]],
) -> dict[str, list[dict[str, object]]]:
    groups: dict[str, list[dict[str, object]]] = {}
    for status in statuses:
        config_hash = str(status.get("config_hash") or LEGACY_CONFIG_HASH)
        groups.setdefault(config_hash, []).append(status)
    return groups


def _completed_chunk_coverage(statuses: list[dict[str, object]], max_items: int) -> str:
    covered = 0
    for start, end in _merged_completed_intervals(statuses):
        covered += max(end - start, 0)
    return f"covered_items={min(covered, max_items)}/{max_items}"


def _chunk_grid_complete(
    statuses: list[dict[str, object]],
    expected_lead_time_days_values: Sequence[int],
    expected_scenario_names: Sequence[str],
    expected_uncertainty_sources: Sequence[str],
) -> bool:
    if not statuses:
        return True
    completed = [status for status in statuses if status.get("status") == "completed"]
    return bool(completed) and all(
        _status_grid_complete(
            status,
            expected_lead_time_days_values=expected_lead_time_days_values,
            expected_scenario_names=expected_scenario_names,
            expected_uncertainty_sources=expected_uncertainty_sources,
        )
        for status in completed
    )


def _chunk_grid_notes(statuses: list[dict[str, object]]) -> str:
    lead_times, scenarios, uncertainty_sources = _completed_chunk_grid_values(statuses)
    incomplete_ranges = [
        f"{int(status.get('item_start', 0))}:{int(status.get('item_end', 0))}"
        for status in statuses
        if status.get("status") == "completed"
        and not _status_grid_complete(
            status,
            expected_lead_time_days_values=(1, 3, 7),
            expected_scenario_names=(
                "balanced",
                "high_stockout_penalty",
                "high_overstock_penalty",
            ),
            expected_uncertainty_sources=(
                "heuristic_point_envelope",
                "residual_calibrated_quantile",
                "split_conformal_interval",
            ),
        )
    ]
    incomplete_detail = (
        f", incomplete_chunk_ranges={incomplete_ranges}" if incomplete_ranges else ""
    )
    return (
        "grid_incomplete: "
        f"lead_times={sorted(lead_times)}, "
        f"scenarios={sorted(scenarios)}, "
        f"uncertainty_sources={sorted(uncertainty_sources)}"
        f"{incomplete_detail}"
    )


def _status_grid_complete(
    status: dict[str, object],
    expected_lead_time_days_values: Sequence[int],
    expected_scenario_names: Sequence[str],
    expected_uncertainty_sources: Sequence[str],
) -> bool:
    lead_times = {int(value) for value in status.get("lead_times", []) or []}
    scenarios = {str(value) for value in status.get("cost_scenarios", []) or []}
    uncertainty_sources = {str(value) for value in status.get("uncertainty_sources", []) or []}
    return (
        set(map(int, expected_lead_time_days_values)) <= lead_times
        and set(map(str, expected_scenario_names)) <= scenarios
        and set(map(str, expected_uncertainty_sources)) <= uncertainty_sources
    )


def _completed_chunk_grid_values(
    statuses: list[dict[str, object]],
) -> tuple[set[int], set[str], set[str]]:
    completed = [status for status in statuses if status.get("status") == "completed"]
    lead_times = {
        int(value) for status in completed for value in status.get("lead_times", []) or []
    }
    scenarios = {
        str(value) for status in completed for value in status.get("cost_scenarios", []) or []
    }
    uncertainty_sources = {
        str(value) for status in completed for value in status.get("uncertainty_sources", []) or []
    }
    return lead_times, scenarios, uncertainty_sources


def _merged_completed_intervals(statuses: list[dict[str, object]]) -> list[tuple[int, int]]:
    intervals = sorted(
        (
            int(status.get("item_start", 0)),
            int(status.get("item_end", 0)),
        )
        for status in statuses
        if status.get("status") == "completed"
    )
    merged: list[tuple[int, int]] = []
    for start, end in intervals:
        if not merged or start > merged[-1][1]:
            merged.append((start, end))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
    return merged


def _max_items_from_statuses(statuses: list[dict[str, object]]) -> int:
    for status in statuses:
        if "max_items" in status:
            return int(status["max_items"])
    return 0
