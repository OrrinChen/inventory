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

Current phase:

- MVP complete. Phase 8 conformal uncertainty integration is complete; larger real-M5 evidence remains the next optional extension.

Deferred:

- Full M5 scale.
- Backorder mode.
- LightGBM point forecast.
- LightGBM quantile forecast.
- Cloud deployment.

Next autonomous action:

```text
If extending O1, scale the real M5 subset to 100-500 SKUs and rerun the same conformal/residual-calibrated report before adding LightGBM.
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
- [ ] LightGBM point forecast. Deferred until after simulator MVP.
- [x] Residual-calibrated quantile forecast.
- [ ] LightGBM quantile forecast. Deferred until after residual calibration.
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
- [ ] `backorders` after the lost-sales MVP works.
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
- [ ] LightGBM point. Deferred until after the deterministic main experiment works.
- [x] Residual-calibrated quantile.
- [ ] LightGBM quantile. Deferred until after residual calibration is validated.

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

## Phase 8: Conformal Uncertainty Integration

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

## Execution Priority

Recommended order:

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
