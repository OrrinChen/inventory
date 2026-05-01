# Decision-Focused Inventory Optimization under Uncertainty: Real M5 Subset Report

## Problem Framing

The core thesis is `forecast accuracy != decision quality`.
This report evaluates whether lower forecast error translates into lower simulated inventory cost under explicit holding-cost, stockout-cost, and lead-time assumptions.

Primary comparison: RMSE rank vs inventory cost rank.

## Dataset and Simulation Assumptions

- This report uses local M5 CSVs as the demand, calendar, and price source.
- Real M5 subset: 60 item-store series, 20 items, 3 stores, 114780 daily rows, 2011-01-29 to 2016-04-24.
- Forecast cutoff is 2016-03-27 with a 28-day horizon; future demand is used only as held-out evaluation demand.
- Subset filters: categories=['FOODS'], departments=['FOODS_1'], stores=['CA_1', 'CA_2', 'CA_3'], max_items=20.
- M5 does not provide real inventory logs, true replenishment lead times, or stockout penalties.
- Inventory costs, lead time, initial inventory, and service-level targets are simulation assumptions, not Walmart operational records.
- Quantile columns in this report are heuristic_point_envelope policy-support features, not calibrated probabilistic forecasts.

## Forecasting Baselines

The current report path uses deterministic baselines and labels heuristic uncertainty envelopes separately from calibrated probabilistic forecasts.

| model | rmse | rmse_rank | wape | mae | smape | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | forecast_uncertainty_source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| moving_average_28 | 3.022 | 1.000 | 0.764 | 1.709 | 1.117 | 0.854 | 0.710 | 0.525 | 0.382 | heuristic_point_envelope |
| naive | 4.039 | 2.000 | 0.987 | 2.208 | 0.905 | 1.104 | 0.955 | 0.752 | 0.601 | heuristic_point_envelope |
| seasonal_naive_7 | 4.384 | 3.000 | 0.972 | 2.174 | 0.874 | 1.087 | 0.892 | 0.671 | 0.505 | heuristic_point_envelope |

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
| balanced | cvar_robust | moving_average_28 | 3.022 | 1.000 | 5536.686 | 1.000 | 0.000 | 0.820 | 2026.893 | 3509.794 |
| balanced | cvar_robust | naive | 4.039 | 2.000 | 7251.374 | 2.000 | 0.000 | 0.739 | 2940.004 | 4311.369 |
| balanced | cvar_robust | seasonal_naive_7 | 4.384 | 3.000 | 8310.913 | 3.000 | 0.000 | 0.857 | 1616.024 | 6694.889 |
| balanced | newsvendor | moving_average_28 | 3.022 | 1.000 | 5342.143 | 1.000 | 0.000 | 0.785 | 2425.610 | 2916.532 |
| balanced | newsvendor | naive | 4.039 | 2.000 | 7005.579 | 2.000 | 0.000 | 0.705 | 3321.469 | 3684.110 |
| balanced | newsvendor | seasonal_naive_7 | 4.384 | 3.000 | 7781.605 | 3.000 | 0.000 | 0.827 | 1947.831 | 5833.774 |
| balanced | point_safety_stock | moving_average_28 | 3.022 | 1.000 | 5430.183 | 1.000 | 0.000 | 0.804 | 2214.100 | 3216.083 |
| balanced | point_safety_stock | naive | 4.039 | 2.000 | 7073.007 | 2.000 | 0.000 | 0.727 | 3083.703 | 3989.304 |
| balanced | point_safety_stock | seasonal_naive_7 | 4.384 | 3.000 | 8022.114 | 3.000 | 0.000 | 0.844 | 1757.526 | 6264.588 |
| balanced | service_level_90 | moving_average_28 | 3.022 | 1.000 | 5648.683 | 1.000 | 0.000 | 0.833 | 1884.588 | 3764.095 |
| balanced | service_level_90 | naive | 4.039 | 2.000 | 7408.147 | 2.000 | 0.000 | 0.750 | 2822.479 | 4585.668 |
| balanced | service_level_90 | seasonal_naive_7 | 4.384 | 3.000 | 8570.941 | 3.000 | 0.000 | 0.866 | 1507.346 | 7063.595 |

### Rank Disagreement Examples

Rows below show cases where the inventory-cost rank differs from the RMSE rank.

| scenario | policy | model | rmse | rmse_rank | total_cost | inventory_cost_rank | rank_gap | fill_rate | stockout_cost | holding_cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| high_stockout_penalty | cvar_robust | seasonal_naive_7 | 4.384 | 3.000 | 12081.637 | 2.000 | -1.000 | 0.857 | 5386.748 | 6694.889 |
| high_stockout_penalty | cvar_robust | naive | 4.039 | 2.000 | 14111.383 | 3.000 | 1.000 | 0.739 | 9800.014 | 4311.369 |
| high_stockout_penalty | newsvendor | seasonal_naive_7 | 4.384 | 3.000 | 12235.513 | 2.000 | -1.000 | 0.891 | 4113.754 | 8121.759 |
| high_stockout_penalty | newsvendor | naive | 4.039 | 2.000 | 13760.637 | 3.000 | 1.000 | 0.777 | 8394.468 | 5366.169 |
| high_stockout_penalty | point_safety_stock | seasonal_naive_7 | 4.384 | 3.000 | 12123.007 | 2.000 | -1.000 | 0.844 | 5858.419 | 6264.588 |
| high_stockout_penalty | point_safety_stock | naive | 4.039 | 2.000 | 14268.314 | 3.000 | 1.000 | 0.727 | 10279.010 | 3989.304 |
| high_stockout_penalty | service_level_90 | seasonal_naive_7 | 4.384 | 3.000 | 12088.082 | 2.000 | -1.000 | 0.866 | 5024.486 | 7063.595 |
| high_stockout_penalty | service_level_90 | naive | 4.039 | 2.000 | 13993.930 | 3.000 | 1.000 | 0.750 | 9408.262 | 4585.668 |

## Stress Tests

Stress-test tables support lead-time, cost-ratio, and demand-shock analysis. The table below shows the cost frontier fields used for these plots.

| scenario | policy | model | holding_cost | stockout_cost | total_cost | fill_rate | service_level | policy_stability |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_28 | 3509.794 | 2026.893 | 5536.686 | 0.820 | 0.846 | 2364.708 |
| balanced | cvar_robust | naive | 4311.369 | 2940.004 | 7251.374 | 0.739 | 0.843 | 3430.005 |
| balanced | cvar_robust | seasonal_naive_7 | 6694.889 | 1616.024 | 8310.913 | 0.857 | 0.883 | 1885.362 |
| balanced | newsvendor | moving_average_28 | 2916.532 | 2425.610 | 5342.143 | 0.785 | 0.821 | 2158.497 |
| balanced | newsvendor | naive | 3684.110 | 3321.469 | 7005.579 | 0.705 | 0.741 | 3377.529 |
| balanced | newsvendor | seasonal_naive_7 | 5833.774 | 1947.831 | 7781.605 | 0.827 | 0.833 | 2226.954 |
| balanced | point_safety_stock | moving_average_28 | 3216.083 | 2214.100 | 5430.183 | 0.804 | 0.833 | 2583.117 |
| balanced | point_safety_stock | naive | 3989.304 | 3083.703 | 7073.007 | 0.727 | 0.841 | 3597.653 |
| balanced | point_safety_stock | seasonal_naive_7 | 6264.588 | 1757.526 | 8022.114 | 0.844 | 0.882 | 2050.447 |
| balanced | service_level_90 | moving_average_28 | 3764.095 | 1884.588 | 5648.683 | 0.833 | 0.864 | 2198.686 |
| balanced | service_level_90 | naive | 4585.668 | 2822.479 | 7408.147 | 0.750 | 0.846 | 3292.892 |
| balanced | service_level_90 | seasonal_naive_7 | 7063.595 | 1507.346 | 8570.941 | 0.866 | 0.891 | 1758.570 |

## Decision-Focused Tuning

Decision-focused selection compares the model selected by forecast error against the model selected by downstream validation inventory cost.

| scenario | policy | rmse_selected_model | decision_selected_model | selection_changed | rmse_selected_rmse | decision_selected_rmse | rmse_selected_rmse_rank | decision_selected_rmse_rank | rmse_selected_total_cost | decision_selected_total_cost | decision_cost_savings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 5536.686 | 5536.686 | 0.000 |
| balanced | newsvendor | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 5342.143 | 5342.143 | 0.000 |
| balanced | point_safety_stock | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 5430.183 | 5430.183 | 0.000 |
| balanced | service_level_90 | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 5648.683 | 5648.683 | 0.000 |
| high_stockout_penalty | cvar_robust | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 10266.103 | 10266.103 | 0.000 |
| high_stockout_penalty | newsvendor | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 9659.136 | 9659.136 | 0.000 |
| high_stockout_penalty | point_safety_stock | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 10596.417 | 10596.417 | 0.000 |
| high_stockout_penalty | service_level_90 | moving_average_28 | moving_average_28 | False | 3.022 | 3.022 | 1.000 | 1.000 | 10046.055 | 10046.055 | 0.000 |

## Failure Analysis

- Lower RMSE can still understock when stockout penalties dominate.
- Heuristic quantile envelopes are useful for policy plumbing but are not calibrated.
- Simulated costs must not be described as real Walmart or M5 inventory outcomes.
- Full-data conclusions remain blocked until the subset is scaled and validated.

## Known Limitations

- This is a small local M5 subset report, not a full-scale M5 empirical study.
- Raw M5 CSV files are local ignored inputs and are not committed to the repository.
- The current forecast set is deterministic: naive, seasonal naive, and moving average.
- The quantile columns are heuristic envelopes around point forecasts, not calibrated.
- Backorder simulation, LightGBM, conformal intervals, and true calibration remain deferred.

## Reproducibility Guide

Run the validation and report smoke checks from the `inventory/` project root.

```bash
python3 -m pytest
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m src.reports.report_builder --real-m5 --config configs/data_subset.yaml --cost-scenarios configs/cost_scenarios.yaml --max-items 20 --horizon-days 28 --lead-time-days 1 --category FOODS --department FOODS_1 --store CA_1 --store CA_2 --store CA_3 --scenario balanced --scenario high_stockout_penalty --output reports/m5_subset_report.md
```
