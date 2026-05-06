# Decision-Focused Inventory Optimization under Uncertainty Roadmap

## Current State

Completed:

- Phase 0: Project direction, roadmap, task memory, and Codex workflow skeleton.
- Phase 1: Data foundation scaffold, M5 loader, leakage-safe features, rolling splits, and tests.
- Phase 2: Deterministic forecast baselines and aligned point forecast metrics.
- Phase 3: Lost-sales inventory simulator, lead-time pipeline, cost model, and policy-set comparison.
- Phase 4: Point+safety-stock, newsvendor, service-level, and CVaR-style robust policies.
- Phase 5: Cost scenario, lead-time sensitivity, demand-shock, and cost-ratio stress-test runners.
- Phase 6: Main experiment runner joining forecast metrics, policy simulations, scenarios, and RMSE-vs-cost ranks.
- Phase 7: Decision-focused model selection, cost-ratio quantile selection, and policy-parameter tuning utilities.
- Final Report: Markdown report builder, canonical report tables, and synthetic demo report artifact.
- Post-MVP Real M5 Subset Smoke: local M5 CSVs loaded and a real 20-item / 3-store item-store subset ran through the forecast-to-inventory main experiment.
- Real-M5 Static Report Artifact: generated `reports/m5_subset_report.md` from local M5 CSVs with explicit simulation assumptions and rank-disagreement examples.
- Residual-Calibrated Quantile Forecasts: nonparametric pre-cutoff residual calibration, coverage metrics, and report comparison against heuristic point-forecast envelopes.
- Split-Conformal Interval Forecasts: two-sided interval forecasts from pre-cutoff absolute residuals, interval coverage/width metrics, and report comparison against residual calibration.
- Phase 8 Scale-Stability Evidence: scale-stability tooling, bounded local-M5 artifact, and CSV source tables.
- Phase 9 LightGBM Baselines: leakage-safe direct-horizon LightGBM point/quantile code paths, residual-calibrated and split-conformal variants, tests, config, and a structural decision report artifact.
- Phase 10 Decision Regret: validation-to-test forecast-policy selection regret utilities, report, and CSV source table.
- Phase 11 Constrained Replenishment: shared budget/capacity allocation optimizer, greedy baseline, report, and CSV source table.
- Phase 12 Backorders: FIFO delayed-fulfillment simulator, lost-sales comparison, service-contract metrics, report, and CSV source table.
- Phase 13 Calendar-Regime Stress: known-calendar and lagged-feature regime slices, uncertainty/policy comparison, report, and CSV source table.
- Phase 14 Bootstrap Robustness: repeated subset sampling over item/store/category/cutoff metadata, summary confidence intervals, report, and CSV source tables.
- Phase 15 Final Evidence Package: one-command report packaging, artifact manifest, copied run configs, report-table archive, and hardened docs.
- Phase 16 Resume and Interview Closeout: case study, interview Q&A, resume bullets, one-pager, and docs tests.
- Optional Phase 17 Research Extension: selected online rolling-horizon deployment simulation, report, source table, config, tests, and final-package integration.
- Phase 10B Rolling Validation/Test Decision Regret: separate validation-window selection and later test-window evaluation, report, source table, and final-package manifest integration.
- Evidence Refresh / Empirical Closeout: connected Phase 10 decision-regret analysis to real scale-stability evidence rows, regenerated Phase 9 with native LightGBM on the local 20-item subset, generated final PNG plot artifacts, and progressed formal Phase 8 evidence from chunked 100-item evidence through completed 250-item and expanded-FOODS 500-item full-grid artifacts.
- Phase 8C Simulation Runtime Reduction: runtime hotspot report, safe simulation-summary cache keys, summary-only simulator path, benchmark artifact, and final-package manifest integration.
- Phase 8D 250-Item Smoke Probe: bounded chunked 250-item smoke-grid evidence through the summary-only path, smoke/full artifact separation, smoke-specific merged CSV, runtime report comparison, and formal-report guards that keep smoke rows out of full-grid decision-regret and plot refreshes.
- Phase 8E 250-Item Full-Grid Evidence Refresh: completed five 50-item real-M5 full-grid chunks, merged them into `artifacts/phase8_scale/merged/m5_scale_stability_250.csv`, and refreshed the formal scale-stability, same-surface decision-regret, runtime, plot, and final-package artifacts from completed full-grid evidence.
- Phase 8F 500-Item Expanded FOODS Full-Grid Evidence Refresh: completed ten 50-item real-M5 full-grid chunks over `FOODS_1/FOODS_2/FOODS_3` for `CA_1/CA_2/CA_3`, merged them into `artifacts/phase8_scale/merged/m5_scale_stability_500.csv`, and refreshed the formal scale-stability, same-surface decision-regret, runtime, plot, and final-package artifacts from completed 500-item evidence.

Current phase:

- MVP complete. All required and optional roadmap phases are complete. Optional Phase 17 selected exactly one extension: online rolling-horizon deployment simulation.

Deferred:

- Cloud deployment.

Next autonomous action:

```text
If continuing after Phase 8F, do not add new roadmap scope. The next useful work is a final evidence review/README tightening pass or a larger rolling decision-regret refresh. The current report marks the chunked 100-item, 250-item, and expanded 500-item full-grid artifacts as completed, and keeps the bounded 250-item smoke-grid probe separate.
```

## Project Positioning

**Project ID:** O1 Inventory
**Project name:** Decision-Focused Inventory Optimization under Uncertainty
**Core question:** Does the lowest-error demand forecast produce the lowest inventory cost?

This is not a forecasting leaderboard project. The project is a decision-focused OR/ML system that connects demand forecasts to inventory policies and evaluates the downstream business cost under uncertainty, lead times, asymmetric costs, and demand shocks.

Main thesis:

```text
forecast accuracy != decision quality
```

Resume-level story:

> Built an inventory decision simulator showing why lowest-RMSE demand forecasts can lose to calibrated quantile policies under stockout, holding-cost, lead-time, and demand-shock constraints.

## Dataset and Scope

Primary dataset:

```text
M5 retail demand data
```

Important framing:

```text
M5 has retail demand, calendar, prices, and hierarchy.
M5 does not have real inventory logs, real replenishment lead times, or true stockout penalties.
```

Therefore the honest project scope is:

> Use M5 demand data to simulate inventory policies under configurable lead-time, cost, and service-level assumptions.

MVP scope:

```text
level: item-store demand series
scope: 1 department or 1 category
stores: 3-10 stores
items: 100-500 SKUs
forecast horizon: 28 days
review policy: daily first, weekly optional
lead times: 1, 3, 7 days
inventory mode: lost sales first, backorders later
```

## Target System

End-to-end pipeline:

```text
demand data
-> point / probabilistic forecast
-> inventory policy
-> inventory simulator
-> cost / service-level / risk evaluation
-> stress tests
```

The central experiment is:

```text
RMSE rank vs inventory cost rank
```

Expected comparison table:

| Model | RMSE Rank | Inventory Cost Rank | Fill Rate | Stockout Cost | Holding Cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Seasonal naive | | | | | |
| LightGBM point | | | | | |
| LightGBM quantile | | | | | |
| Calibrated quantile | | | | | |

## Intended Repository Structure

```text
inventory/
  README.md
  pyproject.toml
  ROADMAP.md
  TASK_MEMORY.md

  configs/
    data_subset.yaml
    forecast_models.yaml
    inventory_policies.yaml
    cost_scenarios.yaml
    stress_tests.yaml

  src/
    data/
      m5_loader.py
      calendar_features.py
      price_features.py
      hierarchy.py
      split.py

    forecasting/
      naive.py
      seasonal_naive.py
      moving_average.py
      lightgbm_point.py
      lightgbm_quantile.py
      conformal_intervals.py
      calibration.py

    inventory/
      simulator.py
      cost_model.py
      lead_time.py
      policies.py
      newsvendor.py
      service_level.py
      cvar_policy.py

    evaluation/
      forecast_metrics.py
      decision_metrics.py
      stress_tests.py
      ablations.py
      policy_comparison.py

    reports/
      plots.py
      tables.py
      report_builder.py

  notebooks/
    01_data_exploration.ipynb
    02_forecast_baselines.ipynb
    03_inventory_simulator.ipynb
    04_policy_comparison.ipynb
    05_stress_tests.ipynb
    06_final_report.ipynb

  tests/
    test_no_forecast_leakage.py
    test_inventory_simulator.py
    test_newsvendor_policy.py
    test_cost_model.py
```

## Phase 1: Data Foundation

Goal: build a leakage-safe retail demand dataset.

Deliverables:

- [x] Load M5 sales, calendar, and prices.
- [x] Build item-store level daily demand series.
- [x] Generate calendar features that are available at prediction time.
- [x] Generate price features without future leakage.
- [x] Handle intermittent demand explicitly.
- [x] Build rolling train, validation, and test splits.
- [x] Support aggregation by item, store, department, and category.

Acceptance criteria:

- Every SKU-store has a complete daily time index.
- Future sales are never used in feature construction.
- Future prices and event information are only used if they are realistically known before the forecast date.
- Splits are reproducible from config.

## Phase 2: Forecast Baselines

Goal: produce forecasting inputs for inventory decisions, while making clear that forecasting is not the endpoint.

Models:

- [x] Naive forecast.
- [x] Seasonal naive forecast.
- [x] Moving average forecast.
- [x] LightGBM point forecast.
- [x] Residual-calibrated quantile forecast.
- [x] LightGBM quantile forecast.
- [x] Split conformal interval forecasts.
- [x] Calibration layer for probabilistic forecasts.

Forecast metrics:

- [x] RMSE.
- [x] MAE.
- [x] WAPE.
- [x] sMAPE.
- [x] Pinball loss.
- [x] Quantile coverage.
- [x] Quantile calibration error.
- [x] Two-sided interval coverage.
- [x] Mean interval width.

Acceptance criteria:

- Each deterministic baseline can produce a 28-day forecast.
- Each deterministic baseline uses the shared `id/date/horizon/forecast/model` output schema intended for the inventory simulator.
- Forecast metrics are computed after joining forecast and actual rows on the same `id/date` held-out rows.
- Probabilistic metrics are available for quantile forecasts and two-sided interval forecasts.

## Phase 3: Inventory Simulator

Goal: create a reproducible inventory environment.

State variables:

- [x] `on_hand_inventory`.
- [x] `incoming_orders`.
- [x] `lead_time`.
- [x] `daily_demand`.
- [x] `lost_sales`.
- [x] `backorders` after the lost-sales MVP works.
- [x] `holding_cost`.
- [x] `stockout_cost`.
- [x] `ordering_cost`.
- [x] `total_cost`.

MVP behavior:

```python
if demand > on_hand:
    lost_sales = demand - on_hand
    stockout_cost = lost_sales * stockout_cost_per_unit
```

Acceptance criteria:

- A SKU-store-policy simulation can run for 28 days and 90 days.
- Daily inventory state is inspectable.
- Each cost component is separately reported.
- The same forecast can be evaluated under multiple policies.

## Phase 4: Inventory Policies

Goal: move from prediction into decisions.

Policies:

- [x] Point forecast plus safety stock.
- [x] Newsvendor quantile policy.
- [x] Service-level policy.
- [x] CVaR-style robust policy.

Policy formulas:

```text
point + safety stock:
  order_up_to = forecast_over_lead_time + z * forecast_std

newsvendor:
  critical_ratio = stockout_cost / (stockout_cost + holding_cost)
  order_up_to = demand_quantile(critical_ratio)

service level:
  choose order quantity to satisfy target fill rate

CVaR / robust:
  minimize expected cost + lambda * tail_shortage_risk
```

Acceptance criteria:

- Policies can be compared under identical forecasts and cost scenarios.
- Outputs include total cost, holding cost, stockout cost, fill rate, service level, and tail shortage risk.

## Phase 5: Cost Scenarios and Stress Tests

Goal: make the absence of real M5 cost logs explicit and turn it into a controlled scenario analysis.

Scenarios:

- [x] Balanced: `holding_cost = 1`, `stockout_cost = 3`.
- [x] High stockout penalty: `holding_cost = 1`, `stockout_cost = 10`.
- [x] High overstock penalty: `holding_cost = 3`, `stockout_cost = 2`.
- [x] Long lead time: `lead_time = 7` and optionally `14`.
- [x] Demand shock: holiday spike, sudden drop, or promotion-like spike.

Acceptance criteria:

- Cost-ratio sensitivity can be plotted.
- Lead-time sensitivity can be plotted.
- Demand shock robustness can be compared across policies.
- The report explains when lower RMSE produces higher inventory cost.

## Phase 6: Main Experiment

Forecast models:

- [x] Naive.
- [x] Seasonal naive.
- [x] Moving average.
- [x] LightGBM point.
- [x] Residual-calibrated quantile.
- [x] LightGBM quantile.

Policies:

- [x] Point forecast plus safety stock.
- [x] Newsvendor.
- [x] Service-level.
- [x] CVaR-style robust.

Cost scenarios:

- [x] Balanced.
- [x] High stockout penalty.
- [x] High holding penalty.
- [x] Long lead time through the `lead_time_days` experiment parameter.
- [ ] Integrated demand-shock rows in the main table. Phase 5 has a separate demand-shock runner.

Metrics:

- [x] RMSE.
- [x] WAPE.
- [x] Pinball loss.
- [x] Quantile coverage and calibration error.
- [x] Two-sided interval coverage.
- [x] Mean interval width.
- [x] Total inventory cost.
- [x] Holding cost.
- [x] Stockout cost.
- [x] Fill rate.
- [x] Service level.
- [x] CVaR shortage cost proxy from tail shortage risk and stockout cost.
- [x] Policy stability as cross-scenario total-cost standard deviation.

Target claims:

```text
1. [x] Lowest-RMSE deterministic forecasts do not necessarily minimize inventory cost.
2. [x] Residual-calibrated quantile forecasts can be compared against heuristic envelopes under high-stockout scenarios.
3. [x] Robust policies expose tail-risk trade-offs through CVaR-style diagnostics.
4. [x] Longer lead times can be evaluated with the shared experiment and stress-test runners.
5. [x] Split conformal intervals can be compared against residual calibration under identical inventory policies.

Acceptance criteria:

- [x] Forecast metrics and inventory decision metrics are joined in one table.
- [x] RMSE rank is computed by model.
- [x] Inventory cost rank is computed within identical scenario and policy settings.
- [x] The runner supports multiple cost scenarios and all implemented policy families.
- [x] A synthetic CLI demo can run without local M5 files.
- [x] Limitations distinguish heuristic quantile envelopes from calibrated probabilistic forecasts.
```

## Phase 7: Decision-Focused Learning

Goal: upgrade from forecast-then-optimize to decision-focused model selection.

Practical first version:

- [x] Select model candidates based on validation inventory cost.
- [x] Select quantile levels based on cost ratio and available forecast quantiles.
- [x] Tune policy parameters against downstream cost.
- [x] Compare RMSE-selected models against decision-cost-selected models.

Acceptance criteria:

- [x] A selection report shows RMSE-selected model vs decision-cost-selected model.
- [x] Cost savings from decision-cost selection are explicit.
- [x] Quantile selection uses the newsvendor critical ratio from holding and stockout costs.
- [x] Policy parameter grid tuning chooses lowest validation total cost per scenario/model/policy family.
- [x] A synthetic CLI demo can run without local M5 files.

Target resume claim:

> Selected and calibrated forecasting models based on downstream inventory cost rather than forecast error alone.

## Completed Post-MVP Milestone: Split-Conformal Uncertainty Integration

Goal: add uncertainty-aware interval forecasts without changing the project into a forecasting leaderboard.

Completed:

- [x] Implement split conformal interval generation from pre-cutoff absolute residuals.
- [x] Expose conformal upper interval bounds as policy-ready `q_*` columns.
- [x] Add interval coverage and interval width forecast metrics.
- [x] Include `split_conformal_interval` rows in the real M5 report alongside heuristic envelopes and residual-calibrated quantiles.
- [x] Keep inventory-cost, fill-rate, and rank-disagreement comparisons under identical policy and cost-scenario assumptions.

Acceptance criteria:

- [x] Conformal calibration uses only pre-cutoff rows.
- [x] Forecast metrics include two-sided interval coverage and width.
- [x] The real-M5 report states that conformal intervals are empirical uncertainty baselines, not real inventory logs or LightGBM quantile models.
- [x] The report can still run on a bounded local M5 subset.

Next extension:

```text
Run the same report at 100-500 SKU scale, then summarize rank-disagreement stability across subsets, cost scenarios, and lead times.
```

## Full Remaining Roadmap

The remaining O1 roadmap should move from MVP evidence to a large-company resume project and then to an interview-ready case study.

Do not dilute the core thesis:

```text
forecast accuracy != decision quality
```

All remaining phases must strengthen the same chain:

```text
forecast -> uncertainty -> decision -> cost
```

Execution priority:

```text
Phase 8  M5 Scale and Stability Evidence
Phase 9  LightGBM Point and Quantile Baselines
Phase 10 Decision Regret and Policy Selection
Phase 11 Constrained Replenishment Optimization
Phase 14 Bootstrap and Robustness Evidence
Phase 15 Final Evidence Package and Project Hardening
Phase 16 Resume and Interview Closeout
```

Phase 12 and Phase 13 are valuable but lower priority than Phase 8-11. Optional Phase 17 should only happen after the evidence package is already strong.

## Phase 8: M5 Scale and Stability Evidence

Goal: scale the real M5 evidence beyond the current 20-item / 3-store subset without adding new models or changing the simulator.

Core question:

```text
Does RMSE-vs-inventory-cost rank disagreement persist across larger subsets, lead times, and cost scenarios?
```

Scope:

- [x] Support bounded real-M5 scale runs with configurable `max_items`, including `100`, `250`, and `500`.
- [x] Compare configurable `lead_time_days`, including `1`, `3`, and `7`.
- [x] Compare `balanced`, `high_stockout_penalty`, and `high_overstock_penalty` cost scenarios.
- [x] Compare `heuristic_point_envelope`, `residual_calibrated_quantile`, and `split_conformal_interval`.
- [x] Keep raw M5 CSVs local and untracked.

Metrics:

- [x] `rank_disagreement_flag`.
- [x] `rank_disagreement_rate`.
- [x] `cost_regret_vs_best`.
- [x] `best_rmse_model`.
- [x] `best_inventory_cost_model`.
- [x] `fill_rate_delta`.
- [x] `stockout_cost_reduction`.
- [x] `coverage_error`.
- [x] `calibration_error`.

Artifacts:

- [x] `reports/m5_scale_stability_report.md`.
- [x] `reports/tables/m5_scale_stability.csv`.
- [x] `reports/tables/rank_disagreement_by_lead_time.csv`.
- [x] `reports/tables/rank_disagreement_by_cost_scenario.csv`.
- [x] `reports/phase8_runtime_report.md`.
- [x] `reports/tables/phase8_runtime_hotspots.csv`.
- [x] `reports/tables/phase8_runtime_benchmark.csv`.
- [x] Fixture-backed tests for scale/stability table construction.

Acceptance criteria:

- [x] The report states exact subset sizes, stores, departments, cutoff, horizon, lead times, and cost scenarios.
- [x] Rank disagreement is measured across model, uncertainty source, policy, scenario, and lead-time slices.
- [x] Results remain framed as simulated inventory outcomes based on M5 demand, not true Walmart inventory costs.
- [x] Validation passes:

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- .
git status --short -- data/raw/m5
```

Target claim:

> Across larger M5 subsets and multiple simulated lead-time/cost scenarios, forecast-error rankings often disagree with downstream inventory-cost rankings, especially under high-stockout costs and longer lead times.

Implementation note:

```text
The committed Phase 8 formal artifact is now a bounded chunked local-M5 500-item full-grid run.
The 500-item run expands within FOODS across FOODS_1/FOODS_2/FOODS_3 for CA_1/CA_2/CA_3 because the historical FOODS_1-only scope cannot support 500 unique items.
The 500-item result is chunked simulated-cost evidence, not a monolithic full-M5 run and not true Walmart inventory-cost evidence.
Phase 10B rolling validation/test decision regret remains a smaller separate local-M5 artifact; same-surface decision regret is refreshed from the formal 500-item Phase 8 table.
```

## Phase 9: LightGBM Point and Quantile Baselines

Goal: add stronger forecasting baselines without turning the project into an M5 leaderboard effort.

Purpose:

```text
Test whether stronger forecast models remove or preserve the need for decision-aware uncertainty evaluation.
```

Status: complete as a code/test/report milestone. Native LightGBM execution on this local macOS
machine requires the optional OpenMP runtime `libomp`; the committed report is therefore labelled
as a structural smoke artifact generated through an injected estimator. Regenerate it with native
LightGBM once `libomp` is available.

Tasks:

- [x] Add leakage-safe LightGBM point forecasts.
- [x] Add LightGBM quantile forecasts.
- [x] Add LightGBM residual-calibrated quantile variants.
- [x] Add LightGBM split-conformal interval variants.
- [x] Compare LightGBM against naive, seasonal naive, and moving average baselines in the same inventory simulator.
- [x] Record feature availability assumptions and prohibit future demand leakage, future price backfill, and unknown future-event leakage.

Artifacts:

- [x] `src/forecasting/lightgbm_models.py`.
- [x] `configs/lightgbm_forecast.yaml`.
- [x] `reports/lightgbm_decision_report.md`.
- [x] `tests/test_lightgbm_forecasts.py`.

Acceptance criteria:

- [x] Forecast features are leakage-safe.
- [x] LightGBM rows report point metrics, quantile coverage, calibration error, inventory cost, stockout cost, holding cost, and fill rate.
- [x] Report emphasizes decision quality, not leaderboard rank.

Target claim:

> Stronger point forecasts do not remove the need for decision-aware uncertainty evaluation.

## Phase 10: Decision Regret and Policy Selection

Goal: evaluate how validation-period model and policy selection affects test-period inventory regret.

Core question:

```text
If we select one forecast-policy pair on validation data, how much regret do we incur on test data?
```

Selection strategies:

- [x] Select best forecast model by RMSE.
- [x] Select best forecast model by pinball loss.
- [x] Select best uncertainty source by calibration or coverage.
- [x] Select best forecast-policy pair by validation inventory cost.
- [x] Evaluate selected choices on a held-out test period.

Metrics:

- [x] `oracle_best_cost`.
- [x] `selected_by_rmse_cost`.
- [x] `selected_by_pinball_cost`.
- [x] `selected_by_decision_cost`.
- [x] `regret_vs_oracle`.
- [x] `regret_reduction_vs_rmse_selection`.
- [x] `policy_selection_stability`.

Artifacts:

- [x] `src/evaluation/decision_regret.py`.
- [x] `reports/decision_regret_report.md`.
- [x] `reports/tables/selection_regret.csv`.
- [x] `tests/test_decision_regret.py`.
- [x] `src/evaluation/rolling_decision_regret.py`.
- [x] `reports/rolling_decision_regret_report.md`.
- [x] `reports/tables/rolling_decision_regret.csv`.
- [x] `tests/test_rolling_decision_regret.py`.

Acceptance criteria:

- [x] Same-surface decision regret is labelled separately when independent validation/test rows are unavailable.
- [x] Rolling validation/test decision regret separates validation-window selection from later test-window evaluation.
- [x] Oracle comparisons are clearly labelled as retrospective upper bounds.
- [x] Decision-cost selection is compared directly against RMSE-only selection.

Target claim:

> Selecting models by downstream validation cost reduced test-period inventory regret compared with selecting models by RMSE alone.

## Phase 11: Constrained Replenishment Optimization

Goal: extend independent SKU-level inventory policies into shared-resource replenishment decisions.

Shared constraints:

- [x] Budget constraint.
- [x] Warehouse or storage capacity constraint.
- [x] Order capacity constraint.
- [x] Service-level floor.
- [x] Optional category-level priority weights.

Optimization setup:

```text
choose order quantities
minimize expected holding + stockout cost
subject to budget, capacity, and service constraints
```

Baselines:

- [x] Independent newsvendor policy.
- [x] Independent service-level policy.
- [x] Constrained greedy allocation.
- [x] Simple constrained optimization allocation.

Metrics:

- [x] `budget_utilization`.
- [x] `capacity_utilization`.
- [x] `constrained_total_cost`.
- [x] `service_level_violation_rate`.
- [x] `regret_vs_unconstrained_oracle`.
- [x] `cost_saving_vs_greedy`.

Artifacts:

- [x] `src/optimization/replenishment_optimizer.py`.
- [x] `src/optimization/constraints.py`.
- [x] `configs/replenishment_constraints.yaml`.
- [x] `reports/constrained_replenishment_report.md`.
- [x] `tests/test_replenishment_optimizer.py`.

Acceptance criteria:

- [x] The optimizer consumes the same forecast and uncertainty schema as existing policies.
- [x] Greedy and optimization allocation are compared under identical constraints.
- [x] The report explains how uncertainty-aware forecasts change allocation when resources are scarce.

Target claim:

> I extended independent inventory policies into a constrained replenishment optimizer under shared budget and capacity limits, showing how uncertainty-aware forecasts change allocation decisions when resources are scarce.

## Phase 12: Backorders and Service Contract Simulator

Goal: add a second fulfillment mode for settings where unmet demand becomes delayed demand instead of lost demand.

Fulfillment modes:

- [x] `lost_sales`.
- [x] `backorder`.
- [ ] Optional `hybrid`.

Simulator behavior:

- [x] Unmet demand becomes backlog.
- [x] Backlog can be fulfilled by future inventory.
- [x] Backlog incurs delay or service-contract penalties.
- [x] Service metrics distinguish on-time fill from eventual fill.

Metrics:

- [x] `average_delay_days`.
- [x] `backlog_units`.
- [x] `backlog_clearance_rate`.
- [x] `on_time_fill_rate`.
- [x] `eventual_fill_rate`.

Artifacts:

- [x] `src/inventory/backorder_simulator.py`.
- [x] `configs/fulfillment_modes.yaml`.
- [x] `reports/backorder_vs_lost_sales_report.md`.
- [x] `tests/test_backorder_simulator.py`.

Acceptance criteria:

- [x] The same forecast-policy pair can run under lost-sales and backorder modes.
- [x] Policy rankings under different fulfillment modes are compared honestly.

Target claim:

> The same forecast can lead to different optimal policies depending on whether unmet demand is lost or backordered.

## Phase 13: Realistic Demand Shock and Calendar Regime Stress

Goal: replace purely synthetic demand shocks with stress slices derived from M5 calendar, event, SNAP, and price-change regimes.

Regime slices:

- [x] Holiday-window stress.
- [x] Event-day stress.
- [x] SNAP-day stress.
- [x] Promotion-like price-change stress.
- [x] High-demand-volatility stress.
- [x] Low-demand-intermittency stress.
- [x] Category-level demand spike stress.

Questions:

- [x] Which policies fail under event-driven demand?
- [x] Does conformal uncertainty reduce stockout exposure under shock?
- [x] Which lead time amplifies shock risk? The runner records `lead_time_days`; multi-lead empirical refresh is deferred to a larger evidence run.

Deferred question:

- Native LightGBM normal-period overfit checks require the local `libomp` dependency and a native LightGBM rerun.

Artifacts:

- [x] `src/evaluation/regime_stress.py`.
- [x] `reports/calendar_regime_stress_report.md`.
- [x] `tests/test_regime_stress.py`.

Acceptance criteria:

- [x] Regime definitions use only information available at the forecast date or explicitly known calendar fields.
- [x] Stress reports compare uncertainty methods and policies under identical shock windows.

Target claim:

> Under event-driven demand regimes, calibrated uncertainty reduced stockout exposure compared with point-forecast-driven policies.

## Phase 14: Bootstrap and Robustness Evidence

Goal: show that the core rank-disagreement result is not driven by one hand-picked subset.

Repeated experiments:

- [x] Bootstrap item subsets.
- [x] Bootstrap stores.
- [x] Bootstrap categories or departments.
- [x] Multiple random seeds.
- [x] Multiple cutoff windows.

Distributional outputs:

- [x] `rank_disagreement_rate` mean and standard deviation.
- [x] `cost_regret` mean and standard deviation.
- [x] Stockout reduction confidence intervals.
- [x] Fill-rate improvement confidence intervals.

Artifacts:

- [x] `src/evaluation/bootstrap_stability.py`.
- [x] `reports/bootstrap_stability_report.md`.
- [x] `reports/tables/bootstrap_summary.csv`.
- [x] `tests/test_bootstrap_stability.py`.

Acceptance criteria:

- [x] Random seeds, subset rules, categories, stores, and cutoff windows are recorded.
- [x] Confidence intervals and repeated-run summaries are reported without overstating causality.

Target claim:

> The rank-disagreement result is not driven by a single hand-picked subset; it persists across repeated item/category/store samples.

## Phase 15: Final Evidence Package and Project Hardening

Goal: package the project so an unfamiliar reviewer can understand and reproduce the evidence quickly.

Final reports:

- [x] `reports/final_report.md`.
- [x] `reports/m5_scale_stability_report.md`.
- [x] `reports/lightgbm_decision_report.md`.
- [x] `reports/decision_regret_report.md`.
- [x] `reports/constrained_replenishment_report.md`.
- [x] `reports/backorder_vs_lost_sales_report.md`.
- [x] `reports/calendar_regime_stress_report.md`.
- [x] `reports/bootstrap_stability_report.md`.

Artifact package:

- [x] `artifacts/manifest.json`.
- [x] `artifacts/run_configs/`.
- [x] `artifacts/report_tables/`.
- [x] `artifacts/plots/`.
- [x] Exact commands and configs for each saved report.

Runner:

- [x] Add `python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml`.

Documentation hardening:

- [x] README.
- [x] RUNBOOK.
- [x] VALIDATION.
- [x] ROADMAP.
- [x] TASK_MEMORY.

Acceptance criteria:

- [x] A reviewer can identify the problem, method, assumptions, main results, limitations, and reproduction steps in under 3 minutes.
- [x] All final reports make clear that inventory costs are simulated scenario outcomes.
- [x] Validation passes and raw M5 data remains untracked.

## Phase 16: Resume and Interview Closeout

Goal: turn the project into material that can be used directly in applications and interviews.

Artifacts:

- [x] `docs/case_study.md`.
- [x] `docs/interview_qa.md`.
- [x] `docs/resume_bullets.md`.
- [x] `docs/project_one_pager.md`.

Interview Q&A topics:

- [x] Why not optimize RMSE?
- [x] Why conformal intervals?
- [x] Why LightGBM?
- [x] Why M5 if it lacks inventory logs?
- [x] How is leakage avoided?
- [x] How is lead time simulated?
- [x] Why lost sales first?
- [x] What changes under backorders?
- [x] What is decision regret?
- [x] What would change with real company data?
- [x] How would this be productionized?

Resume bullets:

```text
Built a decision-focused inventory optimization system on M5 retail demand data, combining calibrated quantile/conformal forecasts, lost-sales and backorder simulation, and constrained replenishment policies to show when lower-RMSE forecasts produce higher downstream inventory cost under asymmetric cost, lead-time, and capacity scenarios.
```

```text
Built an uncertainty-aware inventory optimization pipeline showing that forecast-error rankings can diverge from inventory-cost rankings under realistic lead-time, stockout, and capacity constraints.
```

Acceptance criteria:

- [x] The project can be explained in 10-minute, 20-minute, and 40-minute interview versions.
- [x] Resume bullets are honest about simulated inventory costs and M5 limitations.

## Optional Phase 17: Research Extension

Goal: choose one research direction only after the applied evidence package is already strong.

Options:

- [ ] Decision-focused forecast training.
- [ ] Risk-constrained inventory optimization.
- [ ] Multi-echelon inventory toy extension.
- [x] Online rolling-horizon deployment simulation.

Selection rule:

```text
Choose exactly one optional extension. Do not expand all four.
```

Selected extension:

- [x] `src/evaluation/rolling_horizon.py`.
- [x] `configs/rolling_horizon.yaml`.
- [x] `reports/rolling_horizon_report.md`.
- [x] `reports/tables/rolling_horizon.csv`.
- [x] `tests/test_rolling_horizon_simulation.py`.
- [x] Integrated into `src/evaluation/run_all_reports.py` and `artifacts/manifest.json`.

Acceptance criteria:

- [x] The extension replans forecasts each review date using only demand observed through that date.
- [x] Lead-time arrivals, order quantities, daily cost, fill rate, and forecast origins are recorded.
- [x] Reports state that costs are simulated scenario outcomes, not true Walmart inventory costs.

## Global Rules for Remaining Phases

Do not:

- Chase M5 leaderboard performance.
- Make LightGBM the main story.
- Claim access to real Walmart inventory costs.
- Describe simulated costs as true business costs.
- Jump to full M5 before bounded subset evidence is stable.
- Add models or optimizers that do not strengthen the forecast -> uncertainty -> decision -> cost chain.

Every remaining phase must:

- [ ] Add or update tests.
- [ ] Update README, ROADMAP, RUNBOOK, VALIDATION, and TASK_MEMORY.
- [ ] Keep raw M5 CSVs untracked.
- [ ] Pass:

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- .
git status --short -- data/raw/m5
```

## Final Report Outline

- [x] Problem framing: forecast accuracy vs decision cost.
- [x] Dataset and simulation assumptions.
- [x] Forecasting baselines.
- [x] Probabilistic forecast calibration and limitations.
- [x] Inventory simulator.
- [x] Inventory policies.
- [x] Cost scenarios.
- [x] Main experiment.
- [x] Stress tests.
- [x] Decision-focused tuning.
- [x] Failure analysis.
- [x] Reproducibility guide.

Report artifacts:

- [x] `src/reports/tables.py` builds canonical report tables.
- [x] `src/reports/report_builder.py` renders Markdown from report tables.
- [x] `reports/final_report_demo.md` records the synthetic no-data report output.
- [x] Report validation checks required sections, assumptions, limitations, and reproducibility commands.

Required figures:

- [x] RMSE rank vs inventory cost rank table.
- [x] Total cost by model-policy pair table.
- [x] Stockout vs holding cost frontier table.
- [x] Fill rate vs total cost frontier fields.
- [x] Lead-time sensitivity table support from Phase 5.
- [x] Cost-ratio sensitivity table support from Phase 5.
- [x] Demand-shock robustness table support from Phase 5.
- [x] Forecast calibration table fields.
- [x] Forecast interval coverage and width table fields.
- [ ] Forecast calibration curve rendering. Deferred until chart rendering exists.

Acceptance criteria:

- [x] The report includes forecast metrics and downstream decision metrics.
- [x] The report states simulation assumptions and M5 inventory-data limitations.
- [x] The report includes cost scenarios and decision-focused selection outputs.
- [x] The report includes known limitations and reproducibility instructions.
- [x] The report can be rendered from a CLI smoke path without local M5 files.

## Historical MVP Execution Priority

Completed MVP build order:

```text
1. Data foundation.
2. Forecast baselines.
3. Inventory simulator.
4. Newsvendor and safety-stock policies.
5. Cost scenarios.
6. RMSE vs inventory cost main experiment.
7. Final report.
8. CVaR and decision-focused tuning.
9. Conformal uncertainty and larger real-M5 evidence.
```

O1 should reach a complete A+ version before O2 depends on heavy experimentation.
