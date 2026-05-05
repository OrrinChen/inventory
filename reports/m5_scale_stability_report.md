# Decision-Focused Inventory Optimization: M5 Scale Stability Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Dataset and Simulation Assumptions

- This report uses local ignored M5 CSVs as demand, calendar, and price inputs.
- Configured max_items values: [250].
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
| 250.000 | completed | artifacts/phase8_scale/merged/m5_scale_stability_250.csv | merged chunk artifact exists; covered_items=250/250; grid_complete |
| 500.000 | not_run |  | no chunk or merged artifact found |

## Rank Disagreement by Lead Time

| lead_time_days | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.000 | 540.000 | 0.720 | 7200.507 | 0.823 | 4905.523 | 18312.317 | 23217.840 | 0.017 | 0.025 |
| 3.000 | 540.000 | 0.778 | 4076.378 | 0.517 | 14184.073 | 10337.869 | 24521.942 | 0.017 | 0.025 |
| 7.000 | 540.000 | 0.828 | 2788.477 | 0.268 | 22099.692 | 5781.671 | 27881.363 | 0.017 | 0.025 |

## Rank Disagreement by Cost Scenario

| scenario | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | 540.000 | 0.772 | 2204.390 | 0.535 | 8536.811 | 6953.032 | 15489.843 | 0.017 | 0.025 |
| high_overstock_penalty | 540.000 | 0.696 | 8483.714 | 0.509 | 6014.408 | 18980.711 | 24995.118 | 0.017 | 0.025 |
| high_stockout_penalty | 540.000 | 0.857 | 3377.258 | 0.564 | 26638.070 | 8498.114 | 35136.184 | 0.017 | 0.025 |

## Scale Stability Detail

| max_items | item_count | item_store_count | store_count | date_min | date_max | forecast_cutoff | horizon_days | lead_time_days | scenario | policy | model | forecast_uncertainty_source | rmse | rmse_rank | inventory_cost_rank | rank_disagreement_flag | rank_disagreement_rate | cost_regret_vs_best | best_rmse_model | best_inventory_cost_model | total_cost | fill_rate | fill_rate_delta | stockout_cost | stockout_cost_reduction | holding_cost | coverage_error | calibration_error | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | coverage_q_0.50 | coverage_q_0.80 | coverage_q_0.90 | coverage_q_0.95 | interval_coverage_0.50 | interval_coverage_0.80 | interval_coverage_0.90 | interval_coverage_0.95 | interval_width_0.50 | interval_width_0.80 | interval_width_0.90 | interval_width_0.95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.448 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 11939.489 | 0.818 | 0.000 | 4199.864 | 0.000 | 7739.625 | 0.006 | 0.006 | 0.722 | 0.611 | 0.447 | 0.320 | 0.644 | 0.806 | 0.866 | 0.901 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.313 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 11874.657 | 0.826 | 0.000 | 3820.928 | 0.000 | 8053.729 | 0.023 | 0.023 | 0.690 | 0.584 | 0.424 | 0.298 | 0.682 | 0.834 | 0.877 | 0.916 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.870 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 10262.930 | 0.787 | 0.000 | 3544.533 | 0.000 | 6718.396 | 0.023 | 0.023 | 0.594 | 0.521 | 0.384 | 0.275 | 0.654 | 0.823 | 0.866 | 0.913 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.499 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 12455.991 | 0.840 | 0.000 | 3448.358 | 0.000 | 9007.633 | 0.005 | 0.005 | 0.747 | 0.606 | 0.432 | 0.303 | 0.684 | 0.855 | 0.895 | 0.924 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 16.000 | 48.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.917 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 4607.691 | 0.830 | 0.000 | 1556.888 | 0.000 | 3050.803 | 0.022 | 0.022 | 0.869 | 0.729 | 0.533 | 0.383 | 0.696 | 0.830 | 0.878 | 0.903 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.448 | 1.000 | 2.000 | True | 1.000 | 1673.903 | moving_average_28 | moving_average_28 | 13613.393 | 0.838 | 0.019 | 3754.929 | 444.935 | 9858.464 | 0.014 | 0.014 | 0.698 | 0.630 | 0.478 | 0.341 | 0.607 | 0.786 | 0.916 | 0.965 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.313 | 1.000 | 2.000 | True | 1.000 | 1623.789 | moving_average_28 | moving_average_28 | 13498.446 | 0.847 | 0.020 | 3373.580 | 447.348 | 10124.866 | 0.014 | 0.014 | 0.675 | 0.595 | 0.451 | 0.316 | 0.660 | 0.826 | 0.923 | 0.964 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.870 | 1.000 | 2.000 | True | 1.000 | 887.570 | moving_average_28 | moving_average_28 | 11150.500 | 0.802 | 0.014 | 3305.893 | 238.640 | 7844.607 | 0.001 | 0.001 | 0.566 | 0.531 | 0.400 | 0.278 | 0.612 | 0.815 | 0.905 | 0.949 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.499 | 1.000 | 2.000 | True | 1.000 | 1557.009 | moving_average_28 | moving_average_28 | 14013.000 | 0.861 | 0.021 | 2993.250 | 455.108 | 11019.750 | 0.018 | 0.018 | 0.695 | 0.605 | 0.458 | 0.321 | 0.633 | 0.850 | 0.931 | 0.968 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 16.000 | 48.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.917 | 1.000 | 2.000 | True | 1.000 | 638.059 | moving_average_28 | moving_average_28 | 5245.750 | 0.840 | 0.011 | 1457.748 | 99.140 | 3788.002 | 0.003 | 0.003 | 0.832 | 0.748 | 0.577 | 0.406 | 0.642 | 0.827 | 0.903 | 0.956 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 3.715 | 2.000 | 3.000 | True | 1.000 | 4627.560 | moving_average_28 | moving_average_28 | 16567.050 | 0.753 | -0.066 | 5717.429 | -1517.565 | 10849.620 | 0.046 | 0.046 | 1.049 | 0.854 | 0.640 | 0.483 | 0.724 | 0.742 | 0.854 | 0.860 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 3.417 | 3.000 | 3.000 | False | 0.000 | 3558.619 | moving_average_28 | moving_average_28 | 15433.276 | 0.796 | -0.030 | 4481.155 | -660.227 | 10952.121 | 0.025 | 0.025 | 0.978 | 0.765 | 0.546 | 0.387 | 0.742 | 0.775 | 0.867 | 0.880 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 2.504 | 2.000 | 3.000 | True | 1.000 | 2854.126 | moving_average_28 | moving_average_28 | 13117.056 | 0.690 | -0.097 | 5155.858 | -1611.324 | 7961.198 | 0.048 | 0.048 | 0.761 | 0.687 | 0.533 | 0.411 | 0.727 | 0.752 | 0.852 | 0.863 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 4.762 | 3.000 | 3.000 | False | 0.000 | 4177.436 | moving_average_28 | moving_average_28 | 16633.427 | 0.792 | -0.047 | 4467.909 | -1019.551 | 12165.519 | 0.031 | 0.031 | 1.116 | 0.831 | 0.588 | 0.418 | 0.745 | 0.765 | 0.869 | 0.877 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 16.000 | 48.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive | heuristic_point_envelope | 3.429 | 2.000 | 3.000 | True | 1.000 | 1130.726 | moving_average_28 | moving_average_28 | 5738.417 | 0.744 | -0.086 | 2340.583 | -783.695 | 3397.834 | 0.015 | 0.015 | 1.057 | 0.931 | 0.730 | 0.574 | 0.742 | 0.785 | 0.857 | 0.872 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_split_conformal | split_conformal_interval | 2.448 | 1.000 | 4.000 | True | 1.000 | 5241.314 | moving_average_28 | moving_average_28 | 17180.804 | 0.887 | 0.069 | 2606.491 | 1593.373 | 14574.313 | 0.005 | 0.025 | 0.928 | 0.697 | 0.516 | 0.369 | 0.793 | 0.902 | 0.954 | 0.975 | 0.553 | 0.795 | 0.916 | 0.956 | 1.597 | 3.277 | 4.984 | 7.282 |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_split_conformal | split_conformal_interval | 2.313 | 1.000 | 4.000 | True | 1.000 | 4869.343 | moving_average_28 | moving_average_28 | 16744.000 | 0.890 | 0.064 | 2417.679 | 1403.249 | 14326.321 | 0.002 | 0.029 | 0.879 | 0.671 | 0.496 | 0.342 | 0.806 | 0.910 | 0.956 | 0.979 | 0.520 | 0.814 | 0.904 | 0.952 | 1.386 | 3.205 | 4.936 | 6.848 |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 2.504 | 2.000 | 4.000 | True | 1.000 | 2951.570 | moving_average_28 | moving_average_28 | 13214.500 | 0.737 | -0.050 | 4385.250 | -840.717 | 8829.250 | 0.005 | 0.005 | 0.761 | 0.653 | 0.490 | 0.346 | 0.727 | 0.849 | 0.912 | 0.945 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 4.762 | 3.000 | 4.000 | True | 1.000 | 5302.009 | moving_average_28 | moving_average_28 | 17758.000 | 0.862 | 0.022 | 2967.000 | 481.358 | 14791.000 | 0.030 | 0.030 | 1.116 | 0.769 | 0.553 | 0.379 | 0.745 | 0.861 | 0.955 | 0.980 | NA | NA | NA | NA | NA | NA | NA | NA |
| 250.000 | 16.000 | 48.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | naive_residual_calibrated | residual_calibrated_quantile | 3.429 | 2.000 | 4.000 | True | 1.000 | 1521.309 | moving_average_28 | moving_average_28 | 6129.000 | 0.785 | -0.044 | 1960.500 | -403.612 | 4168.500 | 0.000 | 0.000 | 1.057 | 0.910 | 0.707 | 0.495 | 0.742 | 0.839 | 0.919 | 0.950 | NA | NA | NA | NA | NA | NA | NA | NA |

## Known Limitations

- This is bounded subset evidence, not a full M5 leaderboard or full-scale study.
- M5 does not provide true inventory states, replenishment logs, or stockout penalties.
- Large configurations such as 250 or 500 items can be slow because they run the full forecast-to-simulation loop for every lead-time and scenario slice.
- This run records configured max_items values exactly: [250].
- Chunked evidence is not a single monolithic full-M5 run; it is merged from completed chunk artifacts with identical grid settings.

## Reproducibility Guide

```bash
python3 -m src.evaluation.scale_stability --real-m5 --max-items 100 --chunk-size 25 --chunk-index 0 --resume
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 100
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 100 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```
