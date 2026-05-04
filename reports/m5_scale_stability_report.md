# Decision-Focused Inventory Optimization: M5 Scale Stability Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Dataset and Simulation Assumptions

- This report uses local ignored M5 CSVs as demand, calendar, and price inputs.
- Configured max_items values: [20].
- Configured lead_time_days values: [1, 3, 7].
- Configured cost scenarios: ['balanced', 'high_stockout_penalty', 'high_overstock_penalty'].
- Subset filters: categories=['FOODS'], departments=['FOODS_1'], stores=['CA_1', 'CA_2', 'CA_3'].
- Each detail row records date_min, date_max, forecast_cutoff, horizon_days, and lead_time_days for the exact run slice.
- Future demand is used only as held-out evaluation demand.
- Inventory costs are simulated outcomes based on explicit scenario assumptions.

## Evidence Status

| max_items | status | artifact | notes |
| --- | --- | --- | --- |
| 20.000 | completed | reports/tables/m5_scale_stability.csv | current committed scale table includes this max_items value |
| 100.000 | partial | artifacts/phase8_scale/merged/m5_scale_stability_100.csv | merged chunk artifact exists but evidence is incomplete; covered_items=100/100; grid_incomplete: lead_times=[1], scenarios=['balanced'], uncertainty_sources=['split_conformal_interval'] |
| 250.000 | not_run |  | no chunk or merged artifact found |
| 500.000 | not_run |  | no chunk or merged artifact found |

## Rank Disagreement by Lead Time

| lead_time_days | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.000 | 108.000 | 0.694 | 4144.797 | 0.821 | 3087.334 | 9794.533 | 12881.866 | 0.019 | 0.028 |
| 3.000 | 108.000 | 0.685 | 2258.305 | 0.494 | 9192.509 | 5470.262 | 14662.771 | 0.019 | 0.028 |
| 7.000 | 108.000 | 0.769 | 1697.396 | 0.251 | 13857.299 | 3123.030 | 16980.329 | 0.019 | 0.028 |

## Rank Disagreement by Cost Scenario

| scenario | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | 108.000 | 0.704 | 1259.479 | 0.521 | 5401.694 | 3691.483 | 9093.177 | 0.019 | 0.028 |
| high_overstock_penalty | 108.000 | 0.611 | 4558.685 | 0.497 | 3780.772 | 10009.381 | 13790.153 | 0.019 | 0.028 |
| high_stockout_penalty | 108.000 | 0.833 | 2282.335 | 0.549 | 16954.676 | 4686.961 | 21641.637 | 0.019 | 0.028 |

## Scale Stability Detail

| max_items | item_count | item_store_count | store_count | date_min | date_max | forecast_cutoff | horizon_days | lead_time_days | scenario | policy | model | forecast_uncertainty_source | rmse | rmse_rank | inventory_cost_rank | rank_disagreement_flag | rank_disagreement_rate | cost_regret_vs_best | best_rmse_model | best_inventory_cost_model | total_cost | fill_rate | fill_rate_delta | stockout_cost | stockout_cost_reduction | holding_cost | coverage_error | calibration_error | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | coverage_q_0.50 | coverage_q_0.80 | coverage_q_0.90 | coverage_q_0.95 | interval_coverage_0.50 | interval_coverage_0.80 | interval_coverage_0.90 | interval_coverage_0.95 | interval_width_0.50 | interval_width_0.80 | interval_width_0.90 | interval_width_0.95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 3.022 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 5536.686 | 0.820 | 0.000 | 2026.893 | 0.000 | 3509.794 | 0.025 | 0.025 | 0.854 | 0.710 | 0.525 | 0.382 | 0.655 | 0.830 | 0.875 | 0.905 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 3.022 | 1.000 | 2.000 | True | 1.000 | 1200.528 | moving_average_28 | moving_average_28 | 6737.214 | 0.834 | 0.014 | 1871.290 | 155.603 | 4865.924 | 0.009 | 0.009 | 0.829 | 0.752 | 0.593 | 0.434 | 0.598 | 0.821 | 0.917 | 0.959 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 4.039 | 2.000 | 3.000 | True | 1.000 | 1714.687 | moving_average_28 | moving_average_28 | 7251.374 | 0.739 | -0.081 | 2940.004 | -913.111 | 4311.369 | 0.044 | 0.044 | 1.104 | 0.955 | 0.752 | 0.601 | 0.734 | 0.751 | 0.856 | 0.862 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 4.039 | 2.000 | 4.000 | True | 1.000 | 2451.314 | moving_average_28 | moving_average_28 | 7988.000 | 0.801 | -0.020 | 2249.250 | -222.357 | 5738.750 | 0.014 | 0.014 | 1.104 | 0.914 | 0.716 | 0.519 | 0.734 | 0.845 | 0.924 | 0.964 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | seasonal_naive_7 | heuristic_point_envelope | 4.384 | 3.000 | 5.000 | True | 1.000 | 2774.227 | moving_average_28 | moving_average_28 | 8310.913 | 0.857 | 0.036 | 1616.024 | 410.869 | 6694.889 | 0.052 | 0.052 | 1.087 | 0.892 | 0.671 | 0.505 | 0.721 | 0.741 | 0.848 | 0.854 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_split_conformal | split_conformal_interval | 3.022 | 1.000 | 6.000 | True | 1.000 | 3142.706 | moving_average_28 | moving_average_28 | 8679.393 | 0.880 | 0.060 | 1348.125 | 678.768 | 7331.268 | 0.001 | 0.028 | 1.090 | 0.837 | 0.667 | 0.471 | 0.812 | 0.908 | 0.954 | 0.978 | 0.552 | 0.801 | 0.898 | 0.962 | 1.710 | 3.561 | 6.227 | 9.409 |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | seasonal_naive_7_residual_calibrated | residual_calibrated_quantile | 4.384 | 3.000 | 7.000 | True | 1.000 | 4265.314 | moving_average_28 | moving_average_28 | 9802.000 | 0.897 | 0.077 | 1161.000 | 865.893 | 8641.000 | 0.021 | 0.021 | 1.087 | 0.898 | 0.642 | 0.479 | 0.721 | 0.892 | 0.934 | 0.971 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_split_conformal | split_conformal_interval | 4.039 | 2.000 | 8.000 | True | 1.000 | 5729.314 | moving_average_28 | moving_average_28 | 11266.000 | 0.879 | 0.059 | 1366.500 | 660.393 | 9899.500 | 0.003 | 0.025 | 1.338 | 1.181 | 0.839 | 0.552 | 0.845 | 0.945 | 0.964 | 0.975 | 0.623 | 0.855 | 0.903 | 0.936 | 1.567 | 5.383 | 7.683 | 9.917 |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | seasonal_naive_7_split_conformal | split_conformal_interval | 4.384 | 3.000 | 9.000 | True | 1.000 | 6677.314 | moving_average_28 | moving_average_28 | 12214.000 | 0.925 | 0.105 | 843.750 | 1183.143 | 11370.250 | 0.004 | 0.037 | 1.309 | 0.990 | 0.787 | 0.531 | 0.833 | 0.934 | 0.965 | 0.987 | 0.636 | 0.823 | 0.904 | 0.954 | 1.543 | 4.131 | 7.631 | 10.974 |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | moving_average_28 | heuristic_point_envelope | 3.022 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 5342.143 | 0.785 | 0.000 | 2425.610 | 0.000 | 2916.532 | 0.025 | 0.025 | 0.854 | 0.710 | 0.525 | 0.382 | 0.655 | 0.830 | 0.875 | 0.905 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | moving_average_28_residual_calibrated | residual_calibrated_quantile | 3.022 | 1.000 | 2.000 | True | 1.000 | 240.250 | moving_average_28 | moving_average_28 | 5582.393 | 0.757 | -0.027 | 2735.464 | -309.854 | 2846.929 | 0.009 | 0.009 | 0.829 | 0.752 | 0.593 | 0.434 | 0.598 | 0.821 | 0.917 | 0.959 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | moving_average_28_split_conformal | split_conformal_interval | 3.022 | 1.000 | 3.000 | True | 1.000 | 1175.964 | moving_average_28 | moving_average_28 | 6518.107 | 0.826 | 0.041 | 1961.893 | 463.717 | 4556.214 | 0.001 | 0.028 | 1.090 | 0.837 | 0.667 | 0.471 | 0.812 | 0.908 | 0.954 | 0.978 | 0.552 | 0.801 | 0.898 | 0.962 | 1.710 | 3.561 | 6.227 | 9.409 |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | naive_residual_calibrated | residual_calibrated_quantile | 4.039 | 2.000 | 4.000 | True | 1.000 | 1323.857 | moving_average_28 | moving_average_28 | 6666.000 | 0.700 | -0.085 | 3384.000 | -958.390 | 3282.000 | 0.014 | 0.014 | 1.104 | 0.914 | 0.716 | 0.519 | 0.734 | 0.845 | 0.924 | 0.964 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | naive | heuristic_point_envelope | 4.039 | 2.000 | 5.000 | True | 1.000 | 1663.437 | moving_average_28 | moving_average_28 | 7005.579 | 0.705 | -0.079 | 3321.469 | -895.859 | 3684.110 | 0.044 | 0.044 | 1.104 | 0.955 | 0.752 | 0.601 | 0.734 | 0.751 | 0.856 | 0.862 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | seasonal_naive_7 | heuristic_point_envelope | 4.384 | 3.000 | 6.000 | True | 1.000 | 2439.463 | moving_average_28 | moving_average_28 | 7781.605 | 0.827 | 0.042 | 1947.831 | 477.779 | 5833.774 | 0.052 | 0.052 | 1.087 | 0.892 | 0.671 | 0.505 | 0.721 | 0.741 | 0.848 | 0.854 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | seasonal_naive_7_residual_calibrated | residual_calibrated_quantile | 4.384 | 3.000 | 7.000 | True | 1.000 | 2697.857 | moving_average_28 | moving_average_28 | 8040.000 | 0.853 | 0.068 | 1662.000 | 763.610 | 6378.000 | 0.021 | 0.021 | 1.087 | 0.898 | 0.642 | 0.479 | 0.721 | 0.892 | 0.934 | 0.971 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | seasonal_naive_7_split_conformal | split_conformal_interval | 4.384 | 3.000 | 8.000 | True | 1.000 | 3801.857 | moving_average_28 | moving_average_28 | 9144.000 | 0.887 | 0.102 | 1275.000 | 1150.610 | 7869.000 | 0.004 | 0.037 | 1.309 | 0.990 | 0.787 | 0.531 | 0.833 | 0.934 | 0.965 | 0.987 | 0.636 | 0.823 | 0.904 | 0.954 | 1.543 | 4.131 | 7.631 | 10.974 |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | newsvendor | naive_split_conformal | split_conformal_interval | 4.039 | 2.000 | 9.000 | True | 1.000 | 4003.857 | moving_average_28 | moving_average_28 | 9346.000 | 0.845 | 0.060 | 1749.000 | 676.610 | 7597.000 | 0.003 | 0.025 | 1.338 | 1.181 | 0.839 | 0.552 | 0.845 | 0.945 | 0.964 | 0.975 | 0.623 | 0.855 | 0.903 | 0.936 | 1.567 | 5.383 | 7.683 | 9.917 |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | point_safety_stock | moving_average_28 | heuristic_point_envelope | 3.022 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 5430.183 | 0.804 | 0.000 | 2214.100 | 0.000 | 3216.083 | 0.025 | 0.025 | 0.854 | 0.710 | 0.525 | 0.382 | 0.655 | 0.830 | 0.875 | 0.905 | NA | NA | NA | NA | NA | NA | NA | NA |
| 20.000 | 20.000 | 60.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | point_safety_stock | moving_average_28_residual_calibrated | residual_calibrated_quantile | 3.022 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 5430.183 | 0.804 | 0.000 | 2214.100 | 0.000 | 3216.083 | 0.009 | 0.009 | 0.829 | 0.752 | 0.593 | 0.434 | 0.598 | 0.821 | 0.917 | 0.959 | NA | NA | NA | NA | NA | NA | NA | NA |

## Known Limitations

- This is bounded subset evidence, not a full M5 leaderboard or full-scale study.
- M5 does not provide true inventory states, replenishment logs, or stockout penalties.
- Large configurations such as 250 or 500 items can be slow because they run the full forecast-to-simulation loop for every lead-time and scenario slice.
- This run records configured max_items values exactly: [20].

## Reproducibility Guide

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
python3 -m src.evaluation.scale_stability --real-m5 --config configs/data_subset.yaml --cost-scenarios configs/cost_scenarios.yaml --max-items 20 --lead-time-days 1 --lead-time-days 3 --lead-time-days 7 --scenario balanced --scenario high_stockout_penalty --scenario high_overstock_penalty --category FOODS --department FOODS_1 --store CA_1 --store CA_2 --store CA_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```
