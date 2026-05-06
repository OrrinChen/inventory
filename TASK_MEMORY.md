# O1 Task Memory

## Latest Status

Current branch: `codex/financial-evidence-release-packaging`
Latest baseline commit before this update: `75a1f3a feat: complete expanded 500-item Phase 8 evidence grid`
Current phase: MVP complete; all required and optional roadmap phases completed; Phase 8F 500-item expanded FOODS full-grid evidence refresh completed; final release packaging audit completed; S-level documentation polish completed; public reproduction polish completed
Main blocker: no current Phase 8 scale blocker; remaining limitation is that 500 uses expanded FOODS departments and is still chunked simulated-cost evidence, not a monolithic full-M5 or true Walmart inventory-cost run
Next recommended action: keep resume claims scoped to chunked 500-item real-M5 evidence under simulated lead-time/cost assumptions, use `docs/s_case_study.md` as the concise public case study, and keep Phase 10B rolling validation/test decision-regret reported as a smaller separate local-M5 artifact; do not add Phase 18 or new feature scope

## Current Project State

Date initialized: 2026-04-30
Project folder: `/Users/orynwilder/Documents/New project 2/inventory`
Project identity: O1 Inventory
Project name: Decision-Focused Inventory Optimization under Uncertainty

This folder is the O1 project root. It now contains the Codex workflow skeleton, data foundation, deterministic forecast baselines, residual-calibrated quantile forecasts, split conformal interval forecasts, LightGBM point and quantile baseline code paths, lost-sales and backorder simulators, inventory policy layer, stress-test runners, the main RMSE-vs-inventory-cost experiment runner, decision-focused selection utilities, decision-regret utilities, Phase 10B rolling validation/test decision-regret utilities, a constrained replenishment optimizer, a calendar-regime stress evaluator, a bootstrap stability evaluator, a rolling-horizon deployment simulator, a final report builder, Phase 8 scale-stability evidence tooling, Phase 8C runtime hotspot and scaling-readiness tooling, Phase 8D bounded smoke-grid scaling probe tooling, a Phase 9 LightGBM decision report path, a Phase 10 decision-regret report path, a Phase 11 constrained-replenishment report path, a Phase 12 fulfillment-mode comparison report path, a Phase 13 calendar-regime stress report path, a Phase 14 bootstrap robustness report path, a Phase 15 final evidence package runner with manifest artifacts, Phase 16 resume/interview closeout docs, and the selected Optional Phase 17 rolling-horizon extension.

## Evidence Refresh / Empirical Closeout

### 2026-05-06 Public Reproduction Polish

Commit: this milestone commit, `docs: clarify O1 public reproduction path`

What changed:

- Added the rank-disagreement image directly to the README first screen.
- Split README reproduction guidance into a lightweight synthetic path and an optional local-M5
  path for ignored raw CSV inputs.
- Tightened the primary resume bullet to lead with M5 retail demand and chunked 500-item
  expanded-FOODS evidence while preserving scenario-based simulated cost wording.
- Added a docs regression test covering the README public reproduction boundary.

Known limitations:

- This is documentation-only polish; no algorithms, reports, or 500-item evidence were rerun.
- M5 raw CSVs remain local ignored inputs and are not distributed with the repo.

Validation:

- `python3 -m pytest tests/test_phase16_closeout_docs.py -q` passed with 6 tests.
- `python3 -m pytest -q` passed with 129 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- .` passed.
- `git status --short -- data/raw/m5` produced no tracked raw-data changes.

### 2026-05-06 S-Level Documentation Polish

Commit: this milestone commit, `docs: add S-level O1 case study`

What changed:

- Added `docs/s_case_study.md` as a concise public-facing case study titled
  "When Better Forecasts Make Worse Inventory Decisions."
- Put the rank-disagreement visual first in the S case study with
  `../artifacts/plots/rmse_rank_vs_inventory_cost_rank.png`.
- Sharpened README framing to the question "Can the lowest-RMSE forecast still produce higher
  inventory cost?" and added the boundary statement "simulated inventory decision layer, not true
  retailer operations logs."
- Updated `docs/resume_bullets.md` so the primary bullet leads with 500-item expanded-FOODS M5
  evidence while keeping scenario-based simulated cost wording.

Known limitations:

- This is a documentation and packaging polish only; no algorithms, experiments, or Phase 8
  evidence were changed.
- The 500 evidence remains chunked expanded-FOODS simulated-cost evidence, not a monolithic full-M5
  or true Walmart inventory-cost run.

Validation:

- `python3 -m pytest tests/test_phase16_closeout_docs.py -q` passed with 5 tests.
- `python3 -m pytest tests/test_final_evidence_package.py -q` passed with 3 tests.
- `python3 -m pytest -q` passed with 128 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- .` passed.
- `git status --short -- data/raw/m5` produced no tracked raw-data changes.

### 2026-05-06 Final Release Audit and Resume Packaging Freeze

Commit: this milestone commit, `docs: finalize O1 release packaging`

What changed:

- Audited README, ROADMAP, RUNBOOK, VALIDATION, TASK_MEMORY, reports, docs, and
  `artifacts/manifest.json` for claim consistency.
- Updated release-facing docs so resume claims focus on chunked 500-item expanded-FOODS simulated
  evidence instead of production or true Walmart inventory-cost claims.
- Updated `docs/resume_bullets.md`, `docs/project_one_pager.md`, and `docs/case_study.md` to
  state that the 500-item evidence is chunked, uses `FOODS_1/FOODS_2/FOODS_3` for
  `CA_1/CA_2/CA_3`, and that rolling validation/test regret is a smaller separate local-M5
  artifact.
- Updated final-package manifest generation so `artifacts/manifest.json` records the 500-item
  expanded-FOODS full-grid artifact as the formal Phase 8 source and keeps the 250 smoke-grid probe
  separate.
- Refreshed `reports/m5_scale_stability_report.md` from existing merged 500-item chunks and
  refreshed `reports/phase8_runtime_report.md` from existing profile artifacts.
- Refreshed the final evidence package with
  `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml`.

Known limitations:

- The 500 evidence is chunked expanded-FOODS simulated-cost evidence, not a monolithic full-M5 run.
- Inventory costs remain simulated scenario outcomes under configurable lead-time and cost
  assumptions, not true Walmart replenishment logs.
- Phase 10B rolling validation/test decision regret remains a smaller separate local-M5 artifact;
  same-surface decision regret is refreshed from the formal 500-item Phase 8 table.
- The runtime benchmark remains a small fixture benchmark, not full-M5 runtime proof.

Validation:

- `python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables`
- `python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv`
- `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml`
- `python3 -m pytest tests/test_phase16_closeout_docs.py -q`
- `python3 -m pytest -q` passed with 127 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- .` passed.
- `git status --short -- data/raw/m5` produced no tracked raw-data changes.

### 2026-05-05 Phase 8F 500-Item Expanded FOODS Full-Grid Evidence Refresh

Commit: this milestone commit, `feat: complete expanded 500-item Phase 8 evidence grid`

What changed:

- Attempted the default `max_items=500` full-grid run under the historical `FOODS_1` / `CA_1-CA_3` scope.
- Confirmed the historical `FOODS_1` scope cannot produce a true 500-item chunk set because it has fewer than 500 unique items; the default path completed only chunks 0-4 and chunk 5 selected no items.
- Added artifact-safety code so non-default full-grid subsets use config-hash-separated chunk/cache paths instead of the legacy FOODS_1 path.
- Added tests to ensure config-hash-separated chunks are not merged with legacy chunks and that evidence status cannot mark mixed config-hash chunks as completed.
- Completed ten real-M5 500-item full-grid chunks using `FOODS_1/FOODS_2/FOODS_3` within `FOODS` and stores `CA_1/CA_2/CA_3`.
- Merged chunks into `artifacts/phase8_scale/merged/m5_scale_stability_500.csv`.
- Refreshed the formal Phase 8 report, same-surface decision regret, final PNG plots, runtime report, report-table archives, and final evidence-package manifest from the 500-item full-grid artifact.

Run commands:

- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 0 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 1 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 2 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 3 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 4 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 5 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 6 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 7 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 8 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 9 --resume`
- `python3 -m src.evaluation.scale_stability --merge-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3`
- `python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables`
- `python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv`
- `python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots`
- `python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv`
- `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml`

Evidence status:

- Formal Phase 8 table: `reports/tables/m5_scale_stability.csv`, 3240 rows, `max_items=[500]`.
- 500 full-grid artifact: `artifacts/phase8_scale/merged/m5_scale_stability_500.csv`, 3240 rows, `lead_time_days=[1, 3, 7]`, scenarios `balanced`, `high_stockout_penalty`, and `high_overstock_penalty`, uncertainty sources `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval`.
- Completed 500 chunks: `artifacts/phase8_scale/runs/full/max_items_500/config_7bee1630b51d247a70870cb5/chunk_000` through `chunk_009`, all status `completed`, each with 324 scale rows.
- Formal evidence status now shows `100=completed`, `250=completed`, and `500=completed`.
- Same-surface decision-regret table: `reports/tables/selection_regret.csv`, 9 rows, `max_items=[500]`.

Runtime notes:

- The 500 expanded run is slower than the historical FOODS_1-only chunks because it uses all FOODS departments.
- Completed 500 chunk `simulate_policy` stage sums:
  - chunk 000: `1818.53s`
  - chunk 001: `1194.60s`
  - chunk 002: `1145.72s`
  - chunk 003: `1169.44s`
  - chunk 004: `1169.18s`
  - chunk 005: `1160.40s`
  - chunk 006: `1168.25s`
  - chunk 007: `1172.99s`
  - chunk 008: `1166.29s`
  - chunk 009: `1167.05s`

Known limitations:

- The 500 result is chunked and expanded within FOODS departments; it is not a monolithic full-M5 run.
- The 500 run broadens scope from the historical `FOODS_1` 100/250 artifacts to `FOODS_1/FOODS_2/FOODS_3` because `FOODS_1` alone cannot support 500 unique items.
- Decision regret from `reports/decision_regret_report.md` remains a same-surface selection analysis over refreshed decision-evidence rows; Phase 10B rolling validation/test remains separate and smaller.
- Inventory costs remain simulated scenario outcomes under configurable lead-time and cost assumptions, not true Walmart replenishment logs.

### 2026-05-05 Phase 8E 250-Item Full-Grid Evidence Refresh

Commit: this milestone commit, `feat: complete 250-item Phase 8 evidence grid`

What changed:

- Completed five real-M5 250-item full-grid chunks using `chunk_size=50`.
- Merged chunks into `artifacts/phase8_scale/merged/m5_scale_stability_250.csv`.
- Refreshed the formal Phase 8 report and source tables from the 250-item full-grid artifact.
- Refreshed same-surface decision regret and final PNG plots from completed full-grid evidence only.
- Updated the final evidence-package manifest logic so the formal full-grid source advances from 100 to 250 when `m5_scale_stability_250.csv` exists.
- Kept the earlier 250 smoke artifact separate at `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`; it is now superseded by full-grid 250 evidence and still excluded from formal reports by default.

Run commands:

- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 0 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 1 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 2 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 3 --resume`
- `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 4 --resume`
- `python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250`
- `python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 250 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables`
- `python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv`
- `python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots`
- `python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv`

Evidence status:

- Formal Phase 8 table: `reports/tables/m5_scale_stability.csv`, 1620 rows, `max_items=[250]`.
- 250 full-grid artifact: `artifacts/phase8_scale/merged/m5_scale_stability_250.csv`, 1620 rows, `lead_time_days=[1, 3, 7]`, scenarios `balanced`, `high_stockout_penalty`, and `high_overstock_penalty`, uncertainty sources `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval`.
- Completed 250 chunks: `chunk_000` through `chunk_004`, all status `completed`, each with 324 scale rows.
- Chunked row semantics: `max_items=250` records configured total item coverage; most chunks record `item_count=50`, and the last chunk can be smaller depending on available item/category/store filtering.
- 250 smoke artifact: `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`, retained as separated runtime/plumbing probe and excluded from formal evidence by default.
- 500 full-grid artifact: not present; `500` remains `not_run`.
- Same-surface decision-regret table: `reports/tables/selection_regret.csv`, 9 rows, `max_items=[250]`.

Runtime notes:

- Existing chunk profiles show the simulator stage remains the bottleneck.
- Stage sums by completed 250 chunk:
  - chunk 000: `simulate_policy=2241.88s`, `build_forecasts=161.32s`, `load_m5_subset=46.07s`.
  - chunk 001: `simulate_policy=1377.73s`, `build_forecasts=90.20s`, `load_m5_subset=32.15s`.
  - chunk 002: `simulate_policy=1657.19s`, `build_forecasts=95.34s`, `load_m5_subset=30.54s`.
  - chunk 003: `simulate_policy=1814.29s`, `build_forecasts=68.03s`, `load_m5_subset=19.30s`.
  - chunk 004: `simulate_policy=443.29s`, `build_forecasts=25.94s`, `load_m5_subset=21.06s`.

Known limitations:

- 500-item full-grid evidence has not been run.
- The 250 evidence is chunked, not one monolithic full-M5 run.
- Decision regret from `reports/decision_regret_report.md` remains a same-surface selection analysis over refreshed decision-evidence rows; Phase 10B rolling validation/test remains separate and smaller.
- Inventory costs remain simulated scenario outcomes under configurable lead-time and cost assumptions, not true Walmart replenishment logs.

### 2026-05-05 Phase 10B Rolling Validation/Test Decision Regret

Commit: pending

What changed:

- Added `src/evaluation/rolling_decision_regret.py` with a rolling validation/test decision-regret pipeline.
- Added long-form selection rows for `select_by_rmse`, `select_by_pinball_loss`, `select_by_quantile_calibration_error`, `select_by_validation_inventory_cost`, and `oracle_best_test_cost`.
- The rolling table selects forecast-policy candidates on validation rows and evaluates the selected candidate on later test rows.
- Added `reports/rolling_decision_regret_report.md` and `reports/tables/rolling_decision_regret.csv` without overwriting the existing same-surface `reports/decision_regret_report.md`.
- Integrated the rolling report into `src/evaluation/run_all_reports.py`, `artifacts/manifest.json`, and final report-table archives.
- Added fixture-backed tests in `tests/test_rolling_decision_regret.py` so CI does not require raw M5 CSVs.

Evidence status:

- Local real-M5 rolling artifact: `reports/tables/rolling_decision_regret.csv`, 10 rows.
- Scope: `max_items=[20]`, `lead_time_days=[1]`, scenarios `balanced` and `high_stockout_penalty`.
- Validation window: `2016-02-29` to `2016-03-27`.
- Test window: `2016-03-28` to `2016-04-24`.
- Same-surface report remains separate: `reports/decision_regret_report.md` and `reports/tables/selection_regret.csv`.
- Phase 8 formal evidence remains 100-item full-grid only; the 250-item smoke-grid artifact is not used as formal full-grid evidence.

Validation so far:

- `python3 -m pytest tests/test_rolling_decision_regret.py -q` passed with 4 tests.
- `python3 -m pytest tests/test_final_evidence_package.py tests/test_rolling_decision_regret.py -q` passed with 7 tests.
- `python3 -m src.evaluation.rolling_decision_regret --real-m5 --max-items 20 --lead-time-days 1 --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv` passed.
- `python3 -m pytest -q` passed with 123 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- .` passed.
- `git status --short -- data/raw/m5` returned no rows.
- `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml` passed and refreshed `artifacts/manifest.json`.

Known limitations:

- The committed rolling artifact is a 20-item local-M5 run, not 100/250/500 full-grid evidence.
- The oracle is a retrospective test-window benchmark for regret calculation, not a deployable selector.
- Inventory costs remain simulated scenario outcomes, not true Walmart replenishment logs.

### 2026-05-05 Phase 8D 250-Item Smoke Evidence Probe

Commit: Phase 8D completion commit in this change set; see `git log -- inventory` after commit for the exact hash.

What changed:

- Added a bounded smoke-grid mode boundary for Phase 8 scale evidence: `grid_mode=smoke` with a config hash in chunk, forecast-cache, uncertainty-cache, and merged-artifact paths.
- Kept legacy/full-grid 100-item paths stable while separating smoke artifacts under `artifacts/phase8_scale/runs/smoke/max_items_250/config_4d4689f72983e977cd865516/`.
- Added smoke-specific merge output `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`; no full-grid `artifacts/phase8_scale/merged/m5_scale_stability_250.csv` exists.
- Extended report status handling with `smoke_completed`, so `reports/m5_scale_stability_report.md` now shows `100=completed`, `250=smoke_completed`, and `500=not_run`.
- Updated decision-regret real-evidence mode so smoke-grid rows are excluded from formal selection analysis by default.
- Updated Phase 8 runtime reporting to compare 100-item full-grid historical runtime, 250-item smoke-grid actual runtime, and the small fixture benchmark.
- Added tests for smoke/full cache separation, smoke-specific merge output, status reporting, and decision-regret formal-evidence filtering.

Run commands and artifacts:

- Ran five bounded 250-item smoke chunks with default `chunk_size=50`:
  - `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 0 --resume`
  - `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 1 --resume`
  - `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 2 --resume`
  - `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 3 --resume`
  - `python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 4 --resume`
- Merged smoke chunks with `python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250 --smoke-grid`.
- Refreshed formal scale report from completed 100-item full-grid chunks with `python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables`.
- Refreshed decision regret from formal evidence only with `python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv`.
- Refreshed final plots from formal evidence only with `python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots`.
- Refreshed runtime artifacts with `python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv`.

Evidence status:

- Formal Phase 8 table: `reports/tables/m5_scale_stability.csv`, 1296 rows, `max_items=[100]`.
- 250 smoke artifact: `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`, 60 rows, `max_items=[250]`, `grid_mode=["smoke"]`.
- Full 250 artifact: not present. `artifacts/phase8_scale/merged/m5_scale_stability_250.csv` is intentionally absent.
- Decision-regret table: `reports/tables/selection_regret.csv`, 9 rows, `max_items=[100]`; smoke rows are not included by default.
- Runtime hotspot table includes both `grid_mode=full` and `grid_mode=smoke`. The latest report records about 4132 seconds for the 100-item full-grid historical profile and about 442 seconds for the 250-item smoke-grid probe profile.

Known limitations:

- The 250-item result is a bounded smoke-grid probe only: `lead_time_days=[1]`, `scenario=[balanced]`, and `forecast_uncertainty_source=[split_conformal_interval]`.
- The smoke-grid probe validates larger-subset runtime and cache separation; it is not 250-item full-grid evidence.
- The fixture runtime benchmark is not full-M5 runtime proof.
- Decision regret remains a same-surface selection analysis over formal full-grid decision-evidence rows, not an independent rolling validation/test experiment.

### 2026-05-05 Phase 8C Simulation Runtime Reduction

Commit: `feat: add Phase 8C runtime scaling readiness`

What changed:

- Added `src/evaluation/phase8_runtime.py` to build `reports/phase8_runtime_report.md`, `reports/tables/phase8_runtime_hotspots.csv`, and `reports/tables/phase8_runtime_benchmark.csv`.
- Loaded existing Phase 8 chunk profile CSVs under `artifacts/phase8_scale/runs/` and inferred `chunk_index` from the chunk directory name.
- Added summary-only lost-sales simulation functions for Phase 8 chunks that avoid materializing daily trace rows when only policy summaries are needed.
- Kept `simulate_lost_sales` as the trace-producing correctness reference and added fixture equivalence tests for total cost, holding cost, stockout cost, fill rate, lost-sales units, and ending inventory.
- Added simulation-summary cache key helpers under `artifacts/cache/simulation_summaries/`. Cache keys include max_items, chunk_index, forecast model, uncertainty source, lead time, cost scenario, policy, horizon, split id, grid mode, and config hash.
- Updated the Phase 8 chunk runner to use `summary_only=True` for future chunks and to write cacheable simulation-summary artifacts. Existing 100-item evidence was not rerun.
- Integrated the Phase 8C runtime report into `artifacts/manifest.json` and final report-table archives.

Evidence status:

- `reports/tables/phase8_runtime_hotspots.csv` has 56 hotspot rows from existing 100-item chunk profile artifacts.
- The profile represented in `reports/phase8_runtime_report.md` totals about 4132 seconds and is dominated by `simulate_policy` stages.
- The small fixture benchmark recorded a summary-only speedup over the trace-producing simulator path. Exact timing is machine-local and should be interpreted as a smoke benchmark, not a full-M5 runtime proof.
- 250-item and 500-item evidence remain `not_run`; Phase 8C does not claim new empirical evidence.

Validation so far:

- `python3 -m pytest tests/test_phase8_runtime.py tests/test_phase8_scale_runner.py tests/test_inventory_simulator.py -q` passed with 22 tests.
- `python3 -m pytest tests/test_main_experiment.py tests/test_final_evidence_package.py -q` passed with 7 tests.
- `python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv` passed.
- `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml` passed and refreshed `artifacts/manifest.json`.
- `python3 -m pytest -q` passed with 112 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- .` passed.
- `git status --short -- data/raw/m5` returned no rows.
- CLI help smoke checks passed for `src.evaluation.scale_stability`, `src.evaluation.decision_regret`, `src.evaluation.lightgbm_decision`, and `src.evaluation.phase8_runtime`.

Known limitations:

- Existing 100-item full-grid evidence was generated before the summary-only chunk path; the optimization is for future chunk runs.
- The runtime benchmark is a small fixture benchmark, not a measured 250/500 full-grid run.
- The simulation-summary cache helpers currently persist safe artifacts for future reuse; they do not overclaim an automatic 250/500 evidence completion.
- Decision regret remains a selection analysis over refreshed decision-evidence rows because Phase 8 does not yet contain a separate rolling validation/test split.

### 2026-05-04 100-Item Full-Grid Evidence Refresh

Commit: `feat: complete 100-item Phase 8 evidence grid`

What changed:

- Fixed forecast-cache resume behavior so a smoke-grid cache cannot be reused for a full-grid chunk when expected uncertainty sources are missing.
- Tightened evidence-status grid checks so a mixed full-grid/smoke-grid chunk set cannot be marked completed by unioning grid values across chunks.
- Added `--from-merged-chunks` to `src.evaluation.scale_stability` so formal reports can be regenerated from completed chunk artifacts instead of one-off scripts.
- Completed four 25-item chunks for the 100-item Phase 8 full grid: lead times `[1, 3, 7]`, scenarios `balanced`, `high_stockout_penalty`, `high_overstock_penalty`, and uncertainty sources `heuristic_point_envelope`, `residual_calibrated_quantile`, `split_conformal_interval`.
- Merged the chunks into `artifacts/phase8_scale/merged/m5_scale_stability_100.csv`.
- Refreshed `reports/m5_scale_stability_report.md` and `reports/tables/m5_scale_stability.csv` from merged chunk evidence.
- Regenerated `reports/decision_regret_report.md`, `reports/tables/selection_regret.csv`, final PNG plots, and `artifacts/manifest.json` from the refreshed 100-item evidence table.

Evidence status:

- Official Phase 8 report table: `reports/tables/m5_scale_stability.csv`, 1296 rows, `max_items=[100]`, `lead_time_days=[1, 3, 7]`, scenarios `balanced`, `high_overstock_penalty`, and `high_stockout_penalty`, uncertainty sources `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval`.
- Chunked 100-item report semantics: rows are chunk-level decision-evidence rows. `max_items=100` records configured total item coverage; `item_count=25` records the chunk item count.
- Evidence status table: `100=completed`, `250=not_run`, `500=not_run`.
- Decision-regret table: `reports/tables/selection_regret.csv`, 9 rows from refreshed 100-item decision-evidence rows.
- Runtime profile: each 25-item full-grid chunk took roughly 13-20 minutes of simulation-heavy wall time. The simulator stages dominate runtime, especially lead-time scenarios with 226800 daily simulation rows per lead-time slice.

Validation so far:

- `python3 -m pytest tests/test_phase8_scale_runner.py -q` passed with 10 tests after cache/grid guard fixes.
- `python3 -m pytest tests/test_scale_stability.py tests/test_phase8_scale_runner.py -q` passed with 14 tests after adding merged-chunk report tests.
- `python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100` passed.
- `python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables` passed.
- `python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv` passed.
- `python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots` passed.
- `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml` passed.

Known limitations:

- 250-item and 500-item Phase 8 evidence are not run. At the current runtime profile, they should not be attempted blindly in the same path.
- The current 100-item evidence is chunked, not a single monolithic 100-item simulator run.
- Decision regret remains a selection analysis over refreshed decision-evidence rows because Phase 8 does not yet contain a separate rolling validation/test split.
- Inventory costs remain simulated scenario outcomes from M5 demand, not true Walmart replenishment logs.

### 2026-05-04 Chunked Phase 8 Evidence Runner

Commit: `feat: add chunked Phase 8 evidence runner`

What changed:

- Added `src/evaluation/phase8_scale_runner.py` with chunk metadata, runtime profiling, forecast cache writes, chunk artifact writes, chunk merging, and evidence-status table construction.
- Extended `src/evaluation/scale_stability.py` with chunk execution flags: `--chunk-size`, `--chunk-index`, `--resume`, `--smoke-grid`, `--merge-chunks`, `--artifact-dir`, `--cache-dir`, and `--profile-output`.
- Fixed evidence-status reporting so a merged CSV does not count as complete unless completed chunks cover the requested item count and the expected lead-time/scenario/uncertainty grid.
- Added tests in `tests/test_phase8_scale_runner.py` for chunk writes, merges, cache behavior, runtime profiling, and partial-artifact status detection.
- Completed a 100-item smoke-grid run in four 25-item chunks and merged it into `artifacts/phase8_scale/merged/m5_scale_stability_100.csv`.
- Refreshed the official 20-item full-grid Phase 8 report and table after adding the evidence-status section. The report now marks the 100-item merged chunk artifact as `partial` with `grid_incomplete`; 250 and 500 remain `not_run`.
- Regenerated real-evidence decision regret from `reports/tables/m5_scale_stability.csv`.
- Regenerated four final PNG plots from the refreshed Phase 8 source table.
- Verified native LightGBM import on the current machine and regenerated `reports/lightgbm_decision_report.md` through the real-M5 path. No Homebrew installation was needed in this run because `/opt/homebrew/bin/brew` and `lightgbm` were already available.
- Refreshed `artifacts/manifest.json`, `artifacts/report_tables/`, and final plot artifacts with `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml`.

Evidence status:

- Official Phase 8 report table: `reports/tables/m5_scale_stability.csv`, 324 rows, `max_items=[20]`, `lead_time_days=[1, 3, 7]`, scenarios `balanced`, `high_overstock_penalty`, and `high_stockout_penalty`, uncertainty sources `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval`.
- Partial Phase 8 chunk artifact: `artifacts/phase8_scale/merged/m5_scale_stability_100.csv`, 48 rows, four completed chunks covering 100 configured items, but only `lead_time_days=[1]`, `scenario=[balanced]`, and `forecast_uncertainty_source=[split_conformal_interval]`.
- 250-item and 500-item Phase 8 chunk artifacts: not run.
- Decision-regret table: `reports/tables/selection_regret.csv`, 9 rows from refreshed real-evidence rows, not a separate rolling validation/test experiment.
- LightGBM report tables: `reports/tables/lightgbm_forecast_metrics.csv` has 7 model rows; `reports/tables/lightgbm_rmse_vs_inventory_cost.csv` has 84 decision rows for `lead_time_days=[3]` and all three cost scenarios.

Validation so far:

- `python3 -m pytest tests/test_lightgbm_forecasts.py -q` passed with 7 tests.
- `python3 -m pytest tests/test_phase8_scale_runner.py tests/test_scale_stability.py tests/test_decision_regret.py tests/test_final_evidence_package.py -q` passed with 20 tests.
- `python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100` wrote `artifacts/phase8_scale/merged/m5_scale_stability_100.csv`.
- `python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv` passed.
- `python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots` wrote the four PNG plot artifacts.
- `python3 -m src.evaluation.lightgbm_decision --real-m5 --max-items 20 --lead-time-days 3 --output reports/lightgbm_decision_report.md --table-dir reports/tables` passed.
- `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml` passed.

Known limitations:

- The 100-item chunk artifact is smoke-grid partial evidence only; it must not be described as the full Phase 8 100-item run.
- The full `100/250/500` evidence refresh across three lead times, three cost scenarios, and three uncertainty sources remains pending.
- Decision regret remains a selection analysis over refreshed decision-evidence rows because Phase 8 does not yet contain a separate rolling validation/test split.
- Inventory costs remain simulated scenario outcomes from M5 demand, not true Walmart replenishment logs.

### 2026-05-03 Evidence Refresh

Commit: `feat: refresh O1 empirical evidence`

What changed:

- Added real-evidence decision-regret mode that reads `reports/tables/m5_scale_stability.csv` and builds `reports/decision_regret_report.md` plus `reports/tables/selection_regret.csv` from the refreshed Phase 8 table.
- Preserved pinball-loss columns in the Phase 8 scale-stability detail table so RMSE, pinball, calibration, and downstream decision-cost selectors can be compared.
- Added a native local-M5 LightGBM report path to `src/evaluation/lightgbm_decision.py`.
- Installed local runtime dependencies required for native LightGBM on this machine: `/opt/homebrew/bin/brew install libomp` and `python3 -m pip install 'scikit-learn>=1.2'`.
- Regenerated `reports/lightgbm_decision_report.md` with native LightGBM on a 20-item / 3-store local M5 subset.
- Added final PNG plot generation from the Phase 8 source table and wrote four plots under `artifacts/plots/`.
- Updated README, RUNBOOK, VALIDATION, and report text so the current evidence is framed as refreshed bounded real-M5 evidence, not a full 100/250/500 study.

Evidence refresh attempts:

- 2026-05-03: attempted full Phase 8 `--max-items 100` run with lead times `[1, 3, 7]`, cost scenarios `balanced`, `high_stockout_penalty`, and `high_overstock_penalty`, and all three uncertainty sources. The process stayed CPU-active but was stopped after about 20 minutes before writing an artifact.
- 2026-05-03: reran the official bounded 20-item / 3-store Phase 8 artifact with the refreshed table schema. Output rows: 324. `max_items=[20]`, `lead_time_days=[1, 3, 7]`, scenarios are `balanced`, `high_overstock_penalty`, and `high_stockout_penalty`; uncertainty sources are `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval`.
- 2026-05-03: generated real-evidence selection analysis from the refreshed Phase 8 table. Output rows: 9, grouped by `max_items`, `lead_time_days`, and `scenario`.
- 2026-05-03: generated final PNG plots:
  - `artifacts/plots/rmse_rank_vs_inventory_cost_rank.png`
  - `artifacts/plots/rank_disagreement_by_lead_time.png`
  - `artifacts/plots/cost_regret_by_uncertainty_source.png`
  - `artifacts/plots/stockout_cost_vs_fill_rate.png`

Validation:

- 2026-05-03: focused red run failed as expected because new real-evidence and plot functions did not exist.
- 2026-05-03: focused green run passed: `python3 -m pytest tests/test_scale_stability.py tests/test_decision_regret.py tests/test_lightgbm_forecasts.py tests/test_plot_artifacts.py tests/test_final_evidence_package.py -q`.
- 2026-05-03: `python3 -m src.forecasting.lightgbm_models --check-dependency` passed after installing `libomp` and `scikit-learn`.
- 2026-05-03: `python3 -m pytest -q` passed with 93 tests.
- 2026-05-03: `python3 -m ruff check .` passed.
- 2026-05-03: `python3 -m ruff format --check .` passed with 66 files already formatted.
- 2026-05-03: focused validation passed for `tests/test_scale_stability.py`, `tests/test_decision_regret.py`, `tests/test_lightgbm_forecasts.py`, `tests/test_plot_artifacts.py`, and `tests/test_final_evidence_package.py`.
- 2026-05-03: CLI smoke checks passed for `src.evaluation.scale_stability --help`, `src.evaluation.decision_regret --help`, `src.evaluation.lightgbm_decision --help`, `src.reports.plots --help`, `src.forecasting.lightgbm_models --check-dependency`, `src.reports.plots`, and `src.evaluation.run_all_reports --config configs/final_o1.yaml`.
- 2026-05-03: artifact checks confirmed `reports/tables/m5_scale_stability.csv` has `max_items=[20]` and `pinball_loss_q_0.80`, `reports/tables/selection_regret.csv` has 9 real-evidence rows, and all four PNG plot files have valid PNG headers.

Known limitations:

- The committed Phase 8 artifact still records `max_items=[20]`; the full `100/250/500` evidence refresh remains pending runner optimization or a longer runtime window.
- The real-evidence decision-regret artifact is a selection analysis over one refreshed evidence surface, not a separate rolling validation/test split.
- Inventory costs remain simulated scenario outcomes from M5 demand, not true Walmart replenishment logs.

## Completed Phases

### Phase 0: Planning and Workflow Skeleton

Commit: not committed yet
What changed:

- Created `ROADMAP.md`.
- Created `TASK_MEMORY.md`.
- Created `AGENTS.md`.
- Created `VALIDATION.md`.
- Created `RUNBOOK.md`.

Validation:

- 2026-04-30: docs-only workflow validation passed.
- Ran `git diff --check`.
- Confirmed `AGENTS.md`, `ROADMAP.md`, `TASK_MEMORY.md`, `VALIDATION.md`, and `RUNBOOK.md` are present and non-empty.
- Confirmed no trailing whitespace in project Markdown files.

Known limitations:

- No M5 data path is configured yet.
- The main experiment runner does not exist yet.

### Phase 1: Data Foundation

Commit: `feat: scaffold O1 data foundation`
What changed:

- Created `pyproject.toml` with runtime, dev, forecast, and reporting dependency groups.
- Created `.gitignore` to keep raw data, generated data, and Python caches out of git.
- Created `README.md` with project framing, local M5 data layout, and validation commands.
- Created `configs/data_subset.yaml` for the first M5 subset and rolling split defaults.
- Created `src/data/m5_loader.py` for M5 CSV loading, YAML config parsing, item-store long demand construction, and CLI preview.
- Created `src/data/calendar_features.py` for safe current-date calendar features.
- Created `src/data/price_features.py` for current and lagged price features without future backfill.
- Created `src/data/hierarchy.py` for deterministic subset filtering and aggregation.
- Created `src/data/split.py` for reproducible rolling train / validation / test windows and CLI preview.
- Created `tests/test_no_forecast_leakage.py` with synthetic M5-shaped fixtures.

Validation:

- 2026-04-30: TDD red run failed as expected because `src.data.m5_loader` did not exist yet.
- 2026-04-30: `python3 -m pytest tests/test_no_forecast_leakage.py -q` passed with 5 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 5 tests.
- 2026-04-30: `python3 -m src.data.m5_loader --help` exited 0.
- 2026-04-30: `python3 -m src.data.split --help` exited 0.
- 2026-04-30: `python3 -m ruff check .` passed.
- 2026-04-30: `git diff --check` passed before staging.
- 2026-04-30: Markdown and source trailing-whitespace scan returned no findings.

Known limitations:

- Real M5 CSVs are not present under `data/raw/m5`, so Phase 1 has not been smoke-tested against the full dataset.
- The loader intentionally does not backfill missing prices from future weeks.
- Demand-derived intermittent features are lagged rolling features only; full-series sparsity labels are intentionally not used as model features.

### Phase 2: Deterministic Forecast Baselines

Commit: `feat: add O1 forecast baselines`
What changed:

- Created `configs/forecast_models.yaml` for deterministic baseline defaults and deferred probabilistic models.
- Created `src/forecasting/common.py` with shared forecast validation and future-row schema helpers.
- Created `src/forecasting/naive.py` for last-observed-value forecasts.
- Created `src/forecasting/seasonal_naive.py` for leak-safe seasonal forecasts with recursive fallback beyond one season.
- Created `src/forecasting/moving_average.py` for lagged moving-average forecasts.
- Created `src/evaluation/forecast_metrics.py` for RMSE, MAE, WAPE, sMAPE, pinball loss, and id/date-aligned point forecast evaluation.
- Created `tests/test_forecast_baselines.py` covering no-future-demand behavior, 28-day output generation, and metric alignment.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for Phase 2 status and checks.

Validation:

- 2026-04-30: TDD red run failed as expected because `src.evaluation.forecast_metrics` did not exist yet.
- 2026-04-30: Second TDD red run failed as expected because `evaluate_point_forecast` did not exist yet.
- 2026-04-30: `python3 -m pytest tests/test_forecast_baselines.py -q` passed with 8 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 13 tests.
- 2026-04-30: `python3 -m src.forecasting.naive --help` exited 0.
- 2026-04-30: `python3 -m src.forecasting.seasonal_naive --help` exited 0.
- 2026-04-30: `python3 -m src.forecasting.moving_average --help` exited 0.
- 2026-04-30: `python3 -m src.data.m5_loader --help` exited 0.
- 2026-04-30: `python3 -m src.data.split --help` exited 0.
- 2026-04-30: `python3 -m ruff check .` passed.
- 2026-04-30: `git diff --check -- inventory` and `git diff --cached --check -- inventory` passed.
- 2026-04-30: Markdown and source trailing-whitespace scan returned no findings.

Known limitations:

- LightGBM point and quantile forecasts are intentionally deferred until after the simulator MVP.
- Prediction interval coverage and calibration error are deferred until interval or quantile forecasts exist.
- Forecast tests use synthetic M5-shaped demand fixtures because real M5 CSVs are not configured locally.

### Phase 3: Lost-Sales Inventory Simulator

Commit: `feat: add O1 inventory simulator`
What changed:

- Created `configs/cost_scenarios.yaml` for balanced, high-stockout, and high-overstock simulated cost scenarios.
- Created `configs/inventory_policies.yaml` for initial simulator policy settings and lead-time scenarios.
- Created `src/inventory/cost_model.py` with `CostConfig` and simulation summary metrics.
- Created `src/inventory/lead_time.py` with an order pipeline for lead-time arrivals.
- Created `src/inventory/policies.py` with a minimal forecast order-up-to policy for simulator evaluation.
- Created `src/inventory/simulator.py` with lost-sales daily simulation, daily state trace, and multi-policy comparison.
- Created `src/evaluation/decision_metrics.py` as a decision-metric wrapper around inventory trace summaries.
- Created `tests/test_cost_model.py` and `tests/test_inventory_simulator.py`.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for Phase 3 status and checks.

Validation:

- 2026-04-30: TDD red run failed as expected because `src.inventory.cost_model` did not exist yet.
- 2026-04-30: `python3 -m pytest tests/test_cost_model.py tests/test_inventory_simulator.py -q` passed with 6 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 19 tests.
- 2026-04-30: `python3 -m src.data.m5_loader --help` exited 0.
- 2026-04-30: `python3 -m src.data.split --help` exited 0.
- 2026-04-30: `python3 -m src.forecasting.naive --help` exited 0.
- 2026-04-30: `python3 -m src.forecasting.seasonal_naive --help` exited 0.
- 2026-04-30: `python3 -m src.forecasting.moving_average --help` exited 0.
- 2026-04-30: `python3 -m src.inventory.simulator --help` exited 0.
- 2026-04-30: `python3 -m ruff check .` passed.
- 2026-04-30: `git diff --check -- inventory` passed.
- 2026-04-30: Markdown and source trailing-whitespace scan returned no findings.

Known limitations:

- Backorders are intentionally deferred; the simulator currently uses lost sales only.
- Simulator policies are now implemented in Phase 4; scenario runners and stress-test orchestration remain future work.
- Simulator tests use synthetic demand and forecast fixtures because real M5 CSVs are not configured locally.

### Phase 4: Inventory Policies

Commit: `feat: add O1 inventory policies`
What changed:

- Reworked `src/inventory/policies.py` around a shared `PolicyDecision` interface.
- Implemented `PointForecastSafetyStockPolicy`.
- Implemented `NewsvendorQuantilePolicy` using critical ratio from `CostConfig`.
- Implemented `ServiceLevelPolicy` using target service-level quantile forecasts.
- Implemented `CvarRobustPolicy` with upper-tail quantile shortage-risk buffering.
- Added wrapper modules `src/inventory/newsvendor.py`, `src/inventory/service_level.py`, and `src/inventory/cvar_policy.py`.
- Updated `src/inventory/simulator.py` to record policy diagnostics including target inventory position, selected quantile, safety stock, and tail shortage risk.
- Updated `src/inventory/cost_model.py` summaries to include `tail_shortage_risk`.
- Updated `configs/inventory_policies.yaml` with the implemented policy families.
- Added `tests/test_newsvendor_policy.py` covering point+safety-stock, newsvendor, service-level, CVaR-style robust policy, and multi-policy simulator comparison.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for Phase 4 status and checks.

Validation:

- 2026-04-30: TDD red run failed as expected because `CvarRobustPolicy` did not exist yet.
- 2026-04-30: `python3 -W error::FutureWarning -m pytest tests/test_newsvendor_policy.py -q` passed with 5 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 24 tests.
- 2026-04-30: `python3 -m src.inventory.policies --help` exited 0.
- 2026-04-30: `python3 -m src.inventory.policies --list` exited 0 and listed all four policy families.
- 2026-04-30: `python3 -m src.inventory.simulator --help` exited 0.
- 2026-04-30: Data and forecasting CLI smoke checks exited 0.
- 2026-04-30: `python3 -m ruff check .` passed.
- 2026-04-30: `git diff --check -- inventory` passed.
- 2026-04-30: Markdown and source trailing-whitespace scan returned no findings.

Known limitations:

- Quantile-based policies require forecast tables with quantile columns such as `q_0.80`, `q_0.90`, and `q_0.95`.
- The CVaR-style policy is a transparent tail-buffer approximation, not a full stochastic optimization solver.
- Policy tests use synthetic demand and forecast fixtures because real M5 CSVs are not configured locally.

### Phase 5: Cost Scenarios and Stress Tests

Commit: `feat: add O1 stress tests`
What changed:

- Created `configs/stress_tests.yaml` with lead-time, demand-shock, and cost-ratio stress-test defaults.
- Created `src/evaluation/stress_tests.py` with cost scenario loading, cost scenario comparison, lead-time sensitivity, demand-shock testing, and cost-ratio sensitivity runners.
- Created `src/evaluation/policy_comparison.py` with policy ranking helper for plot/report tables.
- Created `src/reports/plots.py` and `src/reports/__init__.py` for lightweight plot-ready table preparation.
- Created `tests/test_stress_tests.py` covering named cost scenario loading, policy comparison under identical forecasts, lead-time sensitivity, demand-shock robustness, and cost-ratio sensitivity.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for Phase 5 status and checks.

Validation:

- 2026-04-30: TDD red run failed as expected because `src.evaluation.stress_tests` did not exist yet.
- 2026-04-30: `python3 -m pytest tests/test_stress_tests.py -q` passed with 5 tests.
- 2026-04-30: `python3 -m pytest tests/test_stress_tests.py -v` passed with 5 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 29 tests.
- 2026-04-30: `python3 -m src.evaluation.stress_tests --help` exited 0.
- 2026-04-30: `python3 -m src.evaluation.stress_tests` exited 0 and printed configured cost scenarios.
- 2026-04-30: Data, forecasting, inventory policy, and simulator CLI smoke checks exited 0.
- 2026-04-30: `python3 -m ruff check .` passed.
- 2026-04-30: `git diff --check -- inventory` passed.
- 2026-04-30: Markdown and source trailing-whitespace scan returned no findings.

Known limitations:

- Stress tests use synthetic demand and forecast fixtures because real M5 CSVs are not configured locally.
- Plotting is currently represented by plot-ready summary tables; actual chart rendering belongs in the reporting phase.
- The main experiment table that joins forecast metrics and inventory decision metrics remains Phase 6 work.

### Phase 6: Main Experiment

Commit: `feat: add O1 main experiment runner`
What changed:

- Created `src/evaluation/main_experiment.py` with `run_main_experiment`, `build_baseline_forecast_set`, `evaluate_forecast_models`, and RMSE-vs-inventory-cost rank table helpers.
- Added `MainExperimentResult` so daily traces, decision summaries, forecast metrics, and the final main table move together.
- Added default policy construction for point+safety-stock, newsvendor, service-level, and CVaR-style robust policies under each cost scenario.
- Added heuristic uncertainty envelope generation for deterministic point forecasts so quantile-based policies can run before calibrated probabilistic forecasts exist.
- Added a synthetic `python3 -m src.evaluation.main_experiment --demo` smoke path that does not require local M5 files.
- Added `tests/test_main_experiment.py` covering rank disagreement, default policy-family comparison, baseline forecast generation, and direct `CostConfig` scenario injection.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for Phase 6 status and checks.

Validation:

- 2026-04-30: TDD red run failed as expected because `src.evaluation.main_experiment` did not exist yet.
- 2026-04-30: `python3 -m pytest tests/test_main_experiment.py -q` passed with 4 tests.
- 2026-04-30: `python3 -m pytest tests/test_main_experiment.py -v` passed with 4 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 33 tests.
- 2026-04-30: `python3 -m src.evaluation.main_experiment --help` exited 0.
- 2026-04-30: `python3 -m src.evaluation.main_experiment --demo` exited 0 and printed the synthetic RMSE-vs-cost table.
- 2026-04-30: Data, forecasting, inventory policy, simulator, and stress-test CLI smoke checks exited 0.
- 2026-04-30: `python3 -m ruff check .` passed after implementation.
- 2026-04-30: `python3 -m ruff format --check .` passed after formatting.
- 2026-04-30: `git diff --check -- inventory` passed.

Known limitations:

- The generated `q_0.50`, `q_0.80`, `q_0.90`, and `q_0.95` columns are heuristic point-forecast envelopes, not calibrated probabilistic forecasts.
- LightGBM point, LightGBM quantile, conformal intervals, and calibration remain deferred.
- Demand-shock rows are still handled through the Phase 5 stress-test runner rather than integrated into the main experiment table.
- Real M5 CSVs are not configured locally, so Phase 6 tests and demo use synthetic demand fixtures.

### Phase 7: Decision-Focused Learning

Commit: `feat: add O1 decision-focused selection`
What changed:

- Created `src/evaluation/decision_focused_learning.py` with utilities to compare RMSE-selected models against downstream-cost-selected models.
- Added cost-ratio quantile selection using the newsvendor critical ratio implied by holding and stockout costs.
- Added generic policy-parameter grid tuning based on validation inventory cost.
- Added a synthetic `python3 -m src.evaluation.decision_focused_learning --demo` smoke path that does not require local M5 files.
- Added `tests/test_decision_focused_learning.py` covering model-selection disagreement, quantile selection, and policy-parameter tuning.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for Phase 7 status and checks.

Validation:

- 2026-04-30: TDD red run failed as expected because `src.evaluation.decision_focused_learning` did not exist yet.
- 2026-04-30: `python3 -m pytest tests/test_decision_focused_learning.py -q` passed with 3 tests.
- 2026-04-30: `python3 -m src.evaluation.decision_focused_learning --help` exited 0.
- 2026-04-30: `python3 -m src.evaluation.decision_focused_learning --demo` exited 0 and printed model-selection and quantile-selection tables.
- 2026-04-30: `python3 -m ruff check .` passed after fixing long assertions.
- 2026-04-30: `python3 -m pytest tests/test_decision_focused_learning.py -v` passed with 3 tests.
- 2026-04-30: `python3 -m pytest -q` passed with 36 tests.
- 2026-04-30: `python3 -m ruff format --check .` passed.
- 2026-04-30: Data, forecasting, inventory policy, simulator, stress-test, main-experiment, and decision-focused-learning CLI smoke checks exited 0.
- 2026-04-30: `git diff --check -- inventory` passed.

Known limitations:

- Phase 7 performs decision-focused selection and tuning over supplied validation-result tables; it does not train LightGBM models yet.
- Quantile selection chooses among available forecast quantile columns and does not create calibrated quantile forecasts.
- Real M5 CSVs are not configured locally, so Phase 7 tests and demo use synthetic fixtures.

### Final Report

Commit: `feat: add O1 final report builder`
What changed:

- Created `src/reports/tables.py` to build canonical report tables from forecast metrics, inventory decision metrics, decision-focused selection outputs, and quantile-selection outputs.
- Created `src/reports/report_builder.py` to render the final Markdown report from prepared tables.
- Added `tests/test_final_report.py` covering required report tables, required Markdown sections, known limitations, and reproducibility instructions.
- Generated `reports/final_report_demo.md` from the synthetic no-data report CLI.
- Updated `README.md`, `ROADMAP.md`, `RUNBOOK.md`, and `VALIDATION.md` for final-report status and checks.

Validation:

- 2026-05-01: TDD red run failed as expected because `src.reports.report_builder` did not exist yet.
- 2026-05-01: `python3 -m pytest tests/test_final_report.py -q` passed with 3 tests.
- 2026-05-01: `python3 -m src.reports.report_builder --help` exited 0.
- 2026-05-01: `python3 -m src.reports.report_builder --demo` exited 0 and printed the synthetic Markdown report.
- 2026-05-01: `python3 -m src.reports.report_builder --demo --output reports/final_report_demo.md` exited 0 and wrote the demo report.
- 2026-05-01: `python3 -m pytest tests/test_final_report.py -v` passed with 3 tests.
- 2026-05-01: `python3 -m pytest -q` passed with 39 tests.
- 2026-05-01: Data, forecasting, inventory policy, simulator, stress-test, main-experiment, decision-focused-learning, and report-builder CLI smoke checks exited 0.
- 2026-05-01: `python3 -m ruff check .` passed after formatting the report modules.
- 2026-05-01: `python3 -m ruff format --check .` passed.

Known limitations:

- `reports/final_report_demo.md` is a synthetic demo report, not an empirical M5 result.
- Real M5 CSVs are now configured locally, but the final-report path has not been regenerated as a saved empirical M5 artifact.
- Forecast calibration plots remain deferred until true calibrated probabilistic forecasts exist.

### Post-MVP Real M5 Subset Smoke

Commit: `docs: record real M5 subset smoke`
What changed:

- Downloaded local M5 CSVs under ignored path `data/raw/m5/`.
- Confirmed `calendar.csv`, `sell_prices.csv`, and `sales_train_validation.csv` are present and not tracked by git.
- Ran the M5 loader preview on the configured `FOODS_1` / `CA_1-CA_3` subset.
- Ran a real M5 end-to-end smoke on the first 20 `FOODS_1` items across `CA_1`, `CA_2`, and `CA_3`.
- Built 28-day naive, seasonal naive, and moving-average forecasts from real demand history.
- Evaluated point+safety-stock, newsvendor, service-level, and CVaR-style policies under balanced and high-stockout simulated cost scenarios.

Validation:

- 2026-05-01: `python3 -m src.data.m5_loader --preview-rows 5` exited 0 and printed real M5 item-store demand rows with calendar, price, and lagged intermittent-demand features.
- 2026-05-01: Real smoke subset produced `114780` demand rows, `60` item-store series, `20` items, `3` stores, date range `2011-01-29` to `2016-04-24`.
- 2026-05-01: Real smoke used cutoff `2016-03-27`, horizon `28`, `1680` actual rows, and `5040` forecast rows.
- 2026-05-01: Forecast RMSE ranks on the real smoke subset were moving average first (`3.0216`), naive second (`4.0387`), and seasonal naive third (`4.3842`).
- 2026-05-01: In the high-stockout scenario, cost ranks diverged from RMSE ranks for several policies: seasonal naive ranked below naive by RMSE but above naive by inventory cost, illustrating the project thesis on a real M5 subset.

Known limitations:

- Raw M5 CSVs remain local ignored inputs and are not committed.
- The real smoke is intentionally small and should not be described as a full M5 empirical result.
- `reports/final_report_demo.md` remains a synthetic artifact; a separate saved empirical report is still deferred.
- The current quantile columns are heuristic point-forecast envelopes, not calibrated probabilistic forecasts.

### Real-M5 Static Report Artifact

Commit: `feat: add real M5 report builder`
What changed:

- Added `RealM5ReportConfig`, `build_real_m5_report`, and `write_real_m5_report` to the report builder.
- Added a `python3 -m src.reports.report_builder --real-m5` CLI path for small local M5 subset reports.
- Added fixture-backed tests proving the real-M5 report path works without committing raw data.
- Generated `reports/m5_subset_report.md` from local ignored M5 CSVs.
- Updated the report renderer to show explicit rank-disagreement examples where RMSE rank differs from inventory-cost rank.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with the real-M5 report workflow.

Validation:

- 2026-05-01: TDD red run failed as expected because `RealM5ReportConfig` did not exist.
- 2026-05-01: `python3 -m pytest tests/test_final_report.py::test_real_m5_report_builds_empirical_subset_from_local_csvs -q` passed.
- 2026-05-01: TDD red run failed as expected when requiring `Rank Disagreement Examples` in report output.
- 2026-05-01: `python3 -m pytest tests/test_final_report.py -q` passed with 4 tests after adding rank-disagreement rendering.
- 2026-05-01: TDD red run failed as expected when requiring real-M5 report output not to contain `synthetic demo`.
- 2026-05-01: `python3 -m src.reports.report_builder --real-m5 --max-items 20 --output reports/m5_subset_report.md` exited 0 and wrote the real subset report.
- 2026-05-01: `reports/m5_subset_report.md` includes a 60 item-store / 20 item / 3 store M5 subset, explicit simulation assumptions, and high-stockout rank-disagreement examples.
- 2026-05-01: `python3 -m pytest -q` passed with 40 tests.
- 2026-05-01: `python3 -m ruff check .` passed.
- 2026-05-01: `python3 -m ruff format --check .` passed.
- 2026-05-01: `python3 -m src.data.m5_loader --preview-rows 5` exited 0 on local M5 CSVs.
- 2026-05-01: `python3 -m src.reports.report_builder --help` exited 0.
- 2026-05-01: `python3 -m src.reports.report_builder --demo > /tmp/o1_report_demo_smoke.md` exited 0.
- 2026-05-01: `git diff --check -- inventory` passed.
- 2026-05-01: `git status --short -- inventory/data/raw/m5` returned no tracked raw data.

Known limitations:

- The real-M5 report is a small subset artifact, not a full M5 empirical study.
- Raw M5 CSVs remain local ignored inputs and are not committed.
- The original static report used deterministic baselines and heuristic quantile envelopes; the next phase adds residual-calibrated quantiles.
- LightGBM, conformal intervals, and backorders remain deferred.

### Residual-Calibrated Quantile Forecasts

Commit: `feat: add residual calibrated quantile forecasts`
What changed:

- Added `src/forecasting/calibration.py` with residual-calibrated quantile forecast utilities.
- Added `quantile_coverage` and `quantile_calibration_error` metrics.
- Added `build_point_baseline_forecast_set` and `build_calibrated_baseline_forecast_set`.
- Updated forecast-model evaluation to report pinball loss, quantile coverage, and calibration error.
- Updated report tables to display coverage and calibration-error columns.
- Updated the real M5 report path to compare `heuristic_point_envelope` and `residual_calibrated_quantile` uncertainty sources.
- Regenerated `reports/final_report_demo.md` and `reports/m5_subset_report.md`.
- Added `tests/test_probabilistic_forecasts.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and `configs/forecast_models.yaml`.

Validation:

- 2026-05-01: TDD red run failed as expected because `quantile_calibration_error` did not exist.
- 2026-05-01: `python3 -m pytest tests/test_probabilistic_forecasts.py -q` passed with 4 tests.
- 2026-05-01: TDD red run failed as expected because the real M5 report did not include `residual_calibrated_quantile`.
- 2026-05-01: `python3 -m pytest tests/test_final_report.py tests/test_probabilistic_forecasts.py -q` passed with 8 tests.
- 2026-05-01: `python3 -m pytest -q` passed with 44 tests.
- 2026-05-01: `python3 -m src.forecasting.calibration --help` exited 0.
- 2026-05-01: `python3 -m ruff check .` passed.
- 2026-05-01: `python3 -m ruff format --check .` passed.
- 2026-05-01: `python3 -m src.reports.report_builder --demo --output reports/final_report_demo.md` exited 0.
- 2026-05-01: `python3 -m src.reports.report_builder --real-m5 --max-items 20 --output reports/m5_subset_report.md` exited 0.
- 2026-05-01: `reports/m5_subset_report.md` now includes `heuristic_point_envelope`, `residual_calibrated_quantile`, quantile coverage, calibration error, and rank-disagreement examples.

Known limitations:

- Residual calibration is nonparametric and uses a short pre-cutoff residual window.
- The calibrated quantile baseline is not a LightGBM quantile model.
- Two-sided conformal intervals and interval coverage remain deferred.
- Backorder simulation remains deferred.

### Split-Conformal Interval Forecasts

Commit: `feat: add split conformal inventory forecasts`
What changed:

- Added `src/forecasting/conformal_intervals.py` with split conformal interval utilities based on pre-cutoff absolute residuals.
- Added two-sided `interval_*_lower` / `interval_*_upper` forecast columns plus policy-ready `q_*` upper-bound columns.
- Added interval coverage and mean interval width metrics to forecast evaluation.
- Added `build_conformal_baseline_forecast_set` to create conformal versions of naive, seasonal-naive, and moving-average baselines.
- Updated the real M5 report path to compare `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval` uncertainty sources under identical inventory policies.
- Updated report tables, README, ROADMAP, RUNBOOK, VALIDATION, and `configs/forecast_models.yaml`.
- Regenerated `reports/final_report_demo.md` and `reports/m5_subset_report.md`.

Validation:

- 2026-05-01: TDD red run failed as expected because `interval_coverage` did not exist.
- 2026-05-01: `python3 -m pytest tests/test_probabilistic_forecasts.py -q` passed with 8 tests after implementation.
- 2026-05-01: TDD red run failed as expected because the real-M5 report did not include `split_conformal_interval`.
- 2026-05-01: `python3 -m pytest tests/test_final_report.py::test_real_m5_report_builds_empirical_subset_from_local_csvs -q` passed.
- 2026-05-01: `python3 -m pytest tests/test_probabilistic_forecasts.py tests/test_final_report.py -q` passed with 12 tests.
- 2026-05-01: `python3 -m src.reports.report_builder --demo --output reports/final_report_demo.md` exited 0.
- 2026-05-01: `python3 -m src.reports.report_builder --real-m5 --max-items 20 --conformal-level 0.50 --conformal-level 0.80 --conformal-level 0.90 --conformal-level 0.95 --output reports/m5_subset_report.md` exited 0.
- 2026-05-01: `reports/m5_subset_report.md` includes `split_conformal_interval`, `interval_coverage_*`, `interval_width_*`, and rank-disagreement examples.
- 2026-05-01: `python3 -m pytest -q` passed with 48 tests.
- 2026-05-01: `python3 -m ruff check .` passed.
- 2026-05-01: `python3 -m ruff format --check .` passed.
- 2026-05-01: `python3 -m src.forecasting.conformal_intervals --help` exited 0.
- 2026-05-01: `python3 -m src.reports.report_builder --help` exited 0 and listed `--conformal-level`.
- 2026-05-01: `python3 -m src.data.m5_loader --preview-rows 5` exited 0 on local M5 CSVs.
- 2026-05-01: `git diff --check -- .` passed.
- 2026-05-01: `git status --short -- data/raw/m5` returned no tracked raw data.

Known limitations:

- Split conformal intervals are pooled by baseline model over the calibration window; they are not trained distributional demand models.
- The committed real-M5 report is still a 20-item / 3-store bounded subset, not a full-scale empirical M5 study.
- Larger 100-500 SKU evidence, multi-lead-time report comparison, LightGBM baselines, and backorder simulation remain future work.

### Phase 8: M5 Scale and Stability Evidence

Commit: `feat: add M5 scale stability evidence`
What changed:

- Added `src/evaluation/scale_stability.py` for Phase 8 scale-stability evidence generation.
- Added `ScaleRunMetadata`, `ScaleStabilityConfig`, scale-stability table builders, Markdown rendering, CSV artifact writing, synthetic demo, and local-M5 CLI paths.
- Added `rank_disagreement_flag`, `rank_disagreement_rate`, `cost_regret_vs_best`, `best_rmse_model`, `best_inventory_cost_model`, `fill_rate_delta`, `stockout_cost_reduction`, `coverage_error`, and `calibration_error` fields.
- Added lead-time and cost-scenario summary tables.
- Generated bounded local-M5 artifact `reports/m5_scale_stability_report.md`.
- Generated source tables under `reports/tables/`:
  - `m5_scale_stability.csv`
  - `rank_disagreement_by_lead_time.csv`
  - `rank_disagreement_by_cost_scenario.csv`
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 8 commands and constraints.
- Added `tests/test_scale_stability.py`.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.scale_stability` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_scale_stability.py -q` passed with 3 tests.
- 2026-05-02: `python3 -m src.evaluation.scale_stability --demo --report-output reports/m5_scale_stability_report.md --table-dir reports/tables` exited 0.
- 2026-05-02: `python3 -m src.evaluation.scale_stability --real-m5 --max-items 20 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables` exited 0.
- 2026-05-02: The bounded local-M5 scale report records `max_items=[20]`, lead times `[1, 3, 7]`, cost scenarios `balanced`, `high_stockout_penalty`, and `high_overstock_penalty`, exact date range, forecast cutoff, horizon, and simulated-cost assumptions.
- 2026-05-02: `python3 -m pytest -q` passed with 51 tests.
- 2026-05-02: `python3 -m ruff check .` passed.
- 2026-05-02: `python3 -m ruff format --check .` passed.
- 2026-05-02: `python3 -m src.evaluation.scale_stability --help` exited 0.
- 2026-05-02: `python3 -m src.evaluation.scale_stability --demo --report-output /tmp/o1_scale_demo.md --table-dir /tmp/o1_scale_tables` exited 0.
- 2026-05-02: `python3 -m src.data.m5_loader --preview-rows 5` exited 0 on local M5 CSVs.

Known limitations:

- The committed Phase 8 artifact is a bounded 20-item / 3-store smoke run, not the full intended 100/250/500 item empirical run.
- The CLI supports `--max-items 100 --max-items 250 --max-items 500`, but that full run can be slow because it reruns the full forecast-to-inventory simulator for every scale, lead-time, cost-scenario, model, uncertainty-source, and policy slice.
- Results remain simulated inventory outcomes based on M5 demand; they are not real Walmart inventory costs.
- Next work should either run the long 100/250/500 evidence refresh with adequate runtime budget or proceed to Phase 9 LightGBM baselines.

### Phase 9: LightGBM Point and Quantile Baselines

Commit: `feat: add LightGBM decision baselines`
What changed:

- Added `src/forecasting/lightgbm_models.py` with leakage-safe direct-horizon feature construction.
- Added LightGBM point forecasts, LightGBM quantile forecasts, LightGBM residual-calibrated quantile variants, and LightGBM split-conformal interval variants.
- Kept LightGBM as a lazy optional dependency so default imports and `--help` paths do not require native LightGBM.
- Added injected-estimator support so tests validate feature construction, schema, calibration, conformal, and simulator integration without relying on native LightGBM availability.
- Updated `add_heuristic_uncertainty_columns` so mixed point/quantile forecast tables fill missing `q_*` values for point rows instead of leaving NaNs.
- Added `src/evaluation/lightgbm_decision.py` for a Phase 9 report path.
- Added `configs/lightgbm_forecast.yaml` and updated `configs/forecast_models.yaml`.
- Generated `reports/lightgbm_decision_report.md` as a structural smoke artifact labelled with its injected-estimator limitation.
- Added `tests/test_lightgbm_forecasts.py`.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with LightGBM commands and macOS `libomp` notes.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.lightgbm_decision` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_lightgbm_forecasts.py -q` passed with 6 tests after implementation.
- 2026-05-02: `python3 -m src.evaluation.lightgbm_decision --help` exited 0.
- 2026-05-02: `python3 -m src.forecasting.lightgbm_models --help` exited 0.
- 2026-05-02: `python3 -m src.evaluation.lightgbm_decision --demo --structural-smoke-estimator --output reports/lightgbm_decision_report.md` exited 0.
- 2026-05-02: Native `lightgbm` import currently fails on this macOS machine because `libomp.dylib` is missing; the code now raises a clear optional-dependency message for this path.

Known limitations:

- The committed Phase 9 report is a structural smoke report, not a native LightGBM empirical run.
- Native LightGBM execution requires both the optional Python package and the OpenMP runtime `libomp` on this machine.
- LightGBM hyperparameters are conservative defaults and are not tuned for the M5 leaderboard.
- Native validation/test M5 decision-regret evidence remains future work; the Phase 10 mechanics are implemented with a synthetic artifact.

### Phase 10: Decision Regret and Policy Selection

Commit: `feat: add decision regret selection`
What changed:

- Added `src/evaluation/decision_regret.py`.
- Added validation-to-test selection regret utilities for RMSE, pinball loss, calibration error, and downstream decision-cost selection.
- Added retrospective test-oracle labelling so oracle comparisons are not presented as deployable selectors.
- Added `oracle_best_cost`, `selected_by_rmse_cost`, `selected_by_pinball_cost`, `selected_by_calibration_cost`, `selected_by_decision_cost`, `regret_vs_oracle`, `rmse_regret_vs_oracle`, `regret_reduction_vs_rmse_selection`, and `policy_selection_stability`.
- Added `reports/decision_regret_report.md`.
- Added source table `reports/tables/selection_regret.csv`.
- Added `tests/test_decision_regret.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 10.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.decision_regret` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_decision_regret.py -q` passed with 5 tests after implementation.
- 2026-05-02: `python3 -m src.evaluation.decision_regret --help` exited 0.
- 2026-05-02: `python3 -m src.evaluation.decision_regret --demo --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv` exited 0.

Known limitations:

- The committed Phase 10 report is a synthetic no-data artifact; it validates the selection/regret mechanics but is not a real M5 validation/test result.
- Oracle rows are retrospective upper bounds computed from test outcomes.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.
- Shared-constraint replenishment decisions are handled in Phase 11.

### Phase 11: Constrained Replenishment Optimization

Commit: `feat: add constrained replenishment optimizer`
What changed:

- Added `src/optimization/constraints.py` with validated shared budget, storage-capacity, order-capacity, and service-level constraints.
- Added `src/optimization/replenishment_optimizer.py` with forecast-schema candidate generation, independent policy references, constrained greedy allocation, constrained marginal-benefit optimization, comparison metrics, and a report CLI.
- Added `src/optimization/__init__.py`.
- Added `configs/replenishment_constraints.yaml`.
- Added `reports/constrained_replenishment_report.md` as a synthetic no-data Phase 11 report.
- Added source table `reports/tables/constrained_replenishment.csv`.
- Added `tests/test_replenishment_optimizer.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 11.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.optimization` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_replenishment_optimizer.py -q` passed with 6 tests after implementation.
- 2026-05-02: `python3 -m src.optimization.replenishment_optimizer --help` exited 0.
- 2026-05-02: `python3 -m src.optimization.replenishment_optimizer --demo --report-output reports/constrained_replenishment_report.md --table-output reports/tables/constrained_replenishment.csv` exited 0.
- 2026-05-02: The demo artifact compares independent newsvendor, independent service-level, constrained greedy, and constrained optimization allocation under identical shared limits.

Known limitations:

- The committed Phase 11 report is a synthetic no-data artifact; it validates the constrained allocation mechanics but is not a real M5 replenishment run.
- The constrained optimization path is a deterministic marginal-benefit allocator, not a full MILP solver.
- The independent policy rows are unconstrained references and can exceed shared resource limits by design.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.
- Backorder and service-contract simulation are handled in Phase 12.

### Phase 12: Backorders and Service Contract Simulator

Commit: `feat: add backorder fulfillment simulator`
What changed:

- Added `src/inventory/backorder_simulator.py` with FIFO backlog tracking, delayed fulfillment, delay-unit-day accounting, and lost-sales vs backorder comparison utilities.
- Added `BackorderSimulationConfig` and `BackorderCostConfig`.
- Added fulfillment metrics for `average_delay_days`, `backlog_units`, `backlog_clearance_rate`, `on_time_fill_rate`, and `eventual_fill_rate`.
- Added `configs/fulfillment_modes.yaml`.
- Added `reports/backorder_vs_lost_sales_report.md` as a synthetic no-data Phase 12 report.
- Added source table `reports/tables/backorder_vs_lost_sales.csv`.
- Added `tests/test_backorder_simulator.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 12.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.inventory.backorder_simulator` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_backorder_simulator.py -q` passed with 5 tests after implementation.
- 2026-05-02: `python3 -m src.inventory.backorder_simulator --help` exited 0.
- 2026-05-02: `python3 -m src.inventory.backorder_simulator --demo --report-output reports/backorder_vs_lost_sales_report.md --table-output reports/tables/backorder_vs_lost_sales.csv` exited 0.
- 2026-05-02: The demo artifact compares the same `reactive` and `buffered` policies under lost-sales and backorder modes and shows different cost rankings.

Known limitations:

- The committed Phase 12 report is a synthetic no-data artifact; it validates fulfillment-mode mechanics but is not a real M5 replenishment run.
- Backorders are FIFO aggregate delayed demand, not customer-level order records.
- The hybrid mode is intentionally deferred.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.
- Calendar-regime stress tests are handled in Phase 13.

### Phase 13: Realistic Demand Shock and Calendar Regime Stress

Commit: `feat: add calendar regime stress tests`
What changed:

- Added `src/evaluation/regime_stress.py` with known-calendar, SNAP, price-change, lagged-volatility, lagged-intermittency, and lagged-category-spike regime detection.
- Added `RegimeSlice` metadata with `known_signal_columns` and `uses_future_actual_demand` flags.
- Added regime stress comparison utilities that run uncertainty methods and policies on identical `regime_name`, `window_start`, and `window_end` slices.
- Added `configs/regime_stress.yaml`.
- Added `reports/calendar_regime_stress_report.md` as a synthetic no-data Phase 13 report.
- Added source table `reports/tables/calendar_regime_stress.csv`.
- Added `tests/test_regime_stress.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 13.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.regime_stress` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_regime_stress.py -q` passed with 4 tests after implementation.
- 2026-05-02: `python3 -m src.evaluation.regime_stress --help` exited 0.
- 2026-05-02: `python3 -m src.evaluation.regime_stress --demo --report-output reports/calendar_regime_stress_report.md --table-output reports/tables/calendar_regime_stress.csv` exited 0.
- 2026-05-02: The demo artifact compares `heuristic_point_envelope` and `split_conformal_interval` rows under identical event, SNAP, price-change, volatility, intermittency, and category-spike windows.

Known limitations:

- The committed Phase 13 report is a synthetic no-data artifact; it validates regime-stress mechanics but is not a real M5 calendar-regime run.
- Calendar regimes are historical evaluation slices, not causal estimates of holiday, SNAP, or price-change effects.
- Native LightGBM normal-period overfit checks remain blocked until the local `libomp` runtime is available.
- Multi-lead-time empirical regime stress is deferred to a longer evidence refresh.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.
- Phase 14 bootstrap and robustness evidence is now handled by the bootstrap stability report path.

### Phase 14: Bootstrap and Robustness Evidence

Commit: `feat: add bootstrap stability evidence`
What changed:

- Added `src/evaluation/bootstrap_stability.py` with repeated subset sampling over decision-evidence rows.
- Added `BootstrapStabilityConfig`, bootstrap run metadata, summary-table construction, Markdown report rendering, and CLI artifact writing.
- Recorded random seeds, subset rule, sample size, sampled item/store/category metadata, and cutoff coverage for each bootstrap run.
- Summarized `rank_disagreement_rate`, `cost_regret_vs_best`, `stockout_cost_reduction`, and `fill_rate_delta` with mean, standard deviation, and confidence bounds.
- Added `configs/bootstrap_stability.yaml`.
- Added `reports/bootstrap_stability_report.md` as a synthetic no-data Phase 14 report.
- Added source tables `reports/tables/bootstrap_summary.csv` and `reports/tables/bootstrap_runs.csv`.
- Added `tests/test_bootstrap_stability.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 14.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.bootstrap_stability` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_bootstrap_stability.py -q` passed with 4 tests after implementation.
- 2026-05-02: `python3 -m src.evaluation.bootstrap_stability --help` exited 0.
- 2026-05-02: `python3 -m src.evaluation.bootstrap_stability --demo --report-output reports/bootstrap_stability_report.md --summary-output reports/tables/bootstrap_summary.csv --runs-output reports/tables/bootstrap_runs.csv` exited 0.
- 2026-05-02: The demo artifact reports repeated-subset stability summaries and states that intervals are not causal confidence intervals.
- 2026-05-02: `python3 -m pytest -q` passed with 81 tests.
- 2026-05-02: `python3 -m ruff check .` passed.
- 2026-05-02: `python3 -m ruff format --check .` passed with 60 files already formatted.
- 2026-05-02: `git diff --check -- .` passed.
- 2026-05-02: `git status --short -- data/raw/m5` returned no tracked raw-data changes.

Known limitations:

- The committed Phase 14 report is a synthetic no-data artifact; it validates robustness mechanics but is not a large real M5 bootstrap study.
- The current bootstrap resamples existing decision-evidence rows rather than rerunning the full forecast-to-inventory pipeline for every subset.
- Confidence intervals are repeated-sample stability summaries, not causal estimates.
- Larger real M5 robustness evidence should be regenerated after the Phase 15 evidence package defines canonical run configs.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.

### Phase 15: Final Evidence Package and Project Hardening

Commit: `feat: add final evidence package`
What changed:

- Added `src/evaluation/run_all_reports.py` with a one-command final evidence package runner.
- Added `configs/final_o1.yaml` to define report, artifact, manifest, run-config, report-table, and plot-placeholder paths.
- Added `reports/final_report.md`.
- Added `artifacts/manifest.json` listing final reports, source tables, reproduction commands, limitations, run configs, and validation commands.
- Added copied run configs under `artifacts/run_configs/`.
- Added report source tables under `artifacts/report_tables/`.
- Added `artifacts/plots/README.md` documenting that chart rendering is deferred and source tables are plot-ready.
- Added `tests/test_final_evidence_package.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 15.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.run_all_reports` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_final_evidence_package.py -q` passed with 2 tests after implementation.
- 2026-05-02: `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml` exited 0 and wrote `artifacts/manifest.json`.
- 2026-05-02: `python3 -m pytest tests/test_final_evidence_package.py -v` passed with 2 tests.
- 2026-05-02: `python3 -m pytest -q` passed with 83 tests.
- 2026-05-02: `python3 -m ruff check .` passed.
- 2026-05-02: `python3 -m ruff format --check .` passed with 62 files already formatted.
- 2026-05-02: `python3 -m src.evaluation.run_all_reports --help` exited 0.
- 2026-05-02: `git diff --check -- .` passed.
- 2026-05-02: `git status --short -- data/raw/m5` returned no tracked raw-data changes.

Known limitations:

- `reports/final_report.md` is a synthetic no-data report path; use the real M5 commands for empirical refreshes.
- The package preserves the bounded local-M5 scale-stability artifact when present, but the full `100/250/500` item run remains a longer local run.
- `artifacts/plots/` currently contains a placeholder README; chart rendering remains deferred.
- Native LightGBM report refresh still requires local `libomp`.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.

### Phase 16: Resume and Interview Closeout

Commit: `docs: add resume interview closeout`
What changed:

- Added `docs/case_study.md` with 10-minute, 20-minute, and 40-minute interview versions.
- Added `docs/interview_qa.md` covering RMSE, conformal intervals, LightGBM, M5 limitations, leakage, lead time, lost sales, backorders, decision regret, real company data, and productionization.
- Added `docs/resume_bullets.md` with role-specific bullets and explicit simulated-cost wording.
- Added `docs/project_one_pager.md` for fast reviewer orientation.
- Added `tests/test_phase16_closeout_docs.py`.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 16.

Validation:

- 2026-05-02: TDD red run failed as expected because the Phase 16 docs did not exist.
- 2026-05-02: `python3 -m pytest tests/test_phase16_closeout_docs.py -q` passed with 4 tests after docs were added.
- 2026-05-02: `python3 -m pytest tests/test_phase16_closeout_docs.py -v` passed with 4 tests.
- 2026-05-02: `python3 -m pytest -q` passed with 87 tests.
- 2026-05-02: `python3 -m ruff check .` passed after import sorting.
- 2026-05-02: `python3 -m ruff format --check .` passed with 63 files already formatted.
- 2026-05-02: `git diff --check -- .` passed.
- 2026-05-02: `git status --short -- data/raw/m5` returned no tracked raw-data changes.

Known limitations:

- These docs are interview and resume artifacts; they do not add new empirical evidence.
- Resume bullets must be used with simulated-cost language where space allows.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.

### Optional Phase 17: Online Rolling-Horizon Deployment Simulation

Commit: `feat: add rolling horizon extension`
What changed:

- Selected exactly one optional research extension: online rolling-horizon deployment simulation.
- Added `src/evaluation/rolling_horizon.py` with daily forecast refresh, order placement, lead-time arrivals, lost-sales fulfillment, daily cost accounting, and report rendering.
- Added `configs/rolling_horizon.yaml`.
- Added `reports/rolling_horizon_report.md` and source table `reports/tables/rolling_horizon.csv`.
- Added `tests/test_rolling_horizon_simulation.py`.
- Integrated the rolling-horizon report into `src/evaluation/run_all_reports.py`, `configs/final_o1.yaml`, `artifacts/manifest.json`, copied run configs, and final report-table artifacts.
- Updated README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY for Phase 17.

Validation:

- 2026-05-02: TDD red run failed as expected because `src.evaluation.rolling_horizon` did not exist.
- 2026-05-02: `python3 -m pytest tests/test_rolling_horizon_simulation.py -q` passed with 2 tests after implementation.
- 2026-05-02: TDD red run failed as expected after requiring the final evidence package to include `rolling_horizon`.
- 2026-05-02: `python3 -m pytest tests/test_final_evidence_package.py tests/test_rolling_horizon_simulation.py -q` passed with 4 tests after package integration.
- 2026-05-02: `python3 -m src.evaluation.rolling_horizon --help` exited 0.
- 2026-05-02: `python3 -m src.evaluation.rolling_horizon --demo --report-output reports/rolling_horizon_report.md --table-output reports/tables/rolling_horizon.csv` exited 0.
- 2026-05-02: `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml` exited 0 and refreshed `artifacts/manifest.json`.
- 2026-05-02: `python3 -m pytest tests/test_phase16_closeout_docs.py tests/test_rolling_horizon_simulation.py tests/test_final_evidence_package.py -v` passed with 8 tests.
- 2026-05-02: `python3 -m pytest -q` passed with 89 tests.
- 2026-05-02: `python3 -m ruff check .` passed.
- 2026-05-02: `python3 -m ruff format --check .` passed with 65 files already formatted.
- 2026-05-02: `git diff --check -- .` passed.
- 2026-05-02: `git status --short -- data/raw/m5` returned no tracked raw-data changes.

Known limitations:

- The committed Phase 17 report is a synthetic no-data artifact.
- Forecast refresh uses a transparent moving-average baseline rather than a production forecasting service.
- The extension validates online re-planning mechanics; it does not claim true Walmart operations.
- Results remain simulated inventory outcomes, not real Walmart replenishment costs.

## Latest Strategic Decision

The OR roadmap has been rewritten:

```text
O1: Decision-Focused Inventory Optimization under Uncertainty
O2: LLM-Driven Program Search for OR Heuristics
```

O1 keeps the pragmatic, landable inventory optimization project. It should not become a generic forecasting project. Its central value is showing how forecast uncertainty changes downstream inventory decisions and business costs.

## Core Thesis

```text
forecast accuracy != decision quality
```

The killer experiment is:

```text
RMSE rank vs inventory cost rank
```

The project should prove that the lowest-RMSE demand forecast can produce worse stockout, holding, or total inventory cost than a better-calibrated probabilistic forecast under asymmetric costs and lead times.

## Scope Rules

Use M5 demand data, but be explicit about simulation assumptions:

- M5 has demand, calendar, prices, and hierarchy.
- M5 does not have true replenishment logs, true inventory states, true lead times, or true stockout penalties.
- Inventory costs, lead times, and service-level targets must be configurable scenario assumptions.

Start narrow:

```text
level: item-store
scope: 1 department or 1 category
stores: 3-10
items: 100-500 SKUs
horizon: 28 days
lead times: 1, 3, 7 days
inventory mode: lost sales first
```

## Do Not Drift Into

- Do not chase M5 leaderboard performance.
- Do not make LightGBM point forecasting the main story.
- Do not use future demand, future unknown price information, or future event information in features.
- Do not report inventory cost as if it came from Walmart logs.
- Do not start with full M5 scale before the decision loop works on a subset.

## Main Components To Build

```text
data loader
leakage-safe splits
forecast baselines
probabilistic forecast calibration
inventory simulator
inventory policies
cost scenarios
stress tests
decision metrics
final report tables and plots
```

## Highest-Priority Next Tasks

- [x] Create `pyproject.toml` with dependencies for pandas, numpy, PyYAML, pytest, and ruff, with optional forecast/report extras.
- [x] Create `configs/data_subset.yaml` for the first M5 subset.
- [x] Create `src/data/m5_loader.py` to load sales, calendar, and prices.
- [x] Create `src/data/split.py` for rolling train, validation, and test windows.
- [x] Add `tests/test_no_forecast_leakage.py` before building modeling features.
- [x] Implement naive, seasonal naive, and moving average forecasts before LightGBM.
- [x] Implement the lost-sales simulator before adding backorders.
- [x] Implement newsvendor and point-plus-safety-stock policies before CVaR.
- [x] Build the first RMSE-vs-inventory-cost main experiment table before adding LightGBM.
- [x] Add decision-focused selection before adding heavier forecast model dependencies.
- [x] Add a final report builder and synthetic no-data report artifact.

## First Milestone Definition

Milestone 1 is complete when:

```text
1. A small M5 subset loads reproducibly.
2. Naive / seasonal naive forecasts produce 28-day outputs.
3. A lost-sales inventory simulator consumes those forecasts.
4. Two policies can be compared on total cost, holding cost, stockout cost, and fill rate.
5. A first RMSE-vs-cost table can be generated.
```

Milestone 1 is complete for synthetic fixtures. It still needs a real M5 subset smoke run after local CSV paths are configured.

## Report Claims To Protect

Strong claim:

> Lower forecast error can produce higher inventory cost under asymmetric costs, lead times, and demand shocks.

Conservative claim:

> In simulated inventory settings based on M5 demand, forecast model rankings can change materially when evaluated by downstream decision cost instead of forecast error.

Use the conservative claim until experiments support the strong claim.

## Open Questions

- Which M5 department or category should be the first subset?
- Should the first simulator use daily review only, or include weekly periodic review immediately?
- Should initial demand shocks be synthetic perturbations or extracted from known holiday periods?
- Should the final report prioritize plots in notebooks or a generated static report?

## Resume Bullet Draft

> Built a decision-focused inventory optimization system on M5 retail demand data, converting point and probabilistic forecasts into newsvendor, service-level, and CVaR-style ordering policies, and showing that lower forecast error can produce higher stockout/holding cost under asymmetric costs, lead times, and demand shocks.
