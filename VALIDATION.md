# VALIDATION.md

This file defines the validation commands for O1.

## Current Docs-Only Validation

The repository currently contains planning and workflow files only. Until the Python scaffold exists, every documentation or planning change must pass:

```bash
git status --short
git diff --check
for f in AGENTS.md ROADMAP.md TASK_MEMORY.md VALIDATION.md RUNBOOK.md; do test -s "$f" || exit 1; done
```

Expected result:

```text
git diff --check exits 0
all required workflow files exist and are non-empty
```

## After Python Scaffold Exists

Run these after `pyproject.toml`, `src/`, and `tests/` exist:

```bash
python3 -m pytest
python3 -m ruff check .
git diff --check
```

If a formatter is configured:

```bash
python3 -m ruff format --check .
```

## Data Pipeline Smoke Checks

Run these once the matching scripts or modules exist:

```bash
python3 -m src.data.m5_loader --help
python3 -m src.data.split --help
```

Expected result:

```text
commands exit 0
no future-leakage warnings are ignored
subset config can be loaded
```

## Forecasting Smoke Checks

Run these once forecast modules exist:

```bash
python3 -m pytest tests/test_no_forecast_leakage.py -v
python3 -m pytest tests/test_forecast_baselines.py -v
python3 -m src.forecasting.naive --help
python3 -m src.forecasting.seasonal_naive --help
python3 -m src.forecasting.moving_average --help
```

Expected result:

```text
forecast outputs have the configured horizon
forecast features do not use future demand
forecast metrics are aligned on id/date before evaluation
```

## Inventory Simulator Smoke Checks

Run these once simulator modules exist:

```bash
python3 -m pytest tests/test_inventory_simulator.py -v
python3 -m pytest tests/test_cost_model.py -v
python3 -m src.inventory.simulator --help
```

Expected result:

```text
lost-sales accounting is correct
lead-time arrivals are correct
cost components sum to total cost
same forecast table can be evaluated under multiple policy settings
```

## Inventory Policy Smoke Checks

Run these once Phase 4 policy modules exist:

```bash
python3 -m pytest tests/test_newsvendor_policy.py -v
python3 -m src.inventory.policies --help
python3 -m src.inventory.policies --list
```

Expected result:

```text
newsvendor critical-ratio policy returns a valid order-up-to quantity
point+safety-stock, service-level, and CVaR-style policies expose comparable simulator outputs
```

## Stress Test Smoke Checks

Run these once Phase 5 stress-test modules exist:

```bash
python3 -m pytest tests/test_stress_tests.py -v
python3 -m src.evaluation.stress_tests --help
python3 -m src.evaluation.stress_tests
```

Expected result:

```text
cost scenarios load from config
lead-time sensitivity outputs plot-ready summary tables
demand-shock robustness is compared against baseline demand
cost-ratio sensitivity records critical ratio and total cost
```

## Main Experiment Smoke Checks

Run these once Phase 6 main experiment modules exist:

```bash
python3 -m pytest tests/test_main_experiment.py -v
python3 -m src.evaluation.main_experiment --help
python3 -m src.evaluation.main_experiment --demo
```

Expected result:

```text
forecast metrics and decision metrics are joined by model
RMSE rank is computed across forecast models
inventory cost rank is computed within identical scenario/policy settings
the synthetic demo runs without local M5 files
heuristic quantile envelopes are labelled as assumptions, not calibrated intervals
```

## Decision-Focused Learning Smoke Checks

Run these once Phase 7 decision-focused selection modules exist:

```bash
python3 -m pytest tests/test_decision_focused_learning.py -v
python3 -m src.evaluation.decision_focused_learning --help
python3 -m src.evaluation.decision_focused_learning --demo
```

Expected result:

```text
RMSE-selected and decision-cost-selected model choices are compared
decision-cost savings are reported explicitly
cost-ratio quantile selection uses holding and stockout costs
policy parameter tuning selects the lowest validation total cost
the synthetic demo runs without local M5 files
```

## Probabilistic Forecast Smoke Checks

Run these once residual-calibrated quantile forecasts and split conformal intervals exist:

```bash
python3 -m pytest tests/test_probabilistic_forecasts.py -v
python3 -m src.forecasting.calibration --help
python3 -m src.forecasting.conformal_intervals --help
```

Expected result:

```text
residual-calibrated quantile forecasts use only pre-cutoff calibration residuals
split conformal intervals use only pre-cutoff absolute residuals
forecast metrics include pinball loss, quantile coverage, and calibration error
forecast metrics include two-sided interval coverage and mean interval width
calibrated forecast rows are labelled residual_calibrated_quantile
conformal forecast rows are labelled split_conformal_interval
```

## Report Validation

Before claiming a phase report is complete:

```bash
python3 -m pytest tests/test_final_report.py -v
python3 -m src.reports.report_builder --help
python3 -m src.reports.report_builder --demo
git diff --check
```

Also verify that the report includes:

- Forecast metrics and decision metrics.
- Simulation assumptions.
- Cost scenarios.
- Known limitations.
- Reproducibility instructions.

Expected result:

```text
final-report tables include forecast metrics and inventory decision metrics
the Markdown report includes assumptions, cost scenarios, limitations, and reproducibility commands
the synthetic demo report path runs without local M5 files
```

## Real M5 Report Validation

Run this only when local M5 CSVs are present under `data/raw/m5/`:

```bash
python3 -m src.data.m5_loader --preview-rows 5
python3 -m src.reports.report_builder --real-m5 --max-items 20 --conformal-level 0.50 --conformal-level 0.80 --conformal-level 0.90 --conformal-level 0.95 --output reports/m5_subset_report.md
```

Expected result:

```text
the loader prints real item-store rows with calendar and price features
the report writes reports/m5_subset_report.md
the report states that inventory costs are simulated assumptions
the report includes rank-disagreement examples for RMSE rank vs inventory-cost rank
the report includes split_conformal_interval rows and interval coverage metrics
raw M5 CSVs remain untracked
```

## Scale-Stability Validation

Run these once Phase 8 scale-stability tables exist:

```bash
python3 -m pytest tests/test_scale_stability.py -v
python3 -m src.evaluation.scale_stability --help
python3 -m src.evaluation.scale_stability --demo
```

For local M5 smoke runs:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 20 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

For the full intended local evidence refresh, when runtime budget allows:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --max-items 250 --max-items 500 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

For chunked 100-item full-grid evidence:

```bash
python3 -m pytest tests/test_phase8_scale_runner.py -v
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

Expected result:

```text
scale-stability tables include rank_disagreement_rate, cost_regret_vs_best, best_rmse_model, best_inventory_cost_model, fill_rate_delta, stockout_cost_reduction, coverage_error, and calibration_error
the report states exact subset size, lead times, cost scenarios, and simulation assumptions
merged chunk artifacts are marked complete only when item coverage and the expected lead-time/scenario/uncertainty grid are complete
smoke-grid or mixed-grid merged artifacts are marked partial with an explicit grid_incomplete note
100-item chunked full-grid reports state that rows are chunk-level decision-evidence rows
the report does not describe simulated inventory costs as real Walmart inventory costs
raw M5 CSVs remain untracked
```

## Phase 8C Runtime Validation

Run these after changing the Phase 8 runner, simulator, runtime profiler, or cache keys:

```bash
python3 -m pytest tests/test_phase8_runtime.py -v
python3 -m pytest tests/test_phase8_scale_runner.py -v
python3 -m pytest tests/test_inventory_simulator.py -v
python3 -m src.evaluation.phase8_runtime --help
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

Expected result:

```text
phase8_runtime_hotspots.csv includes stage, max_items, chunk_index, lead_time_days, cost_scenario, uncertainty_source, forecast_model, policy_name, elapsed_seconds, percent_of_total_runtime, row_count, and item_store_series_count
phase8_runtime_report.md identifies simulate_policy as the dominant 100-item hotspot when current profile artifacts are available
phase8_runtime_benchmark.csv records baseline_runtime_seconds, optimized_runtime_seconds, speedup, and notes
cache keys change when lead time, cost scenario, uncertainty source, or grid mode changes
summary-only simulator outputs match the trace-producing simulator on fixture data for core cost, fill-rate, lost-sales, and ending-inventory metrics
the report does not claim 250 or 500 evidence exists
```

## Phase 8D Smoke-Grid Validation

Run these after changing smoke-grid chunking, merge paths, report status, or formal-evidence
filtering:

```bash
python3 -m pytest tests/test_phase8_scale_runner.py -v
python3 -m pytest tests/test_scale_stability.py -v
python3 -m pytest tests/test_decision_regret.py -v
python3 -m src.evaluation.scale_stability --help
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

For the bounded local-M5 250-item probe:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 4 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250 --smoke-grid
```

Expected result:

```text
smoke-grid and full-grid cache keys differ
smoke-grid chunk directories include grid mode and config hash
smoke-grid merge writes artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv
full-grid 250 is not marked completed unless artifacts/phase8_scale/merged/m5_scale_stability_250.csv exists
reports/tables/m5_scale_stability.csv remains formal full-grid evidence only
reports/tables/selection_regret.csv is built from formal full-grid evidence by default
reports/phase8_runtime_report.md compares 100-item full-grid historical runtime, 250-item smoke-grid actual runtime, and fixture benchmark runtime
raw M5 CSVs remain untracked
```

## Phase 8E 250 Full-Grid Evidence Validation

Run after refreshing the formal 250-item full-grid chunks:

```bash
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 250 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

Expected result:

```text
artifacts/phase8_scale/merged/m5_scale_stability_250.csv exists
reports/tables/m5_scale_stability.csv has max_items=[250]
reports/tables/m5_scale_stability.csv has 1620 rows for the current five-chunk 250 run
reports/tables/selection_regret.csv has max_items=[250]
reports/m5_scale_stability_report.md marks 100=completed, 250=completed, and 500=not_run
artifacts/manifest.json records the 250 full-grid artifact as the formal full-grid source
artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv remains separate
raw M5 CSVs remain untracked
```

## Phase 8F 500 Expanded Full-Grid Evidence Validation

Run after refreshing the formal 500-item expanded FOODS chunks:

```bash
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Expected result:

```text
artifacts/phase8_scale/merged/m5_scale_stability_500.csv exists
reports/tables/m5_scale_stability.csv has max_items=[500]
reports/tables/m5_scale_stability.csv has 3240 rows for the current ten-chunk 500 run
reports/tables/selection_regret.csv has max_items=[500]
reports/m5_scale_stability_report.md marks 100=completed, 250=completed, and 500=completed
artifacts/manifest.json records the 500 full-grid artifact as the formal full-grid source
artifacts/phase8_scale/runs/full/max_items_500/config_7bee1630b51d247a70870cb5 contains chunk_000 through chunk_009
raw M5 CSVs remain untracked
```

## LightGBM Forecast Validation

Run these once Phase 9 LightGBM baseline modules exist:

```bash
python3 -m pytest tests/test_lightgbm_forecasts.py -v
python3 -m src.forecasting.lightgbm_models --help
python3 -m src.forecasting.lightgbm_models --check-dependency
python3 -m src.evaluation.lightgbm_decision --help
python3 -m src.evaluation.lightgbm_decision --demo --structural-smoke-estimator --output reports/lightgbm_decision_report.md
python3 -m src.evaluation.lightgbm_decision --real-m5 --max-items 20 --lead-time-days 3 --output reports/lightgbm_decision_report.md
```

Expected result:

```text
LightGBM feature frames use no demand after the cutoff date
point, quantile, residual-calibrated, and split-conformal variants use the shared forecast schema
LightGBM rows flow through forecast metrics and inventory cost metrics
the report states that the structural smoke artifact is not an M5 leaderboard result
native LightGBM runs require the optional lightgbm package and macOS libomp runtime when applicable
```

## Decision-Regret Validation

Run these once Phase 10 decision-regret modules exist:

```bash
python3 -m pytest tests/test_decision_regret.py -v
python3 -m src.evaluation.decision_regret --help
python3 -m src.evaluation.decision_regret --demo --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
```

Expected result:

```text
synthetic validation/test runs keep validation and test tables separate
RMSE, pinball, calibration, and downstream decision-cost selectors are compared
test-period regret is computed against a clearly labelled retrospective oracle upper bound
the report does not present oracle selection as deployable
the CSV source table includes oracle_best_cost, selected_by_rmse_cost, selected_by_decision_cost, regret_vs_oracle, regret_reduction_vs_rmse_selection, and policy_selection_stability
real-evidence mode labels the artifact as a selection analysis over refreshed decision-evidence rows when no separate validation/test split is present
```

## Rolling Decision-Regret Validation

Run these once Phase 10B rolling validation/test decision-regret modules exist:

```bash
python3 -m pytest tests/test_rolling_decision_regret.py -v
python3 -m src.evaluation.rolling_decision_regret --help
python3 -m src.evaluation.rolling_decision_regret --demo --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
```

Run this only when local M5 CSVs are present:

```bash
python3 -m src.evaluation.rolling_decision_regret --real-m5 --max-items 20 --lead-time-days 1 --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
```

Expected result:

```text
selection strategies are select_by_rmse, select_by_pinball_loss, select_by_quantile_calibration_error, select_by_validation_inventory_cost, and oracle_best_test_cost
validation metrics come from validation-window rows
test inventory cost, holding cost, stockout cost, and fill rate come from later test-window rows
oracle_best_test_cost is computed from test rows only and labelled as a retrospective benchmark
regret_vs_oracle and regret_reduction_vs_rmse_selection are computed from test-window costs
reports/rolling_decision_regret_report.md clearly distinguishes same-surface decision regret from rolling validation/test decision regret
the synthetic demo runs without raw M5 CSVs
raw M5 CSVs remain untracked
```

## Plot Artifact Validation

Run these once final plot artifacts exist:

```bash
python3 -m pytest tests/test_plot_artifacts.py -v
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
```

Expected result:

```text
artifacts/plots contains rmse_rank_vs_inventory_cost_rank.png, rank_disagreement_by_lead_time.png, cost_regret_by_uncertainty_source.png, and stockout_cost_vs_fill_rate.png
plot README states that CSV source tables remain canonical evidence
```

## Constrained Replenishment Validation

Run these once Phase 11 constrained replenishment modules exist:

```bash
python3 -m pytest tests/test_replenishment_optimizer.py -v
python3 -m src.optimization.replenishment_optimizer --help
python3 -m src.optimization.replenishment_optimizer --demo --report-output reports/constrained_replenishment_report.md --table-output reports/tables/constrained_replenishment.csv
```

Expected result:

```text
candidate generation consumes the same id/date/horizon/forecast/q_* schema as inventory policies
budget, storage capacity, order capacity, and service-level floor constraints are validated
greedy and constrained optimization allocations are compared under identical constraints
the report includes budget_utilization, capacity_utilization, constrained_total_cost, service_level_violation_rate, regret_vs_unconstrained_oracle, and cost_saving_vs_greedy
the report states that the optimizer is a transparent marginal-benefit allocator, not a full MILP
```

## Backorder Fulfillment Validation

Run these once Phase 12 backorder modules exist:

```bash
python3 -m pytest tests/test_backorder_simulator.py -v
python3 -m src.inventory.backorder_simulator --help
python3 -m src.inventory.backorder_simulator --demo --report-output reports/backorder_vs_lost_sales_report.md --table-output reports/tables/backorder_vs_lost_sales.csv
```

Expected result:

```text
unmet demand becomes FIFO backlog under the backorder mode
future inventory arrivals can clear backlog and record delay-unit-days
the same forecast-policy pair can run under lost_sales and backorder fulfillment modes
summary metrics include average_delay_days, backlog_units, backlog_clearance_rate, on_time_fill_rate, and eventual_fill_rate
the report compares policy rankings under both fulfillment modes and states that costs are simulated scenario outcomes
```

## Calendar-Regime Stress Validation

Run these once Phase 13 calendar-regime stress modules exist:

```bash
python3 -m pytest tests/test_regime_stress.py -v
python3 -m src.evaluation.regime_stress --help
python3 -m src.evaluation.regime_stress --demo --report-output reports/calendar_regime_stress_report.md --table-output reports/tables/calendar_regime_stress.csv
```

Expected result:

```text
event, SNAP, price-change, volatility, intermittency, and category-spike windows are detected from known calendar/current-price/lagged-demand fields
regime definitions do not use raw future demand to select stress windows
uncertainty methods and policies are compared on identical regime windows
the report includes known_signal_columns, forecast_uncertainty_source, policy, stockout_cost, fill_rate, and total_cost
the report states that costs are simulated scenario outcomes and the committed artifact is synthetic no-data
```

## Bootstrap Robustness Validation

Run these once Phase 14 bootstrap robustness modules exist:

```bash
python3 -m pytest tests/test_bootstrap_stability.py -v
python3 -m src.evaluation.bootstrap_stability --help
python3 -m src.evaluation.bootstrap_stability --demo --report-output reports/bootstrap_stability_report.md --summary-output reports/tables/bootstrap_summary.csv --runs-output reports/tables/bootstrap_runs.csv
```

Expected result:

```text
bootstrap runs record random_seed, subset_rule, sample_size, item/store/category coverage, and cutoff coverage
summary tables include mean, standard deviation, and confidence bounds for rank_disagreement_rate, cost_regret_vs_best, stockout_cost_reduction, and fill_rate_delta
the report states that robustness summaries test whether results depend on a single hand-picked subset
the report does not present repeated-sample intervals as causal confidence intervals
the report states that costs are simulated scenario outcomes and the committed artifact is synthetic no-data
```

## Final Evidence Package Validation

Run these once Phase 15 final evidence package modules exist:

```bash
python3 -m pytest tests/test_final_evidence_package.py -v
python3 -m src.evaluation.run_all_reports --help
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Expected result:

```text
reports/final_report.md is written
reports/rolling_decision_regret_report.md is written when Phase 10B artifacts exist
artifacts/manifest.json lists final reports, source tables, run configs, reproduction commands, and limitations
artifacts/run_configs/ contains the final package config and copied run configs
artifacts/report_tables/ contains source CSV tables for the final reports
artifacts/plots/README.md documents plot sources, and PNG artifacts are generated when the scale-stability table is present
artifacts/plots contains rmse_rank_vs_inventory_cost_rank.png, rank_disagreement_by_lead_time.png, cost_regret_by_uncertainty_source.png, and stockout_cost_vs_fill_rate.png
the manifest states that inventory costs are simulated scenario outcomes, not true Walmart inventory logs
raw M5 CSVs remain untracked
```

## Resume and Interview Closeout Validation

Run these once Phase 16 closeout docs exist:

```bash
python3 -m pytest tests/test_phase16_closeout_docs.py -v
```

Expected result:

```text
docs/case_study.md exists and includes 10-minute, 20-minute, and 40-minute interview versions
docs/interview_qa.md covers RMSE, conformal intervals, LightGBM, M5 limitations, leakage, lead time, lost sales, backorders, decision regret, real company data, and productionization
docs/resume_bullets.md is honest about simulated costs and M5 limitations
docs/project_one_pager.md identifies problem, method, assumptions, main results, limitations, and reproduction steps
raw M5 CSVs remain untracked
```

## Optional Rolling-Horizon Extension Validation

Run these once Phase 17 rolling-horizon modules exist:

```bash
python3 -m pytest tests/test_rolling_horizon_simulation.py -v
python3 -m src.evaluation.rolling_horizon --help
python3 -m src.evaluation.rolling_horizon --demo --report-output reports/rolling_horizon_report.md --table-output reports/tables/rolling_horizon.csv
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Expected result:

```text
daily rolling-horizon rows record forecast_origin_date and forecast_history_end_date
forecast_history_end_date is never after the review date
lead-time arrivals, order quantities, pipeline units, cost, and fill-rate fields are recorded
reports/rolling_horizon_report.md states that costs are simulated scenario outcomes, not true Walmart inventory costs
artifacts/manifest.json includes the rolling_horizon report and source tables
raw M5 CSVs remain untracked
```
