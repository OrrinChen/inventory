# Decision-Focused Inventory Optimization: M5 Scale Stability Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Dataset and Simulation Assumptions

- This report uses local ignored M5 CSVs as demand, calendar, and price inputs.
- Configured max_items values: [100].
- Configured lead_time_days values: [1, 3, 7].
- Configured cost scenarios: ['balanced', 'high_stockout_penalty', 'high_overstock_penalty'].
- Subset filters: categories=['FOODS'], departments=['FOODS_1'], stores=['CA_1', 'CA_2', 'CA_3'].
- Each detail row records date_min, date_max, forecast_cutoff, horizon_days, and lead_time_days for the exact run slice.
- Future demand is used only as held-out evaluation demand.
- Inventory costs are simulated outcomes based on explicit scenario assumptions.
- This report is built from completed chunk artifacts under artifacts/phase8_scale/.
- Each detail row is a chunk-level decision-evidence row; max_items records the configured total item coverage and item_count records the chunk item count.

## Evidence Status

| max_items | status | artifact | notes |
| --- | --- | --- | --- |
| 20.000 | not_run |  | no chunk or merged artifact found |
| 100.000 | completed | artifacts/phase8_scale/merged/m5_scale_stability_100.csv | merged chunk artifact exists; covered_items=100/100; grid_complete |
| 250.000 | smoke_completed | artifacts/phase8_scale/merged/m5_scale_stability_250_smoke.csv | smoke merged artifact exists; covered_items=250/250; smoke_grid_complete |
| 500.000 | not_run |  | no chunk or merged artifact found |

## Rank Disagreement by Lead Time

| lead_time_days | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.000 | 432.000 | 0.729 | 4303.306 | 0.832 | 2863.142 | 10782.404 | 13645.546 | 0.020 | 0.029 |
| 3.000 | 432.000 | 0.771 | 2400.023 | 0.520 | 8711.497 | 6043.405 | 14754.901 | 0.020 | 0.029 |
| 7.000 | 432.000 | 0.819 | 1698.705 | 0.266 | 13606.167 | 3473.343 | 17079.510 | 0.020 | 0.029 |

## Rank Disagreement by Cost Scenario

| scenario | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | 432.000 | 0.782 | 1314.786 | 0.538 | 5220.099 | 4094.727 | 9314.826 | 0.020 | 0.029 |
| high_overstock_penalty | 432.000 | 0.701 | 5072.433 | 0.512 | 3670.331 | 11164.024 | 14834.355 | 0.020 | 0.029 |
| high_stockout_penalty | 432.000 | 0.836 | 2014.814 | 0.567 | 16290.375 | 5040.402 | 21330.777 | 0.020 | 0.029 |

## Scale Stability Detail

| max_items | item_count | item_store_count | store_count | date_min | date_max | forecast_cutoff | horizon_days | lead_time_days | scenario | policy | model | forecast_uncertainty_source | rmse | rmse_rank | inventory_cost_rank | rank_disagreement_flag | rank_disagreement_rate | cost_regret_vs_best | best_rmse_model | best_inventory_cost_model | total_cost | fill_rate | fill_rate_delta | stockout_cost | stockout_cost_reduction | holding_cost | coverage_error | calibration_error | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | coverage_q_0.50 | coverage_q_0.80 | coverage_q_0.90 | coverage_q_0.95 | interval_coverage_0.50 | interval_coverage_0.80 | interval_coverage_0.90 | interval_coverage_0.95 | interval_width_0.50 | interval_width_0.80 | interval_width_0.90 | interval_width_0.95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.831 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 6536.442 | 0.806 | 0.000 | 2495.278 | 0.000 | 4041.164 | 0.020 | 0.020 | 0.787 | 0.670 | 0.501 | 0.368 | 0.651 | 0.820 | 0.872 | 0.901 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.992 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 5403.047 | 0.834 | 0.000 | 1704.586 | 0.000 | 3698.461 | 0.008 | 0.008 | 0.658 | 0.552 | 0.394 | 0.273 | 0.637 | 0.792 | 0.860 | 0.901 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.970 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 5312.954 | 0.796 | 0.000 | 1837.618 | 0.000 | 3475.336 | 0.025 | 0.025 | 0.602 | 0.531 | 0.389 | 0.277 | 0.669 | 0.825 | 0.864 | 0.911 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.611 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 6561.704 | 0.847 | 0.000 | 1983.310 | 0.000 | 4578.393 | 0.009 | 0.009 | 0.777 | 0.637 | 0.458 | 0.320 | 0.695 | 0.842 | 0.891 | 0.922 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.831 | 1.000 | 2.000 | True | 1.000 | 1056.139 | moving_average_28 | moving_average_28 | 7592.581 | 0.814 | 0.008 | 2388.761 | 106.517 | 5203.821 | 0.006 | 0.006 | 0.765 | 0.704 | 0.553 | 0.407 | 0.628 | 0.793 | 0.906 | 0.957 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.992 | 1.000 | 2.000 | True | 1.000 | 618.538 | moving_average_28 | moving_average_28 | 6021.585 | 0.867 | 0.033 | 1364.036 | 340.550 | 4657.549 | 0.023 | 0.023 | 0.632 | 0.557 | 0.403 | 0.273 | 0.603 | 0.766 | 0.923 | 0.973 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.970 | 1.000 | 2.000 | True | 1.000 | 584.725 | moving_average_28 | moving_average_28 | 5897.679 | 0.818 | 0.022 | 1640.571 | 197.046 | 4257.107 | 0.009 | 0.009 | 0.590 | 0.542 | 0.407 | 0.287 | 0.649 | 0.813 | 0.912 | 0.959 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.611 | 1.000 | 2.000 | True | 1.000 | 1092.136 | moving_average_28 | moving_average_28 | 7653.839 | 0.868 | 0.020 | 1718.571 | 264.739 | 5935.268 | 0.023 | 0.023 | 0.760 | 0.648 | 0.492 | 0.355 | 0.672 | 0.836 | 0.923 | 0.974 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_split_conformal | split_conformal_interval | 1.992 | 1.000 | 3.000 | True | 1.000 | 2144.185 | moving_average_28 | moving_average_28 | 7547.232 | 0.918 | 0.084 | 841.714 | 862.871 | 6705.518 | 0.002 | 0.031 | 0.897 | 0.624 | 0.439 | 0.292 | 0.809 | 0.906 | 0.958 | 0.981 | 0.596 | 0.798 | 0.933 | 0.968 | 1.818 | 3.369 | 4.907 | 6.364 |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 3.785 | 2.000 | 3.000 | True | 1.000 | 2072.041 | moving_average_28 | moving_average_28 | 8608.483 | 0.729 | -0.078 | 3492.293 | -997.015 | 5116.190 | 0.048 | 0.048 | 1.041 | 0.902 | 0.706 | 0.559 | 0.724 | 0.741 | 0.852 | 0.859 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 2.628 | 2.000 | 3.000 | True | 1.000 | 1558.836 | moving_average_28 | moving_average_28 | 6871.789 | 0.743 | -0.053 | 2316.122 | -478.504 | 4555.667 | 0.035 | 0.035 | 0.822 | 0.694 | 0.513 | 0.375 | 0.732 | 0.765 | 0.855 | 0.868 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 4.055 | 3.000 | 3.000 | False | 0.000 | 1999.783 | moving_average_28 | moving_average_28 | 8561.486 | 0.833 | -0.014 | 2165.033 | -181.723 | 6396.454 | 0.016 | 0.016 | 1.133 | 0.835 | 0.579 | 0.399 | 0.752 | 0.784 | 0.879 | 0.891 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_split_conformal | split_conformal_interval | 1.970 | 1.000 | 4.000 | True | 1.000 | 1715.546 | moving_average_28 | moving_average_28 | 7028.500 | 0.862 | 0.066 | 1241.143 | 596.475 | 5787.357 | 0.000 | 0.019 | 0.785 | 0.588 | 0.433 | 0.297 | 0.800 | 0.897 | 0.944 | 0.969 | 0.529 | 0.826 | 0.913 | 0.950 | 1.399 | 2.829 | 4.091 | 5.575 |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 3.643 | 3.000 | 4.000 | True | 1.000 | 2555.519 | moving_average_28 | moving_average_28 | 7958.566 | 0.783 | -0.051 | 2225.136 | -520.550 | 5733.430 | 0.045 | 0.045 | 1.057 | 0.806 | 0.573 | 0.406 | 0.723 | 0.742 | 0.855 | 0.860 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 3.785 | 2.000 | 4.000 | True | 1.000 | 2731.058 | moving_average_28 | moving_average_28 | 9267.500 | 0.787 | -0.019 | 2745.000 | -249.722 | 6522.500 | 0.008 | 0.008 | 1.041 | 0.862 | 0.670 | 0.481 | 0.724 | 0.841 | 0.929 | 0.958 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 4.055 | 3.000 | 4.000 | True | 1.000 | 2556.796 | moving_average_28 | moving_average_28 | 9118.500 | 0.876 | 0.028 | 1614.000 | 369.310 | 7504.500 | 0.028 | 0.028 | 1.133 | 0.780 | 0.562 | 0.378 | 0.752 | 0.862 | 0.950 | 0.978 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 3.643 | 3.000 | 5.000 | True | 1.000 | 2926.453 | moving_average_28 | moving_average_28 | 8329.500 | 0.872 | 0.039 | 1308.000 | 396.586 | 7021.500 | 0.032 | 0.032 | 1.057 | 0.736 | 0.510 | 0.336 | 0.723 | 0.847 | 0.947 | 0.982 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 2.628 | 2.000 | 5.000 | True | 1.000 | 2008.296 | moving_average_28 | moving_average_28 | 7321.250 | 0.816 | 0.020 | 1655.250 | 182.368 | 5666.000 | 0.021 | 0.021 | 0.822 | 0.656 | 0.488 | 0.325 | 0.732 | 0.848 | 0.953 | 0.971 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | seasonal_naive_7 | heuristic_point_envelope | 4.049 | 3.000 | 5.000 | True | 1.000 | 3104.695 | moving_average_28 | moving_average_28 | 9641.138 | 0.835 | 0.029 | 2121.062 | 374.216 | 7520.076 | 0.057 | 0.057 | 0.993 | 0.839 | 0.639 | 0.485 | 0.711 | 0.730 | 0.843 | 0.850 | NA | NA | NA | NA | NA | NA | NA | NA |
| 100.000 | 25.000 | 75.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | seasonal_naive_7 | heuristic_point_envelope | 3.970 | 2.000 | 5.000 | True | 1.000 | 3140.155 | moving_average_28 | moving_average_28 | 9701.858 | 0.884 | 0.036 | 1509.782 | 473.528 | 8192.076 | 0.027 | 0.027 | 1.047 | 0.820 | 0.591 | 0.426 | 0.748 | 0.773 | 0.873 | 0.883 | NA | NA | NA | NA | NA | NA | NA | NA |

## Known Limitations

- This is bounded subset evidence, not a full M5 leaderboard or full-scale study.
- M5 does not provide true inventory states, replenishment logs, or stockout penalties.
- Large configurations such as 250 or 500 items can be slow because they run the full forecast-to-simulation loop for every lead-time and scenario slice.
- This run records configured max_items values exactly: [100].
- Chunked evidence is not a single monolithic full-M5 run; it is merged from completed chunk artifacts with identical grid settings.

## Reproducibility Guide

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```
