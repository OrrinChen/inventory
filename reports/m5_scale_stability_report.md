# Decision-Focused Inventory Optimization: M5 Scale Stability Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Dataset and Simulation Assumptions

- This report uses local ignored M5 CSVs as demand, calendar, and price inputs.
- Configured max_items values: [500].
- Configured lead_time_days values: [1, 3, 7].
- Configured cost scenarios: ['balanced', 'high_stockout_penalty', 'high_overstock_penalty'].
- Subset filters: categories=['FOODS'], departments=['FOODS_1', 'FOODS_2', 'FOODS_3'], stores=['CA_1', 'CA_2', 'CA_3'].
- Each detail row records date_min, date_max, forecast_cutoff, horizon_days, and lead_time_days for the exact run slice.
- Future demand is used only as held-out evaluation demand.
- Inventory costs are simulated outcomes based on explicit scenario assumptions.
- This report is built from completed chunk artifacts under artifacts/phase8_scale/.
- Each detail row is a chunk-level decision-evidence row; max_items records the configured total item coverage and item_count records the chunk item count.

## Evidence Status

| max_items | status | artifact | notes |
| --- | --- | --- | --- |
| 20.000 | not_run |  | no chunk or merged artifact found |
| 100.000 | completed | artifacts/phase8_scale/merged/m5_scale_stability_100.csv | merged chunk artifact exists; covered_items=100/100; config_hash=legacy; grid_complete |
| 250.000 | completed | artifacts/phase8_scale/merged/m5_scale_stability_250.csv | merged chunk artifact exists; covered_items=250/250; config_hash=legacy; grid_complete |
| 500.000 | completed | artifacts/phase8_scale/merged/m5_scale_stability_500.csv | merged chunk artifact exists; covered_items=500/500; config_hash=7bee1630b51d247a70870cb5; grid_complete |

## Rank Disagreement by Lead Time

| lead_time_days | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.000 | 1080.000 | 0.719 | 6041.992 | 0.807 | 5513.663 | 16904.108 | 22417.771 | 0.019 | 0.026 |
| 3.000 | 1080.000 | 0.780 | 3538.860 | 0.492 | 15504.196 | 9509.005 | 25013.201 | 0.019 | 0.026 |
| 7.000 | 1080.000 | 0.819 | 2482.178 | 0.252 | 23377.230 | 5294.270 | 28671.500 | 0.019 | 0.026 |

## Rank Disagreement by Cost Scenario

| scenario | rows | rank_disagreement_rate | mean_cost_regret_vs_best | mean_fill_rate | mean_stockout_cost | mean_holding_cost | mean_total_cost | mean_coverage_error | mean_calibration_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced | 1080.000 | 0.775 | 1870.074 | 0.516 | 9185.675 | 6431.842 | 15617.516 | 0.019 | 0.026 |
| high_overstock_penalty | 1080.000 | 0.694 | 6963.276 | 0.487 | 6487.255 | 17439.567 | 23926.822 | 0.019 | 0.026 |
| high_stockout_penalty | 1080.000 | 0.849 | 3229.679 | 0.547 | 28722.160 | 7835.974 | 36558.133 | 0.019 | 0.026 |

## Scale Stability Detail

| max_items | item_count | item_store_count | store_count | date_min | date_max | forecast_cutoff | horizon_days | lead_time_days | scenario | policy | model | forecast_uncertainty_source | rmse | rmse_rank | inventory_cost_rank | rank_disagreement_flag | rank_disagreement_rate | cost_regret_vs_best | best_rmse_model | best_inventory_cost_model | total_cost | fill_rate | fill_rate_delta | stockout_cost | stockout_cost_reduction | holding_cost | coverage_error | calibration_error | pinball_loss_q_0.50 | pinball_loss_q_0.80 | pinball_loss_q_0.90 | pinball_loss_q_0.95 | coverage_q_0.50 | coverage_q_0.80 | coverage_q_0.90 | coverage_q_0.95 | interval_coverage_0.50 | interval_coverage_0.80 | interval_coverage_0.90 | interval_coverage_0.95 | interval_width_0.50 | interval_width_0.80 | interval_width_0.90 | interval_width_0.95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.448 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 11939.489 | 0.818 | 0.000 | 4199.864 | 0.000 | 7739.625 | 0.006 | 0.006 | 0.722 | 0.611 | 0.447 | 0.320 | 0.644 | 0.806 | 0.866 | 0.901 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.313 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 11874.657 | 0.826 | 0.000 | 3820.928 | 0.000 | 8053.729 | 0.023 | 0.023 | 0.690 | 0.584 | 0.424 | 0.298 | 0.682 | 0.834 | 0.877 | 0.916 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.870 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 10262.930 | 0.787 | 0.000 | 3544.533 | 0.000 | 6718.396 | 0.023 | 0.023 | 0.594 | 0.521 | 0.384 | 0.275 | 0.654 | 0.823 | 0.866 | 0.913 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.499 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 12455.991 | 0.840 | 0.000 | 3448.358 | 0.000 | 9007.633 | 0.005 | 0.005 | 0.747 | 0.606 | 0.432 | 0.303 | 0.684 | 0.855 | 0.895 | 0.924 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 2.363 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 12001.121 | 0.815 | 0.000 | 4439.058 | 0.000 | 7562.063 | 0.010 | 0.010 | 0.700 | 0.611 | 0.453 | 0.327 | 0.657 | 0.810 | 0.865 | 0.898 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.440 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 8565.156 | 0.832 | 0.000 | 2595.521 | 0.000 | 5969.636 | 0.024 | 0.024 | 0.484 | 0.424 | 0.300 | 0.202 | 0.637 | 0.825 | 0.876 | 0.913 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.606 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 8987.449 | 0.808 | 0.000 | 2962.730 | 0.000 | 6024.719 | 0.010 | 0.010 | 0.518 | 0.446 | 0.322 | 0.225 | 0.611 | 0.810 | 0.873 | 0.916 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.608 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 9481.879 | 0.816 | 0.000 | 3126.889 | 0.000 | 6354.989 | 0.012 | 0.012 | 0.542 | 0.471 | 0.338 | 0.232 | 0.639 | 0.812 | 0.864 | 0.908 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.879 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 9736.187 | 0.819 | 0.000 | 3326.630 | 0.000 | 6409.557 | 0.006 | 0.006 | 0.567 | 0.493 | 0.355 | 0.247 | 0.640 | 0.806 | 0.875 | 0.909 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28 | heuristic_point_envelope | 1.689 | 1.000 | 1.000 | False | 0.000 | 0.000 | moving_average_28 | moving_average_28 | 9423.448 | 0.816 | 0.000 | 3126.151 | 0.000 | 6297.297 | 0.022 | 0.022 | 0.530 | 0.467 | 0.343 | 0.241 | 0.651 | 0.831 | 0.878 | 0.914 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.448 | 1.000 | 2.000 | True | 1.000 | 1673.903 | moving_average_28 | moving_average_28 | 13613.393 | 0.838 | 0.019 | 3754.929 | 444.935 | 9858.464 | 0.014 | 0.014 | 0.698 | 0.630 | 0.478 | 0.341 | 0.607 | 0.786 | 0.916 | 0.965 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.313 | 1.000 | 2.000 | True | 1.000 | 1623.789 | moving_average_28 | moving_average_28 | 13498.446 | 0.847 | 0.020 | 3373.580 | 447.348 | 10124.866 | 0.014 | 0.014 | 0.675 | 0.595 | 0.451 | 0.316 | 0.660 | 0.826 | 0.923 | 0.964 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.870 | 1.000 | 2.000 | True | 1.000 | 887.570 | moving_average_28 | moving_average_28 | 11150.500 | 0.802 | 0.014 | 3305.893 | 238.640 | 7844.607 | 0.001 | 0.001 | 0.566 | 0.531 | 0.400 | 0.278 | 0.612 | 0.815 | 0.905 | 0.949 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.499 | 1.000 | 2.000 | True | 1.000 | 1557.009 | moving_average_28 | moving_average_28 | 14013.000 | 0.861 | 0.021 | 2993.250 | 455.108 | 11019.750 | 0.018 | 0.018 | 0.695 | 0.605 | 0.458 | 0.321 | 0.633 | 0.850 | 0.931 | 0.968 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 2.363 | 1.000 | 2.000 | True | 1.000 | 1025.642 | moving_average_28 | moving_average_28 | 13026.763 | 0.818 | 0.003 | 4369.440 | 69.618 | 8657.324 | 0.003 | 0.003 | 0.675 | 0.632 | 0.482 | 0.338 | 0.605 | 0.792 | 0.892 | 0.947 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.440 | 1.000 | 2.000 | True | 1.000 | 347.736 | moving_average_28 | moving_average_28 | 8912.893 | 0.823 | -0.008 | 2724.589 | -129.069 | 6188.304 | 0.006 | 0.006 | 0.465 | 0.434 | 0.315 | 0.204 | 0.599 | 0.786 | 0.887 | 0.944 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.606 | 1.000 | 2.000 | True | 1.000 | 792.171 | moving_average_28 | moving_average_28 | 9779.620 | 0.830 | 0.022 | 2621.976 | 340.754 | 7157.644 | 0.003 | 0.003 | 0.499 | 0.451 | 0.331 | 0.225 | 0.577 | 0.803 | 0.909 | 0.957 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.608 | 1.000 | 2.000 | True | 1.000 | 788.050 | moving_average_28 | moving_average_28 | 10269.929 | 0.835 | 0.019 | 2803.661 | 323.229 | 7466.268 | 0.004 | 0.004 | 0.521 | 0.478 | 0.347 | 0.230 | 0.597 | 0.796 | 0.908 | 0.954 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.879 | 1.000 | 2.000 | True | 1.000 | 769.120 | moving_average_28 | moving_average_28 | 10505.307 | 0.818 | -0.001 | 3342.257 | -15.628 | 7163.050 | 0.003 | 0.003 | 0.552 | 0.508 | 0.380 | 0.262 | 0.611 | 0.790 | 0.897 | 0.946 | NA | NA | NA | NA | NA | NA | NA | NA |
| 500.000 | 50.000 | 150.000 | 3.000 | 2011-01-29 | 2016-04-24 | 2016-03-27 | 28.000 | 1.000 | balanced | cvar_robust | moving_average_28_residual_calibrated | residual_calibrated_quantile | 1.689 | 1.000 | 2.000 | True | 1.000 | 789.141 | moving_average_28 | moving_average_28 | 10212.589 | 0.824 | 0.008 | 2997.830 | 128.321 | 7214.759 | 0.002 | 0.002 | 0.506 | 0.478 | 0.360 | 0.247 | 0.613 | 0.812 | 0.902 | 0.955 | NA | NA | NA | NA | NA | NA | NA | NA |

## Known Limitations

- This is bounded subset evidence, not a full M5 leaderboard or full-scale study.
- M5 does not provide true inventory states, replenishment logs, or stockout penalties.
- Large configurations such as 250 or 500 items can be slow because they run the full forecast-to-simulation loop for every lead-time and scenario slice.
- This run records configured max_items values exactly: [500].
- Chunked evidence is not a single monolithic full-M5 run; it is merged from completed chunk artifacts with identical grid settings.

## Reproducibility Guide

```bash
for i in {0..9}; do python3 -m src.evaluation.scale_stability --real-m5 --max-items 500 --category FOODS --department FOODS_1 --department FOODS_2 --department FOODS_3 --store CA_1 --store CA_2 --store CA_3 --chunk-size 50 --chunk-index "$i" --resume; done
python3 -m src.evaluation.scale_stability --merge-chunks --max-items 500 --category FOODS --department FOODS_1 --department FOODS_2 --department FOODS_3 --store CA_1 --store CA_2 --store CA_3
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --category FOODS --department FOODS_1 --department FOODS_2 --department FOODS_3 --store CA_1 --store CA_2 --store CA_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```
