# Decision-Focused Inventory Optimization under Uncertainty

## Problem Framing

The core thesis is `forecast accuracy != decision quality`.
This report evaluates whether lower forecast error translates into lower simulated inventory cost under explicit holding-cost, stockout-cost, and lead-time assumptions.

Primary comparison: RMSE rank vs inventory cost rank.

## Dataset and Simulation Assumptions

- This synthetic demo exercises the full report path without requiring local M5 files.
- M5 demand data is the intended demand source for real runs.
- M5 does not provide real inventory logs, true replenishment lead times, or stockout penalties.
- Inventory costs, lead times, and service-level targets are scenario assumptions.
- Current quantile columns may be heuristic envelopes unless supplied by a calibrated model.

## Forecasting Baselines

The report path supports deterministic point baselines, heuristic point-forecast envelopes, residual-calibrated quantile forecasts, and split conformal prediction intervals. Rows shown reflect the forecast set supplied to this report.

| model | rmse | rmse_rank | wape | mae | smape | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | coverage_q_0.50 | coverage_q_0.80 | coverage_q_0.90 | coverage_q_0.95 | calibration_error_q_0.50 | calibration_error_q_0.80 | calibration_error_q_0.90 | calibration_error_q_0.95 | forecast_uncertainty_source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| moving_average_3 | 3.270 | 1.000 | 0.152 | 2.917 | 0.161 | 1.458 | 0.480 | 0.226 | 0.187 | 0.000 | 0.500 | 1.000 | 1.000 | 0.500 | 0.300 | 0.100 | 0.050 | heuristic_point_envelope |
| naive | 4.500 | 2.000 | 0.221 | 4.250 | 0.245 | 2.125 | 1.107 | 0.340 | 0.106 | 0.000 | 0.250 | 0.500 | 1.000 | 0.500 | 0.550 | 0.400 | 0.050 | heuristic_point_envelope |
| seasonal_naive_7 | 7.036 | 3.000 | 0.338 | 6.500 | 0.416 | 3.250 | 2.844 | 2.198 | 1.751 | 0.000 | 0.250 | 0.250 | 0.500 | 0.500 | 0.550 | 0.650 | 0.450 | heuristic_point_envelope |

## Inventory Simulator

The simulator uses lost sales, daily review, lead-time order arrivals, on-hand inventory, incoming orders, holding cost, stockout cost, ordering cost, fill rate, service level, and tail shortage risk diagnostics.

## Inventory Policies

- Point forecast plus safety stock.
- Newsvendor quantile policy using the cost-implied critical ratio.
- Service-level policy using a target quantile.
- CVaR-style robust policy using upper-tail shortage-risk buffering.

## Cost Scenarios

M5 does not provide real inventory logs, replenishment lead times, or stockout penalties. Costs in this report are configurable simulation assumptions.

| scenario | holding_cost_per_unit | stockout_cost_per_unit | cost_ratio | critical_ratio | selected_quantile | selection_rule |
| --- | --- | --- | --- | --- | --- | --- |
| balanced | 1.000 | 3.000 | 3.000 | 0.750 | 0.800 | smallest_available_quantile_at_or_above_critical_ratio |
| high_stockout_penalty | 1.000 | 10.000 | 10.000 | 0.909 | 0.950 | smallest_available_quantile_at_or_above_critical_ratio |

## Main Experiment

The main experiment joins forecast metrics to downstream decision metrics so forecast-error rankings can be compared with inventory-cost rankings.

| scenario | policy | model | rmse | rmse_rank | total_cost | inventory_cost_rank | rank_gap | fill_rate | stockout_cost | holding_cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_3 | 3.270 | 1.000 | 6.009 | 1.000 | 0.000 | 1.000 | 0.028 | 5.982 |
| balanced | cvar_robust | naive | 4.500 | 2.000 | 7.537 | 2.000 | 0.000 | 0.980 | 4.610 | 2.927 |
| balanced | cvar_robust | seasonal_naive_7 | 7.036 | 3.000 | 32.475 | 3.000 | 0.000 | 0.865 | 31.163 | 1.312 |
| balanced | newsvendor | moving_average_3 | 3.270 | 1.000 | 7.265 | 1.000 | 0.000 | 0.984 | 3.796 | 3.469 |
| balanced | newsvendor | naive | 4.500 | 2.000 | 11.702 | 2.000 | 0.000 | 0.955 | 10.442 | 1.260 |
| balanced | newsvendor | seasonal_naive_7 | 7.036 | 3.000 | 37.471 | 3.000 | 0.000 | 0.838 | 37.322 | 0.149 |
| balanced | point_safety_stock | moving_average_3 | 3.270 | 1.000 | 6.625 | 1.000 | 0.000 | 0.992 | 1.876 | 4.750 |
| balanced | point_safety_stock | naive | 4.500 | 2.000 | 8.635 | 2.000 | 0.000 | 0.971 | 6.762 | 1.873 |
| balanced | point_safety_stock | seasonal_naive_7 | 7.036 | 3.000 | 34.925 | 3.000 | 0.000 | 0.852 | 34.183 | 0.742 |
| balanced | service_level_90 | naive | 4.500 | 2.000 | 7.037 | 1.000 | -1.000 | 0.987 | 3.110 | 3.927 |
| balanced | service_level_90 | moving_average_3 | 3.270 | 1.000 | 7.538 | 2.000 | 1.000 | 1.000 | 0.000 | 7.538 |
| balanced | service_level_90 | seasonal_naive_7 | 7.036 | 3.000 | 30.399 | 3.000 | 0.000 | 0.876 | 28.604 | 1.795 |

### Rank Disagreement Examples

Rows below show cases where the inventory-cost rank differs from the RMSE rank.

| scenario | policy | model | rmse | rmse_rank | total_cost | inventory_cost_rank | rank_gap | fill_rate | stockout_cost | holding_cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | service_level_90 | naive | 4.500 | 2.000 | 7.037 | 1.000 | -1.000 | 0.987 | 3.110 | 3.927 |
| balanced | service_level_90 | moving_average_3 | 3.270 | 1.000 | 7.538 | 2.000 | 1.000 | 1.000 | 0.000 | 7.538 |
| high_stockout_penalty | newsvendor | naive | 4.500 | 2.000 | 7.111 | 1.000 | -1.000 | 1.000 | 0.000 | 7.111 |
| high_stockout_penalty | newsvendor | moving_average_3 | 3.270 | 1.000 | 11.943 | 2.000 | 1.000 | 1.000 | 0.000 | 11.943 |

## Stress Tests

Stress-test tables support lead-time, cost-ratio, and demand-shock analysis. The table below shows the cost frontier fields used for these plots.

| scenario | policy | model | holding_cost | stockout_cost | total_cost | fill_rate | service_level | policy_stability |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_3 | 5.982 | 0.028 | 6.009 | 1.000 | 0.750 | 0.032 |
| balanced | cvar_robust | naive | 2.927 | 4.610 | 7.537 | 0.980 | 0.750 | 5.379 |
| balanced | cvar_robust | seasonal_naive_7 | 1.312 | 31.163 | 32.475 | 0.865 | 0.500 | 36.357 |
| balanced | newsvendor | moving_average_3 | 3.469 | 3.796 | 7.265 | 0.984 | 0.750 | 2.339 |
| balanced | newsvendor | naive | 1.260 | 10.442 | 11.702 | 0.955 | 0.500 | 2.295 |
| balanced | newsvendor | seasonal_naive_7 | 0.149 | 37.322 | 37.471 | 0.838 | 0.500 | 18.516 |
| balanced | point_safety_stock | moving_average_3 | 4.750 | 1.876 | 6.625 | 0.992 | 0.750 | 2.188 |
| balanced | point_safety_stock | naive | 1.873 | 6.762 | 8.635 | 0.971 | 0.500 | 7.889 |
| balanced | point_safety_stock | seasonal_naive_7 | 0.742 | 34.183 | 34.925 | 0.852 | 0.500 | 39.881 |
| balanced | service_level_90 | naive | 3.927 | 3.110 | 7.037 | 0.987 | 0.750 | 3.628 |
| balanced | service_level_90 | moving_average_3 | 7.538 | 0.000 | 7.538 | 1.000 | 1.000 | 0.000 |
| balanced | service_level_90 | seasonal_naive_7 | 1.795 | 28.604 | 30.399 | 0.876 | 0.500 | 33.371 |

## Decision-Focused Tuning

Decision-focused selection compares the model selected by forecast error against the model selected by downstream validation inventory cost.

| scenario | policy | rmse_selected_model | decision_selected_model | selection_changed | rmse_selected_rmse | decision_selected_rmse | rmse_selected_rmse_rank | decision_selected_rmse_rank | rmse_selected_total_cost | decision_selected_total_cost | decision_cost_savings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_3 | moving_average_3 | False | 3.270 | 3.270 | 1.000 | 1.000 | 6.009 | 6.009 | 0.000 |
| balanced | newsvendor | moving_average_3 | moving_average_3 | False | 3.270 | 3.270 | 1.000 | 1.000 | 7.265 | 7.265 | 0.000 |
| balanced | point_safety_stock | moving_average_3 | moving_average_3 | False | 3.270 | 3.270 | 1.000 | 1.000 | 6.625 | 6.625 | 0.000 |
| balanced | service_level_90 | moving_average_3 | naive | True | 3.270 | 4.500 | 1.000 | 2.000 | 7.538 | 7.037 | 0.501 |
| high_stockout_penalty | cvar_robust | moving_average_3 | moving_average_3 | False | 3.270 | 3.270 | 1.000 | 1.000 | 6.074 | 6.074 | 0.000 |
| high_stockout_penalty | newsvendor | moving_average_3 | naive | True | 3.270 | 4.500 | 1.000 | 2.000 | 11.943 | 7.111 | 4.831 |
| high_stockout_penalty | point_safety_stock | moving_average_3 | moving_average_3 | False | 3.270 | 3.270 | 1.000 | 1.000 | 11.002 | 11.002 | 0.000 |
| high_stockout_penalty | service_level_90 | moving_average_3 | moving_average_3 | False | 3.270 | 3.270 | 1.000 | 1.000 | 7.538 | 7.538 | 0.000 |

## Failure Analysis

- Lower RMSE can still understock when stockout penalties dominate.
- Heuristic quantile envelopes are useful for policy plumbing but are not calibrated.
- Simulated costs must not be described as real Walmart or M5 inventory outcomes.
- Full-data conclusions remain blocked until the subset is scaled and validated.

## Known Limitations

- Local M5 CSV paths are not configured in this workspace.
- The committed report artifact is a synthetic demo, not a final empirical M5 result.
- LightGBM, conformal intervals, and calibrated probabilistic forecasts are deferred.
- Backorder simulation is deferred; the simulator currently uses lost sales.

## Reproducibility Guide

Run the validation and report smoke checks from the `inventory/` project root.

```bash
python3 -m pytest
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m src.reports.report_builder --demo
```
