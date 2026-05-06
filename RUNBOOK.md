# RUNBOOK.md

Operational notes for O1.

## Start a Work Session

Run from the project root:

```bash
pwd
git status --short
sed -n '1,220p' AGENTS.md
sed -n '1,220p' ROADMAP.md
sed -n '1,220p' TASK_MEMORY.md
sed -n '1,220p' VALIDATION.md
```

Then identify the next incomplete phase in `ROADMAP.md`.

## Validate Current Docs-Only State

```bash
git diff --check
for f in AGENTS.md ROADMAP.md TASK_MEMORY.md VALIDATION.md RUNBOOK.md; do test -s "$f" || exit 1; done
```

## Expected Local Data Layout

When M5 data is added locally, keep it out of git unless explicitly approved.

Suggested layout:

```text
data/
  raw/
    m5/
      calendar.csv
      sell_prices.csv
      sales_train_validation.csv
      sales_train_evaluation.csv
  processed/
  interim/
```

Recommended rule:

```text
raw data is local input
processed feature tables are reproducible outputs
reports should describe data source and assumptions
```

## Download M5 Locally

One working source is the public Zenodo record at `https://zenodo.org/records/10203108`.
Place these files under `data/raw/m5/`:

```text
calendar.csv
sell_prices.csv
sales_train_validation.csv
```

Then verify the loader from the `inventory/` project root:

```bash
python3 -m src.data.m5_loader --preview-rows 5
```

The raw files are ignored by git. Do not commit them.

## First Implementation Command Sequence

Once implementation begins, the first useful sequence is:

```bash
mkdir -p configs src/data src/forecasting src/inventory src/evaluation src/reports tests notebooks
```

Then create:

```text
pyproject.toml
configs/data_subset.yaml
src/data/m5_loader.py
src/data/split.py
tests/test_no_forecast_leakage.py
```

Use `apply_patch` for file edits.

## Phase 1 Validation

After the data foundation scaffold exists, run:

```bash
python3 -m pytest tests/test_no_forecast_leakage.py -v
python3 -m src.data.m5_loader --help
python3 -m src.data.split --help
python3 -m ruff check .
git diff --check
```

## Phase 2 Validation

After deterministic forecast baselines exist, run:

```bash
python3 -m pytest tests/test_forecast_baselines.py -v
python3 -m src.forecasting.naive --help
python3 -m src.forecasting.seasonal_naive --help
python3 -m src.forecasting.moving_average --help
python3 -m ruff check .
git diff --check
```

## Phase 3 Validation

After the lost-sales inventory simulator exists, run:

```bash
python3 -m pytest tests/test_cost_model.py -v
python3 -m pytest tests/test_inventory_simulator.py -v
python3 -m src.inventory.simulator --help
python3 -m ruff check .
git diff --check
```

## Phase 4 Validation

After inventory policy modules exist, run:

```bash
python3 -m pytest tests/test_newsvendor_policy.py -v
python3 -m src.inventory.policies --help
python3 -m src.inventory.policies --list
python3 -m ruff check .
git diff --check
```

## Phase 5 Validation

After cost scenario and stress-test runners exist, run:

```bash
python3 -m pytest tests/test_stress_tests.py -v
python3 -m src.evaluation.stress_tests --help
python3 -m src.evaluation.stress_tests
python3 -m ruff check .
git diff --check
```

## Phase 6 Validation

After the main experiment runner exists, run:

```bash
python3 -m pytest tests/test_main_experiment.py -v
python3 -m src.evaluation.main_experiment --help
python3 -m src.evaluation.main_experiment --demo
python3 -m ruff check .
git diff --check
```

The demo uses synthetic demand and does not require local M5 files. Treat generated quantile
columns as heuristic policy-support envelopes until calibrated probabilistic forecasts are added.

## Phase 7 Validation

After decision-focused selection utilities exist, run:

```bash
python3 -m pytest tests/test_decision_focused_learning.py -v
python3 -m src.evaluation.decision_focused_learning --help
python3 -m src.evaluation.decision_focused_learning --demo
python3 -m ruff check .
git diff --check
```

Use the selection report to compare the lowest-RMSE forecast against the forecast or parameter
candidate that minimizes downstream validation inventory cost.

## Probabilistic Forecast Validation

After residual-calibrated quantile forecasts and split conformal intervals exist, run:

```bash
python3 -m pytest tests/test_probabilistic_forecasts.py -v
python3 -m src.forecasting.calibration --help
python3 -m src.forecasting.conformal_intervals --help
python3 -m ruff check .
git diff --check
```

The residual-calibrated quantile baseline uses historical forecast residuals from a pre-cutoff
calibration window. Split conformal intervals use absolute residual scores from that same
pre-cutoff window and expose upper interval bounds as policy-ready quantile columns. Do not
describe either baseline as a trained LightGBM quantile model.

## Final Report Validation

After report builders exist, run:

```bash
python3 -m pytest tests/test_final_report.py -v
python3 -m src.reports.report_builder --help
python3 -m src.reports.report_builder --demo
python3 -m src.reports.report_builder --demo --output reports/final_report_demo.md
python3 -m ruff check .
git diff --check
```

The committed `reports/final_report_demo.md` is a synthetic no-data report. Do not describe it as
an empirical M5 result until local M5 CSVs are configured and the pipeline is rerun on a real subset.

## Real M5 Report Generation

After local M5 CSVs are configured, generate the small empirical subset report with:

```bash
python3 -m src.reports.report_builder --real-m5 --max-items 20 --conformal-level 0.50 --conformal-level 0.80 --conformal-level 0.90 --conformal-level 0.95 --output reports/m5_subset_report.md
```

The generated report should:

- State that it uses local M5 CSVs.
- State the item-store subset size and date range.
- Keep inventory costs framed as simulation assumptions.
- Include both `heuristic_point_envelope` and `residual_calibrated_quantile` uncertainty sources.
- Include `split_conformal_interval` uncertainty rows with interval coverage and width metrics.
- Include rank-disagreement examples where RMSE rank and inventory-cost rank diverge.

Do not describe `reports/m5_subset_report.md` as a full M5 result. It is a small subset artifact.
For scaled evidence, rerun the same command with a larger bounded subset such as
`--max-items 100`; keep the same simulation assumptions and report the subset size explicitly.

## Phase 8 Scale-Stability Evidence

Generate a synthetic no-data scale-stability smoke report with:

```bash
python3 -m src.evaluation.scale_stability --demo
```

Generate the committed bounded local-M5 smoke artifact with:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 20 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

Generate the full intended Phase 8 local evidence run with:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --max-items 250 --max-items 500 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

The full intended run can be slow because it executes the full forecast-to-policy simulator for
every scale, lead-time, scenario, uncertainty-source, model, and policy slice. Keep the report
honest about the exact `max_items` values that were actually run.

Generate chunked 100-item full-grid evidence with:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

The chunked 100-item path covers all default lead times, cost scenarios, and uncertainty sources.
It writes chunk-level rows: `max_items=100` records configured item coverage and `item_count=25`
records each chunk's item count. This is now historical evidence; the current formal Phase 8
artifact is the chunked expanded-FOODS 500-item run described in Phase 8F below.

## Phase 8C Runtime Hotspots and Scaling Readiness

Generate Phase 8 runtime hotspot and benchmark artifacts with:

```bash
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

This command reads chunk profile CSVs under `artifacts/phase8_scale/runs/`, infers
`chunk_index` from chunk directories, writes hotspot rows grouped by stage/scale/chunk/lead time,
and runs a small trace-vs-summary-only simulator benchmark. The benchmark is a scaling-readiness
check only; it is not a full M5 rerun.

Future Phase 8 chunk runs use the summary-only simulator path when only policy summaries are
needed. Cacheable simulation-summary artifacts are keyed by max_items, chunk, forecast model,
uncertainty source, lead time, cost scenario, policy, horizon, split id, grid mode, and config hash.
Do not reuse smoke-grid cache for full-grid runs.

## Phase 8D 250-Item Smoke Probe

Use this bounded probe to validate larger-subset execution without claiming a full 250-item
evidence grid:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 4 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250 --smoke-grid
```

The default smoke chunk size is 50. The smoke grid intentionally uses:

```text
lead_time_days = [1]
cost_scenarios = [balanced]
uncertainty_sources = [split_conformal_interval]
```

Expected outputs:

```text
artifacts/phase8_scale/runs/smoke/max_items_250/config_<hash>/chunk_*/
artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv
```

Do not use the smoke artifact as formal full-grid evidence. A true 250-item full-grid run must
write `artifacts/phase8_scale/merged/m5_scale_stability_250.csv`. After the smoke merge, refresh
formal reports from completed full-grid evidence only:

```bash
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

## Phase 8E 250-Item Full-Grid Refresh

Use this path for formal 250-item full-grid evidence. It is separate from the smoke-grid path and
writes `artifacts/phase8_scale/merged/m5_scale_stability_250.csv`:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 4 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 250 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

Expected outputs:

```text
artifacts/phase8_scale/runs/max_items_250/chunk_*/
artifacts/phase8_scale/merged/m5_scale_stability_250.csv
reports/tables/m5_scale_stability.csv
reports/tables/selection_regret.csv
```

After this run, formal reports should show `100=completed`, `250=completed`, and `500=not_run`.
The 250 smoke artifact can remain on disk, but it must not be mixed into formal full-grid evidence.

## Phase 8F 500-Item Expanded FOODS Full-Grid Refresh

The default `FOODS_1` / `CA_1-CA_3` subset has fewer than 500 unique items, so a true 500-item
run expands within the same `FOODS` category across `FOODS_1`, `FOODS_2`, and `FOODS_3`.
Expanded full-grid chunks use a config-hash-separated path and must not reuse the historical
FOODS_1-only legacy chunk/cache path.

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 4 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 5 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 6 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 7 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 8 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --chunk-size 50 --chunk-index 9 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Expected outputs:

```text
artifacts/phase8_scale/runs/full/max_items_500/config_7bee1630b51d247a70870cb5/chunk_*/
artifacts/phase8_scale/merged/m5_scale_stability_500.csv
reports/tables/m5_scale_stability.csv
reports/tables/selection_regret.csv
```

After this run, formal reports should show `100=completed`, `250=completed`, and `500=completed`.

## Phase 9 LightGBM Baselines

Validate the LightGBM feature and report plumbing with:

```bash
python3 -m pytest tests/test_lightgbm_forecasts.py -v
python3 -m src.forecasting.lightgbm_models --help
python3 -m src.forecasting.lightgbm_models --check-dependency
python3 -m src.evaluation.lightgbm_decision --help
```

Generate the committed structural smoke report with:

```bash
python3 -m src.evaluation.lightgbm_decision --demo --structural-smoke-estimator --output reports/lightgbm_decision_report.md
```

Generate the native local-M5 LightGBM report with:

```bash
python3 -m src.evaluation.lightgbm_decision --real-m5 --max-items 20 --lead-time-days 3 --output reports/lightgbm_decision_report.md
```

If the dependency check fails on macOS with a missing `libomp.dylib`, install the OpenMP runtime
first and rerun the report without `--structural-smoke-estimator`. The native path also requires
`scikit-learn` because LightGBM's sklearn wrapper imports it. The structural smoke flag is only for
validating repo plumbing when native LightGBM cannot load locally; keep reports honest about which
path was used.

## Phase 10 Decision Regret

Validate the decision-regret utilities with:

```bash
python3 -m pytest tests/test_decision_regret.py -v
python3 -m src.evaluation.decision_regret --help
```

Generate the committed synthetic no-data report and source table with:

```bash
python3 -m src.evaluation.decision_regret --demo --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
```

Generate the real-evidence selection analysis from a refreshed Phase 8 scale table with:

```bash
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
```

Interpretation rules:

- Selection rows use validation-period metrics only.
- Reported costs for selected rows come from the held-out test table.
- `oracle_best_cost` is a retrospective test oracle upper bound, not a deployable selector.
- `regret_reduction_vs_rmse_selection` compares decision-cost selection directly against RMSE-only selection.
- The `--from-scale-table` mode is a selection analysis over refreshed decision-evidence rows when
  no separate validation/test split is available; do not describe it as a full rolling validation
  experiment.

## Phase 10B Rolling Validation/Test Decision Regret

Validate the rolling decision-regret utilities with:

```bash
python3 -m pytest tests/test_rolling_decision_regret.py -v
python3 -m src.evaluation.rolling_decision_regret --help
```

Generate the synthetic no-data artifact:

```bash
python3 -m src.evaluation.rolling_decision_regret --demo --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
```

Generate the local real-M5 rolling artifact when ignored M5 CSVs are available:

```bash
python3 -m src.evaluation.rolling_decision_regret --real-m5 --max-items 20 --lead-time-days 1 --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
```

Interpretation rules:

- This report is separate from `reports/decision_regret_report.md`.
- Same-surface decision regret selects and evaluates over one refreshed evidence surface.
- Rolling validation/test decision regret selects on validation-window rows and evaluates the same candidate on later test-window rows.
- `oracle_best_test_cost` is a retrospective test-window benchmark for regret calculation, not a deployable selector.
- Inventory costs remain simulated scenario outcomes, not true Walmart replenishment logs.

## Phase 11 Constrained Replenishment

Validate the constrained replenishment optimizer with:

```bash
python3 -m pytest tests/test_replenishment_optimizer.py -v
python3 -m src.optimization.replenishment_optimizer --help
```

Generate the committed synthetic no-data report and source table with:

```bash
python3 -m src.optimization.replenishment_optimizer --demo --report-output reports/constrained_replenishment_report.md --table-output reports/tables/constrained_replenishment.csv
```

Interpretation rules:

- Independent newsvendor and service-level rows are unconstrained reference policies.
- Constrained greedy and constrained optimization rows use identical budget, storage, and order-capacity limits.
- The optimization path is a deterministic marginal-benefit allocator, not a full MILP solver.
- Reported costs are simulated scenario costs, not true Walmart replenishment costs.
- Use `cost_saving_vs_greedy`, utilization metrics, and service-level violation rate to explain allocation trade-offs.

## Phase 12 Backorders and Service Contracts

Validate the backorder simulator with:

```bash
python3 -m pytest tests/test_backorder_simulator.py -v
python3 -m src.inventory.backorder_simulator --help
```

Generate the committed synthetic no-data report and source table with:

```bash
python3 -m src.inventory.backorder_simulator --demo --report-output reports/backorder_vs_lost_sales_report.md --table-output reports/tables/backorder_vs_lost_sales.csv
```

Interpretation rules:

- `lost_sales` rows treat unmet demand as gone immediately.
- `backorder` rows carry unmet demand as FIFO backlog and allow future arrivals to fulfill it.
- Use `on_time_fill_rate` to measure immediate service and `eventual_fill_rate` to measure delayed fulfillment.
- Use `average_delay_days`, `backlog_units`, and `backlog_clearance_rate` to explain service-contract risk.
- Policy ranking differences are scenario-dependent and must be reported as simulated assumptions, not real Walmart outcomes.

## Phase 13 Calendar-Regime Stress

Validate the calendar-regime stress utilities with:

```bash
python3 -m pytest tests/test_regime_stress.py -v
python3 -m src.evaluation.regime_stress --help
```

Generate the committed synthetic no-data report and source table with:

```bash
python3 -m src.evaluation.regime_stress --demo --report-output reports/calendar_regime_stress_report.md --table-output reports/tables/calendar_regime_stress.csv
```

Interpretation rules:

- Regime windows must be selected from known calendar fields, known SNAP fields, current/lagged price fields, or lagged demand features.
- Do not use raw future demand to define stress windows.
- Compare uncertainty methods and policies on identical `regime_name`, `window_start`, and `window_end` slices.
- Treat the committed report as a synthetic no-data artifact until it is regenerated on a real M5 subset.
- Costs remain simulated scenario outcomes, not true Walmart inventory costs.

## Phase 14 Bootstrap Robustness

Validate the bootstrap stability utilities with:

```bash
python3 -m pytest tests/test_bootstrap_stability.py -v
python3 -m src.evaluation.bootstrap_stability --help
```

Generate the committed synthetic no-data report and source tables with:

```bash
python3 -m src.evaluation.bootstrap_stability --demo --report-output reports/bootstrap_stability_report.md --summary-output reports/tables/bootstrap_summary.csv --runs-output reports/tables/bootstrap_runs.csv
```

Interpretation rules:

- Bootstrap runs resample existing decision-evidence rows and record `random_seed`, `subset_rule`, item/store/category/cutoff coverage, and sample size.
- Use `rank_disagreement_rate`, `cost_regret_vs_best`, `stockout_cost_reduction`, and `fill_rate_delta` to describe stability across repeated subsets.
- Confidence intervals are repeated-sample stability summaries, not causal confidence intervals.
- Treat the committed report as a synthetic no-data artifact until it is regenerated from larger real M5 evidence tables.
- Costs remain simulated scenario outcomes, not true Walmart inventory costs.

## Phase 15 Final Evidence Package

Generate the final evidence package with:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Validate the package runner with:

```bash
python3 -m pytest tests/test_final_evidence_package.py -v
python3 -m src.evaluation.run_all_reports --help
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Expected generated files:

```text
reports/final_report.md
reports/rolling_decision_regret_report.md
artifacts/manifest.json
artifacts/run_configs/
artifacts/report_tables/
artifacts/plots/README.md
artifacts/plots/rmse_rank_vs_inventory_cost_rank.png
artifacts/plots/rank_disagreement_by_lead_time.png
artifacts/plots/cost_regret_by_uncertainty_source.png
artifacts/plots/stockout_cost_vs_fill_rate.png
```

Interpretation rules:

- Use `artifacts/manifest.json` as the source of truth for final report paths, source tables, reproduction commands, and limitations.
- The runner preserves an existing bounded local-M5 scale-stability report when present; otherwise it falls back to the synthetic scale-stability demo path.
- `artifacts/report_tables/` contains plot-ready CSV sources and `artifacts/plots/` contains PNG summaries generated from the scale-stability source table.
- All inventory costs remain simulated scenario outcomes, not true Walmart inventory costs.
- Raw M5 CSVs must remain local ignored inputs.

## Phase 16 Resume and Interview Closeout

Validate the resume and interview artifacts with:

```bash
python3 -m pytest tests/test_phase16_closeout_docs.py -v
```

Expected generated files:

```text
docs/case_study.md
docs/interview_qa.md
docs/resume_bullets.md
docs/project_one_pager.md
```

Interpretation rules:

- The case study must support 10-minute, 20-minute, and 40-minute interview versions.
- Interview Q&A must cover RMSE, conformal intervals, LightGBM, M5 limitations, leakage, lead time, lost sales, backorders, decision regret, real company data, and productionization.
- Resume bullets must describe simulated inventory cost and M5 limitations honestly.
- Do not claim true Walmart inventory costs or true Walmart replenishment decisions.

## Optional Phase 17 Rolling-Horizon Deployment Simulation

The selected optional extension is online rolling-horizon deployment simulation. Do not implement
the other optional extensions unless the roadmap is explicitly reopened.

Validate with:

```bash
python3 -m pytest tests/test_rolling_horizon_simulation.py -v
python3 -m src.evaluation.rolling_horizon --help
```

Generate the committed synthetic no-data report and source table with:

```bash
python3 -m src.evaluation.rolling_horizon --demo --report-output reports/rolling_horizon_report.md --table-output reports/tables/rolling_horizon.csv
```

Refresh the final evidence package after generating the rolling-horizon report:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Interpretation rules:

- Each review date may use demand observed through that date, but not future demand.
- Forecast origin, forecast history end date, lead time, order arrival date, and daily cost must be recorded.
- The report is a deployment-style simulation artifact, not a claim about true Walmart operations.
- Costs remain simulated scenario outcomes, not true Walmart inventory costs.

## Common Failure Handling

### M5 Files Are Missing

Stop and report:

```text
M5 files are not present under data/raw/m5.
No data-dependent code path was executed.
Next step: add the M5 CSV files locally or provide a configured data path.
```

### Forecast Metrics Improve But Decision Cost Worsens

Do not treat this as a bug by default. This is the central project hypothesis. Record:

- Forecast model.
- Policy.
- Cost scenario.
- Lead time.
- RMSE / WAPE.
- Total cost.
- Holding cost.
- Stockout cost.
- Fill rate.

### Simulator Results Look Too Good

Check:

- Initial inventory assumptions.
- Whether demand is being fulfilled before arrivals are processed.
- Whether lead-time orders arrive on the correct day.
- Whether future actual demand leaked into order quantities.
- Whether stockout and holding costs are both counted.

## Updating Task Memory

After any meaningful work, update `TASK_MEMORY.md` with:

- Current branch.
- Current phase.
- What changed.
- Validation commands and results.
- Known limitations.
- Next recommended action.
