# Decision-Focused Inventory Optimization: LightGBM Decision Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Scope

This Phase 9 report adds LightGBM point and quantile baselines. It is not an M5 leaderboard exercise; the question is whether stronger forecasts still need decision-aware uncertainty evaluation.

This artifact was generated with an injected estimator for structural smoke validation; regenerate it with native LightGBM after the optional LightGBM/OpenMP runtime is available.

## Feature Availability Assumptions

- Demand-derived features use only observations at or before the forecast origin.
- Target labels in training are observed no later than the cutoff date.
- Future prices and unknown future events are not used in this LightGBM baseline.
- Calendar features are limited to known date fields such as day of week and month.

## Forecast Metrics

| model                              | forecast_uncertainty_source   |    rmse |     wape |   coverage_q_0.80 |   calibration_error_q_0.80 |   pinball_loss_q_0.80 |   rmse_rank |
|:-----------------------------------|:------------------------------|--------:|---------:|------------------:|---------------------------:|----------------------:|------------:|
| lightgbm_point                     | lightgbm_point                | 6.83315 | 0.240281 |          0.285714 |                   0.514286 |               2.51978 |           5 |
| lightgbm_point_residual_calibrated | residual_calibrated_quantile  | 6.83315 | 0.240281 |          0.285714 |                   0.514286 |               2.52766 |           5 |
| lightgbm_point_split_conformal     | split_conformal_interval      | 6.83315 | 0.240281 |          0.285714 |                   0.514286 |               2.52766 |           5 |
| lightgbm_quantile                  | lightgbm_quantile             | 6.40983 | 0.219766 |          0        |                   0.8      |               4.0448  |           3 |
| moving_average_7                   | heuristic_point_envelope      | 6.09027 | 0.203818 |          0.285714 |                   0.514286 |               2.0188  |           1 |
| naive                              | heuristic_point_envelope      | 6.52906 | 0.220399 |          0.285714 |                   0.514286 |               2.32475 |           4 |
| seasonal_naive_7                   | heuristic_point_envelope      | 6.24408 | 0.198124 |          0.571429 |                   0.228571 |               2.2423  |           2 |

## RMSE Rank vs Inventory Cost Rank

| scenario   | policy             | model                              | forecast_uncertainty_source   |   rmse_rank |   inventory_cost_rank |   rank_gap |   total_cost |   stockout_cost |   holding_cost |   fill_rate |
|:-----------|:-------------------|:-----------------------------------|:------------------------------|------------:|----------------------:|-----------:|-------------:|----------------:|---------------:|------------:|
| balanced   | cvar_robust        | moving_average_7                   | heuristic_point_envelope      |           1 |                     1 |          0 |      66.7758 |         59.6638 |        7.11208 |    0.883424 |
| balanced   | cvar_robust        | naive                              | heuristic_point_envelope      |           4 |                     2 |         -2 |      70.4605 |         65.1908 |        5.26974 |    0.872625 |
| balanced   | cvar_robust        | lightgbm_point                     | lightgbm_point                |           5 |                     3 |         -2 |      73.6342 |         69.7869 |        3.84735 |    0.863644 |
| balanced   | cvar_robust        | seasonal_naive_7                   | heuristic_point_envelope      |           2 |                     4 |          2 |      78.8031 |         67.2298 |       11.5733  |    0.868641 |
| balanced   | cvar_robust        | lightgbm_point_residual_calibrated | residual_calibrated_quantile  |           5 |                     5 |          0 |      87.1834 |         84.2608 |        2.92261 |    0.835364 |
| balanced   | cvar_robust        | lightgbm_point_split_conformal     | split_conformal_interval      |           5 |                     5 |          0 |      87.1834 |         84.2608 |        2.92261 |    0.835364 |
| balanced   | cvar_robust        | lightgbm_quantile                  | lightgbm_quantile             |           3 |                     6 |          3 |     132.097  |        132.097  |        0       |    0.741897 |
| balanced   | newsvendor         | moving_average_7                   | heuristic_point_envelope      |           1 |                     1 |          0 |      78.5119 |         74.6484 |        3.86344 |    0.854145 |
| balanced   | newsvendor         | seasonal_naive_7                   | heuristic_point_envelope      |           2 |                     2 |          0 |      86.6771 |         79.3577 |        7.31943 |    0.844944 |
| balanced   | newsvendor         | naive                              | heuristic_point_envelope      |           4 |                     3 |         -1 |      86.8404 |         83.5719 |        3.26854 |    0.83671  |
| balanced   | newsvendor         | lightgbm_point                     | lightgbm_point                |           5 |                     4 |         -1 |      92.4179 |         89.9006 |        2.51728 |    0.824344 |
| balanced   | newsvendor         | lightgbm_point_residual_calibrated | residual_calibrated_quantile  |           5 |                     5 |          0 |      92.6084 |         90.0733 |        2.53511 |    0.824007 |
| balanced   | newsvendor         | lightgbm_point_split_conformal     | split_conformal_interval      |           5 |                     5 |          0 |      92.6084 |         90.0733 |        2.53511 |    0.824007 |
| balanced   | newsvendor         | lightgbm_quantile                  | lightgbm_quantile             |           3 |                     6 |          3 |     133.222  |        133.222  |        0       |    0.739699 |
| balanced   | point_safety_stock | moving_average_7                   | heuristic_point_envelope      |           1 |                     1 |          0 |      70.8185 |         65.7277 |        5.09076 |    0.871575 |
| balanced   | point_safety_stock | lightgbm_quantile                  | lightgbm_quantile             |           3 |                     2 |         -1 |      75.0403 |         71.2872 |        3.7531  |    0.860713 |
| balanced   | point_safety_stock | naive                              | heuristic_point_envelope      |           4 |                     3 |         -1 |      77.1754 |         73.2165 |        3.9589  |    0.856943 |
| balanced   | point_safety_stock | seasonal_naive_7                   | heuristic_point_envelope      |           2 |                     4 |          2 |      82.6645 |         73.1773 |        9.48719 |    0.85702  |
| balanced   | point_safety_stock | lightgbm_point                     | lightgbm_point                |           5 |                     5 |          0 |      82.8457 |         79.6506 |        3.19508 |    0.844372 |
| balanced   | point_safety_stock | lightgbm_point_residual_calibrated | residual_calibrated_quantile  |           5 |                     5 |          0 |      82.8457 |         79.6506 |        3.19508 |    0.844372 |

## Interpretation

LightGBM rows are evaluated through the same lost-sales simulator, cost scenarios, and policies as the simpler baselines. The report should be read as a decision-cost comparison, not as proof of true Walmart inventory costs.

## Known Limitations

- This demo report uses synthetic demand unless regenerated on local M5 CSVs.
- LightGBM hyperparameters are conservative defaults, not leaderboard tuning.
- Inventory costs remain simulated scenario outcomes.
