# Decision-Focused Inventory Optimization under Uncertainty

O1 is a decision-focused OR/ML project built around one question:

```text
Can the lowest-RMSE forecast still produce higher inventory cost?
```

Sharp thesis: lowest forecast error does not imply lowest inventory cost.

Boundary: this is a simulated inventory decision layer, not true retailer operations logs.

![RMSE rank vs inventory cost rank disagreement](artifacts/plots/rmse_rank_vs_inventory_cost_rank.png)

The project uses M5 retail demand data as the demand source and evaluates inventory policies under explicit simulation assumptions for lead time, holding cost, stockout cost, and service levels. M5 does not provide real inventory logs, real replenishment lead times, or true stockout penalties, so inventory outcomes in this repo are simulated and must be reported as scenario-based results.

## Public Reproduction Paths

Use the synthetic path first. It requires no raw M5 CSVs and verifies the public report package:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Use the optional real-M5 path only when local ignored M5 files exist under `data/raw/m5/`. This refreshes reports from the already merged chunked 500-item expanded-FOODS evidence. This path does not commit or distribute raw M5 data:

```bash
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

## Current Phase

Current phase: all required and optional roadmap phases are complete. The evidence closeout pass now includes chunked 100-item, 250-item, and 500-item real-M5 Phase 8 full-grid artifacts across 3 lead times, 3 cost scenarios, and 3 uncertainty sources. The official scale-stability report is now built from ten completed 50-item 500-grid chunks and marks `max_items=500` as completed. The 500 run expands from the historical `FOODS_1` subset to `FOODS_1/FOODS_2/FOODS_3` within `FOODS` for stores `CA_1/CA_2/CA_3`, because the original `FOODS_1` subset has fewer than 500 unique items. The earlier bounded 250-item smoke-grid probe remains stored separately at `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`; it is superseded by full-grid evidence and still must not be mixed with formal full-grid evidence. Phase 10B adds a separate rolling validation/test decision-regret report on a local 20-item M5 subset, while the original same-surface decision-regret report now refreshes from the formal 500-item full-grid table. Final PNG plots and formal Phase 8 tables continue to refresh from completed full-grid evidence by default.

## Reviewer Quickstart

Read these first:

1. `reports/final_report.md` for the end-to-end forecast-to-decision story.
2. `artifacts/manifest.json` for every final report, source table, limitation, and reproduction command.
3. `reports/m5_scale_stability_report.md` for refreshed bounded local-M5 rank-disagreement evidence.
4. `docs/s_case_study.md` for the concise public case study and first rank-disagreement visual.
5. `docs/project_one_pager.md` and `docs/interview_qa.md` for interview-ready framing.

Regenerate the final evidence package:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Validate the package:

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- .
git status --short -- data/raw/m5
```

Interpretation rule: all inventory costs are simulated scenario outcomes based on M5 demand or synthetic no-data fixtures; they are not true Walmart inventory logs.

Completed foundations:

- M5 CSV loading.
- Item-store daily demand tables.
- Leakage-safe calendar and price features.
- Intermittent-demand features based only on past demand.
- Rolling train / validation / test splits.
- Aggregation by item, store, department, and category.
- Naive, seasonal naive, and moving-average forecast baselines.
- Residual-calibrated quantile forecasts based on pre-cutoff forecast residuals.
- Split conformal prediction intervals based on pre-cutoff absolute forecast residuals.
- Point forecast metrics aligned by `id/date`.
- Pinball loss, quantile coverage, and quantile calibration error.
- Two-sided interval coverage and mean interval width.
- Lost-sales inventory simulator with lead-time order pipeline.
- Daily inventory state, cost components, fill rate, and service-level summaries.
- Multi-policy comparison against the same forecast table.
- Point forecast plus safety stock, newsvendor quantile, service-level, and CVaR-style robust policies.
- Policy comparison summaries include total cost, holding cost, stockout cost, fill rate, service level, and tail shortage risk.
- Cost scenario, lead-time sensitivity, demand-shock, and cost-ratio stress-test runners.
- Plot-ready stress-test tables for cost frontier and robustness analysis.
- Main experiment runner that joins forecast metrics and inventory decision metrics.
- RMSE rank vs inventory cost rank table across models, policies, and cost scenarios.
- Synthetic no-data demo for the main experiment CLI.
- Decision-focused selection utilities that compare RMSE-selected models against downstream-cost-selected models.
- Cost-ratio quantile selection and policy-parameter grid tuning based on validation inventory cost.
- Final report table builders and Markdown report renderer.
- Synthetic final report artifact at `reports/final_report_demo.md`.
- Real M5 local CSV smoke covering a 20-item / 3-store `FOODS_1` subset through loader, deterministic baselines, inventory policies, and the RMSE-vs-cost main table.
- Real M5 static report artifact at `reports/m5_subset_report.md`, including rank-disagreement examples where RMSE rank and inventory-cost rank diverge under high-stockout costs.
- Real M5 report comparison between `heuristic_point_envelope` and `residual_calibrated_quantile` uncertainty sources.
- Real M5 report comparison now also includes `split_conformal_interval` forecasts, with conformal upper bounds exposed as policy-ready `q_*` columns.
- Phase 8 scale-stability tables summarize rank-disagreement rate, cost regret, best-RMSE model, best-inventory-cost model, fill-rate deltas, stockout-cost reductions, and coverage/calibration errors across lead-time and cost-scenario slices.
- Refreshed chunked Phase 8 artifact at `reports/m5_scale_stability_report.md`, with source CSV tables under `reports/tables/`; the current official report table records `max_items=[500]`, lead times `[1, 3, 7]`, all three committed cost scenarios, and all three uncertainty sources.
- Chunked Phase 8 runner artifacts under `artifacts/phase8_scale/` record completed 100-item, 250-item, and 500-item full-grid runs. The 500 run is split into ten 50-item chunks under `artifacts/phase8_scale/runs/full/max_items_500/config_7bee1630b51d247a70870cb5/`. The merged CSV at `artifacts/phase8_scale/merged/m5_scale_stability_500.csv` is the current official Phase 8 evidence source; the 100 and 250 merged CSVs are retained as historical completed evidence. Detail rows are chunk-level rows: `max_items=500` records configured item coverage, while `item_count` records the chunk size.
- Phase 8C/8D/8F runtime report at `reports/phase8_runtime_report.md`, with hotspot table `reports/tables/phase8_runtime_hotspots.csv` and benchmark table `reports/tables/phase8_runtime_benchmark.csv`. The report includes historical 100/250 runtime evidence, the 250 smoke-grid probe runtime, the completed expanded 500-item full-grid chunk runtime profile, and a small fixture benchmark. The fixture benchmark is not full-M5 runtime proof.
- Phase 8D bounded 250-item smoke-grid probe at `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`. This artifact uses `lead_time_days=[1]`, `scenario=[balanced]`, and `forecast_uncertainty_source=[split_conformal_interval]`; it is superseded by `artifacts/phase8_scale/merged/m5_scale_stability_250.csv` and must not be mixed into formal full-grid reports.
- Leakage-safe direct-horizon LightGBM point and quantile baselines, plus LightGBM residual-calibrated and split-conformal variants.
- Phase 9 native LightGBM report at `reports/lightgbm_decision_report.md`, comparing LightGBM rows with naive, seasonal naive, and moving average baselines in the same simulator.
- Phase 10 real-evidence selection analysis at `reports/decision_regret_report.md`, with source table `reports/tables/selection_regret.csv` built from the refreshed Phase 8 scale table.
- Phase 10B rolling validation/test decision-regret report at `reports/rolling_decision_regret_report.md`, with source table `reports/tables/rolling_decision_regret.csv`. This report selects forecast-policy candidates on a validation window and evaluates them on a later test window; it is methodologically distinct from the same-surface Phase 10 report.
- Phase 11 constrained replenishment report at `reports/constrained_replenishment_report.md`, with source table `reports/tables/constrained_replenishment.csv`.
- Phase 12 backorder-vs-lost-sales report at `reports/backorder_vs_lost_sales_report.md`, with source table `reports/tables/backorder_vs_lost_sales.csv`.
- Phase 13 calendar-regime stress report at `reports/calendar_regime_stress_report.md`, with source table `reports/tables/calendar_regime_stress.csv`.
- Phase 14 bootstrap stability report at `reports/bootstrap_stability_report.md`, with source tables `reports/tables/bootstrap_summary.csv` and `reports/tables/bootstrap_runs.csv`.
- Phase 15 final evidence package at `artifacts/manifest.json`, with copied run configs under `artifacts/run_configs/`, source tables under `artifacts/report_tables/`, and `reports/final_report.md`.
- Final PNG evidence plots under `artifacts/plots/`, generated from the Phase 8 scale-stability source table.
- Phase 16 resume/interview closeout docs under `docs/`.
- Optional Phase 17 rolling-horizon deployment simulation at `reports/rolling_horizon_report.md`, with source table `reports/tables/rolling_horizon.csv`.

Phase 6 still supports transparent heuristic uncertainty envelopes around deterministic point
forecasts when quantile columns are missing. The real M5 report now also includes
`residual_calibrated_quantile` forecasts, calibrated from pre-cutoff residuals, so the heuristic
envelope can be compared against empirical probabilistic baselines. Split conformal interval rows
use pre-cutoff absolute residuals and report interval coverage/width alongside decision cost.

## Local Data

Keep raw M5 files out of git.

Expected local layout:

```text
data/raw/m5/
  calendar.csv
  sell_prices.csv
  sales_train_validation.csv
```

The local smoke run used these ignored files under `data/raw/m5/`:

- `calendar.csv`
- `sell_prices.csv`
- `sales_train_validation.csv`

Do not commit raw M5 data. The committed `reports/m5_subset_report.md` artifact is generated from local ignored CSV inputs and should be described as a small M5 subset report, not a full M5 study.

## Validation

Run:

```bash
python3 -m pytest
python3 -m ruff check .
git diff --check
```

Main experiment smoke:

```bash
python3 -m src.evaluation.main_experiment --help
python3 -m src.evaluation.main_experiment --demo
```

Decision-focused learning smoke:

```bash
python3 -m src.evaluation.decision_focused_learning --help
python3 -m src.evaluation.decision_focused_learning --demo
```

Probabilistic forecast smoke:

```bash
python3 -m src.forecasting.calibration --help
python3 -m src.forecasting.conformal_intervals --help
python3 -m pytest tests/test_probabilistic_forecasts.py -v
```

Final report smoke:

```bash
python3 -m src.reports.report_builder --help
python3 -m src.reports.report_builder --demo
```

Real M5 report smoke:

```bash
python3 -m src.reports.report_builder --real-m5 --max-items 20 --conformal-level 0.50 --conformal-level 0.80 --conformal-level 0.90 --conformal-level 0.95 --output reports/m5_subset_report.md
```

Scale-stability smoke:

```bash
python3 -m src.evaluation.scale_stability --demo
python3 -m src.evaluation.scale_stability --real-m5 --max-items 20 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

Full intended Phase 8 refresh, when runtime budget allows:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --max-items 250 --max-items 500 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

Chunked Phase 8 full-grid resume path:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

The 500-item chunked command is now the official bounded full-grid evidence path. The 500 run must include all three FOODS departments because the default `FOODS_1` / `CA_1-CA_3` subset has fewer than 500 unique items.

Chunked 250-item Phase 8 full-grid path:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --chunk-size 50 --chunk-index 4 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 250 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

Chunked expanded 500-item Phase 8 full-grid path:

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
```

Bounded 250-item smoke-grid probe:

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 1 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 2 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 3 --resume
python3 -m src.evaluation.scale_stability --real-m5 --max-items 250 --smoke-grid --chunk-index 4 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 250 --smoke-grid
```

This writes `artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv`. It validates larger-subset plumbing and runtime only. The full-grid 250 artifact is separate at `artifacts/phase8_scale/merged/m5_scale_stability_250.csv`.

Phase 8C runtime hotspot and benchmark artifacts:

```bash
python3 -m src.evaluation.phase8_runtime --help
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark --benchmark-output reports/tables/phase8_runtime_benchmark.csv
```

The Phase 8 runtime report explains where chunk runtime goes and why the 500 run uses config-hash-separated full-grid artifacts when expanding beyond the historical `FOODS_1` subset.

LightGBM forecast smoke:

```bash
python3 -m src.forecasting.lightgbm_models --help
python3 -m src.forecasting.lightgbm_models --check-dependency
python3 -m src.evaluation.lightgbm_decision --help
python3 -m src.evaluation.lightgbm_decision --demo --structural-smoke-estimator --output reports/lightgbm_decision_report.md
python3 -m src.evaluation.lightgbm_decision --real-m5 --max-items 20 --lead-time-days 3 --output reports/lightgbm_decision_report.md
```

Native LightGBM execution requires the optional `lightgbm` package, `scikit-learn`, and, on macOS,
the OpenMP runtime `libomp`.

Decision-regret smoke:

```bash
python3 -m src.evaluation.decision_regret --help
python3 -m src.evaluation.decision_regret --demo --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
```

Rolling validation/test decision-regret smoke:

```bash
python3 -m src.evaluation.rolling_decision_regret --help
python3 -m src.evaluation.rolling_decision_regret --demo --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
python3 -m src.evaluation.rolling_decision_regret --real-m5 --max-items 20 --lead-time-days 1 --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
```

Plot artifact generation:

```bash
python3 -m src.reports.plots --table-path reports/tables/m5_scale_stability.csv --plot-dir artifacts/plots
```

Constrained replenishment smoke:

```bash
python3 -m src.optimization.replenishment_optimizer --help
python3 -m src.optimization.replenishment_optimizer --demo --report-output reports/constrained_replenishment_report.md --table-output reports/tables/constrained_replenishment.csv
```

Backorder fulfillment smoke:

```bash
python3 -m src.inventory.backorder_simulator --help
python3 -m src.inventory.backorder_simulator --demo --report-output reports/backorder_vs_lost_sales_report.md --table-output reports/tables/backorder_vs_lost_sales.csv
```

Calendar-regime stress smoke:

```bash
python3 -m src.evaluation.regime_stress --help
python3 -m src.evaluation.regime_stress --demo --report-output reports/calendar_regime_stress_report.md --table-output reports/tables/calendar_regime_stress.csv
```

Bootstrap stability smoke:

```bash
python3 -m src.evaluation.bootstrap_stability --help
python3 -m src.evaluation.bootstrap_stability --demo --report-output reports/bootstrap_stability_report.md --summary-output reports/tables/bootstrap_summary.csv --runs-output reports/tables/bootstrap_runs.csv
```

Final evidence package smoke:

```bash
python3 -m src.evaluation.run_all_reports --help
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Resume/interview closeout smoke:

```bash
python3 -m pytest tests/test_phase16_closeout_docs.py -v
```

Rolling-horizon extension smoke:

```bash
python3 -m pytest tests/test_rolling_horizon_simulation.py -v
python3 -m src.evaluation.rolling_horizon --help
python3 -m src.evaluation.rolling_horizon --demo --report-output reports/rolling_horizon_report.md --table-output reports/tables/rolling_horizon.csv
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```
