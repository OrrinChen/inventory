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
- Quantile columns include heuristic_point_envelope policy-support features and residual_calibrated_quantile forecasts calibrated on pre-cutoff residuals.
- Split conformal interval forecasts use pre-cutoff absolute residuals and expose their upper interval bounds as decision-compatible quantile columns.

## Forecasting Baselines

The report path supports deterministic point baselines, heuristic point-forecast envelopes, residual-calibrated quantile forecasts, and split conformal prediction intervals. Rows shown reflect the forecast set supplied to this report.

| model | rmse | rmse_rank | wape | mae | smape | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | coverage_q_0.50 | coverage_q_0.80 | coverage_q_0.90 | coverage_q_0.95 | calibration_error_q_0.50 | calibration_error_q_0.80 | calibration_error_q_0.90 | calibration_error_q_0.95 | interval_coverage_0.50 | interval_coverage_0.80 | interval_coverage_0.90 | interval_coverage_0.95 | interval_width_0.50 | interval_width_0.80 | interval_width_0.90 | interval_width_0.95 | forecast_uncertainty_source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| moving_average_28 | 3.022 | 1.000 | 0.764 | 1.709 | 1.117 | 0.854 | 0.710 | 0.525 | 0.382 | 0.655 | 0.830 | 0.875 | 0.905 | 0.155 | 0.030 | 0.025 | 0.045 | NA | NA | NA | NA | NA | NA | NA | NA | heuristic_point_envelope |
| moving_average_28_residual_calibrated | 3.022 | 1.000 | 0.764 | 1.709 | 1.117 | 0.829 | 0.752 | 0.593 | 0.434 | 0.598 | 0.821 | 0.917 | 0.959 | 0.098 | 0.021 | 0.017 | 0.009 | NA | NA | NA | NA | NA | NA | NA | NA | residual_calibrated_quantile |
| moving_average_28_split_conformal | 3.022 | 1.000 | 0.764 | 1.709 | 1.117 | 1.090 | 0.837 | 0.667 | 0.471 | 0.812 | 0.908 | 0.954 | 0.978 | 0.312 | 0.108 | 0.054 | 0.028 | 0.552 | 0.801 | 0.898 | 0.962 | 1.710 | 3.561 | 6.227 | 9.409 | split_conformal_interval |
| naive | 4.039 | 2.000 | 0.987 | 2.208 | 0.905 | 1.104 | 0.955 | 0.752 | 0.601 | 0.734 | 0.751 | 0.856 | 0.862 | 0.234 | 0.049 | 0.044 | 0.088 | NA | NA | NA | NA | NA | NA | NA | NA | heuristic_point_envelope |
| naive_residual_calibrated | 4.039 | 2.000 | 0.987 | 2.208 | 0.905 | 1.104 | 0.914 | 0.716 | 0.519 | 0.734 | 0.845 | 0.924 | 0.964 | 0.234 | 0.045 | 0.024 | 0.014 | NA | NA | NA | NA | NA | NA | NA | NA | residual_calibrated_quantile |
| naive_split_conformal | 4.039 | 2.000 | 0.987 | 2.208 | 0.905 | 1.338 | 1.181 | 0.839 | 0.552 | 0.845 | 0.945 | 0.964 | 0.975 | 0.345 | 0.145 | 0.064 | 0.025 | 0.623 | 0.855 | 0.903 | 0.936 | 1.567 | 5.383 | 7.683 | 9.917 | split_conformal_interval |
| seasonal_naive_7 | 4.384 | 3.000 | 0.972 | 2.174 | 0.874 | 1.087 | 0.892 | 0.671 | 0.505 | 0.721 | 0.741 | 0.848 | 0.854 | 0.221 | 0.059 | 0.052 | 0.096 | NA | NA | NA | NA | NA | NA | NA | NA | heuristic_point_envelope |
| seasonal_naive_7_residual_calibrated | 4.384 | 3.000 | 0.972 | 2.174 | 0.874 | 1.087 | 0.898 | 0.642 | 0.479 | 0.721 | 0.892 | 0.934 | 0.971 | 0.221 | 0.092 | 0.034 | 0.021 | NA | NA | NA | NA | NA | NA | NA | NA | residual_calibrated_quantile |
| seasonal_naive_7_split_conformal | 4.384 | 3.000 | 0.972 | 2.174 | 0.874 | 1.309 | 0.990 | 0.787 | 0.531 | 0.833 | 0.934 | 0.965 | 0.987 | 0.333 | 0.134 | 0.065 | 0.037 | 0.636 | 0.823 | 0.904 | 0.954 | 1.543 | 4.131 | 7.631 | 10.974 | split_conformal_interval |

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
| balanced | cvar_robust | moving_average_28_residual_calibrated | 3.022 | 1.000 | 6737.214 | 2.000 | 1.000 | 0.834 | 1871.290 | 4865.924 |
| balanced | cvar_robust | naive | 4.039 | 2.000 | 7251.374 | 3.000 | 1.000 | 0.739 | 2940.004 | 4311.369 |
| balanced | cvar_robust | naive_residual_calibrated | 4.039 | 2.000 | 7988.000 | 4.000 | 2.000 | 0.801 | 2249.250 | 5738.750 |
| balanced | cvar_robust | seasonal_naive_7 | 4.384 | 3.000 | 8310.913 | 5.000 | 2.000 | 0.857 | 1616.024 | 6694.889 |
| balanced | cvar_robust | moving_average_28_split_conformal | 3.022 | 1.000 | 8679.393 | 6.000 | 5.000 | 0.880 | 1348.125 | 7331.268 |
| balanced | cvar_robust | seasonal_naive_7_residual_calibrated | 4.384 | 3.000 | 9802.000 | 7.000 | 4.000 | 0.897 | 1161.000 | 8641.000 |
| balanced | cvar_robust | naive_split_conformal | 4.039 | 2.000 | 11266.000 | 8.000 | 6.000 | 0.879 | 1366.500 | 9899.500 |
| balanced | cvar_robust | seasonal_naive_7_split_conformal | 4.384 | 3.000 | 12214.000 | 9.000 | 6.000 | 0.925 | 843.750 | 11370.250 |
| balanced | newsvendor | moving_average_28 | 3.022 | 1.000 | 5342.143 | 1.000 | 0.000 | 0.785 | 2425.610 | 2916.532 |
| balanced | newsvendor | moving_average_28_residual_calibrated | 3.022 | 1.000 | 5582.393 | 2.000 | 1.000 | 0.757 | 2735.464 | 2846.929 |
| balanced | newsvendor | moving_average_28_split_conformal | 3.022 | 1.000 | 6518.107 | 3.000 | 2.000 | 0.826 | 1961.893 | 4556.214 |

### Rank Disagreement Examples

Rows below show cases where the inventory-cost rank differs from the RMSE rank.

| scenario | policy | model | rmse | rmse_rank | total_cost | inventory_cost_rank | rank_gap | fill_rate | stockout_cost | holding_cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_28_residual_calibrated | 3.022 | 1.000 | 6737.214 | 2.000 | 1.000 | 0.834 | 1871.290 | 4865.924 |
| balanced | cvar_robust | naive | 4.039 | 2.000 | 7251.374 | 3.000 | 1.000 | 0.739 | 2940.004 | 4311.369 |
| balanced | cvar_robust | naive_residual_calibrated | 4.039 | 2.000 | 7988.000 | 4.000 | 2.000 | 0.801 | 2249.250 | 5738.750 |
| balanced | cvar_robust | seasonal_naive_7 | 4.384 | 3.000 | 8310.913 | 5.000 | 2.000 | 0.857 | 1616.024 | 6694.889 |
| balanced | cvar_robust | moving_average_28_split_conformal | 3.022 | 1.000 | 8679.393 | 6.000 | 5.000 | 0.880 | 1348.125 | 7331.268 |
| balanced | cvar_robust | seasonal_naive_7_residual_calibrated | 4.384 | 3.000 | 9802.000 | 7.000 | 4.000 | 0.897 | 1161.000 | 8641.000 |
| balanced | cvar_robust | naive_split_conformal | 4.039 | 2.000 | 11266.000 | 8.000 | 6.000 | 0.879 | 1366.500 | 9899.500 |
| balanced | cvar_robust | seasonal_naive_7_split_conformal | 4.384 | 3.000 | 12214.000 | 9.000 | 6.000 | 0.925 | 843.750 | 11370.250 |
| balanced | newsvendor | moving_average_28_residual_calibrated | 3.022 | 1.000 | 5582.393 | 2.000 | 1.000 | 0.757 | 2735.464 | 2846.929 |
| balanced | newsvendor | moving_average_28_split_conformal | 3.022 | 1.000 | 6518.107 | 3.000 | 2.000 | 0.826 | 1961.893 | 4556.214 |
| balanced | newsvendor | naive_residual_calibrated | 4.039 | 2.000 | 6666.000 | 4.000 | 2.000 | 0.700 | 3384.000 | 3282.000 |
| balanced | newsvendor | naive | 4.039 | 2.000 | 7005.579 | 5.000 | 3.000 | 0.705 | 3321.469 | 3684.110 |

## Stress Tests

Stress-test tables support lead-time, cost-ratio, and demand-shock analysis. The table below shows the cost frontier fields used for these plots.

| scenario | policy | model | holding_cost | stockout_cost | total_cost | fill_rate | service_level | policy_stability |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | cvar_robust | moving_average_28 | 3509.794 | 2026.893 | 5536.686 | 0.820 | 0.846 | 2364.708 |
| balanced | cvar_robust | moving_average_28_residual_calibrated | 4865.924 | 1871.290 | 6737.214 | 0.834 | 0.903 | 2183.172 |
| balanced | cvar_robust | naive | 4311.369 | 2940.004 | 7251.374 | 0.739 | 0.843 | 3430.005 |
| balanced | cvar_robust | naive_residual_calibrated | 5738.750 | 2249.250 | 7988.000 | 0.801 | 0.886 | 2624.125 |
| balanced | cvar_robust | seasonal_naive_7 | 6694.889 | 1616.024 | 8310.913 | 0.857 | 0.883 | 1885.362 |
| balanced | cvar_robust | moving_average_28_split_conformal | 7331.268 | 1348.125 | 8679.393 | 0.880 | 0.934 | 1572.812 |
| balanced | cvar_robust | seasonal_naive_7_residual_calibrated | 8641.000 | 1161.000 | 9802.000 | 0.897 | 0.940 | 1354.500 |
| balanced | cvar_robust | naive_split_conformal | 9899.500 | 1366.500 | 11266.000 | 0.879 | 0.941 | 1594.250 |
| balanced | cvar_robust | seasonal_naive_7_split_conformal | 11370.250 | 843.750 | 12214.000 | 0.925 | 0.958 | 984.375 |
| balanced | newsvendor | moving_average_28 | 2916.532 | 2425.610 | 5342.143 | 0.785 | 0.821 | 2158.497 |
| balanced | newsvendor | moving_average_28_residual_calibrated | 2846.929 | 2735.464 | 5582.393 | 0.757 | 0.812 | 3534.929 |
| balanced | newsvendor | moving_average_28_split_conformal | 4556.214 | 1961.893 | 6518.107 | 0.826 | 0.897 | 4180.089 |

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
- Residual calibration is nonparametric and depends on a short pre-cutoff window.
- Split conformal intervals are pooled by baseline model over the calibration window; they are interval forecasts, not trained distributional demand models.
- The current point forecast set is deterministic: naive, seasonal naive, and moving average.
- Backorder simulation and LightGBM remain deferred.

## Reproducibility Guide

Run the validation and report smoke checks from the `inventory/` project root.

```bash
python3 -m pytest
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m src.reports.report_builder --real-m5 --config configs/data_subset.yaml --cost-scenarios configs/cost_scenarios.yaml --max-items 20 --horizon-days 28 --calibration-window-days 28 --lead-time-days 1 --category FOODS --department FOODS_1 --store CA_1 --store CA_2 --store CA_3 --scenario balanced --scenario high_stockout_penalty --conformal-level 0.5 --conformal-level 0.8 --conformal-level 0.9 --conformal-level 0.95 --output reports/m5_subset_report.md
```
