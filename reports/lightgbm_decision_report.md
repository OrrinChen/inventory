# Decision-Focused Inventory Optimization: LightGBM Decision Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Scope

This Phase 9 report adds LightGBM point and quantile baselines. It is not an M5 leaderboard exercise; the question is whether stronger forecasts still need decision-aware uncertainty evaluation.

This artifact was regenerated on local ignored M5 CSVs with native LightGBM. It uses max_items=20, lead_time_days=3, forecast_cutoff=2016-03-27, and scenario names=['balanced', 'high_stockout_penalty', 'high_overstock_penalty'].

## Feature Availability Assumptions

- Demand-derived features use only observations at or before the forecast origin.
- Target labels in training are observed no later than the cutoff date.
- Future prices and unknown future events are not used in this LightGBM baseline.
- Calendar features are limited to known date fields such as day of week and month.

## Forecast Metrics

| model                              | forecast_uncertainty_source   |    rmse |     wape |   coverage_q_0.80 |   calibration_error_q_0.80 |   pinball_loss_q_0.80 |   rmse_rank |
|:-----------------------------------|:------------------------------|--------:|---------:|------------------:|---------------------------:|----------------------:|------------:|
| lightgbm_point                     | lightgbm_point                | 2.81156 | 0.743242 |          0.827976 |                  0.0279762 |              0.69827  |           1 |
| lightgbm_point_residual_calibrated | residual_calibrated_quantile  | 2.81156 | 0.743242 |          0.826786 |                  0.0267857 |              0.742403 |           1 |
| lightgbm_point_split_conformal     | split_conformal_interval      | 2.81156 | 0.743242 |          0.900595 |                  0.100595  |              0.822036 |           1 |
| lightgbm_quantile                  | lightgbm_quantile             | 2.88949 | 0.692234 |          0.831548 |                  0.0315476 |              0.650524 |           2 |
| moving_average_28                  | heuristic_point_envelope      | 3.02159 | 0.763672 |          0.830357 |                  0.0303571 |              0.710003 |           3 |
| naive                              | heuristic_point_envelope      | 4.03873 | 0.986699 |          0.750595 |                  0.0494048 |              0.954611 |           4 |
| seasonal_naive_7                   | heuristic_point_envelope      | 4.38416 | 0.971801 |          0.741071 |                  0.0589286 |              0.891739 |           5 |

## RMSE Rank vs Inventory Cost Rank

| scenario   | policy             | model                              | forecast_uncertainty_source   |   rmse_rank |   inventory_cost_rank |   rank_gap |   total_cost |   stockout_cost |   holding_cost |   fill_rate |
|:-----------|:-------------------|:-----------------------------------|:------------------------------|------------:|----------------------:|-----------:|-------------:|----------------:|---------------:|------------:|
| balanced   | cvar_robust        | lightgbm_quantile                  | lightgbm_quantile             |           2 |                     1 |         -1 |      7720.87 |         5701.52 |        2019.36 |    0.494412 |
| balanced   | cvar_robust        | moving_average_28                  | heuristic_point_envelope      |           3 |                     2 |         -1 |      8105.36 |         6530.07 |        1575.29 |    0.420939 |
| balanced   | cvar_robust        | lightgbm_point                     | lightgbm_point                |           1 |                     3 |          2 |      8181.42 |         6554.46 |        1626.96 |    0.418776 |
| balanced   | cvar_robust        | naive                              | heuristic_point_envelope      |           4 |                     4 |          0 |      8292.29 |         6394.76 |        1897.53 |    0.432938 |
| balanced   | cvar_robust        | lightgbm_point_residual_calibrated | residual_calibrated_quantile  |           1 |                     5 |          4 |      8801.57 |         6148.06 |        2653.5  |    0.454814 |
| balanced   | cvar_robust        | seasonal_naive_7                   | heuristic_point_envelope      |           5 |                     6 |          1 |      9005.03 |         5036.75 |        3968.28 |    0.553361 |
| balanced   | cvar_robust        | lightgbm_point_split_conformal     | split_conformal_interval      |           1 |                     7 |          6 |      9573.29 |         5355.23 |        4218.06 |    0.525119 |
| balanced   | newsvendor         | lightgbm_quantile                  | lightgbm_quantile             |           2 |                     1 |         -1 |      7846.13 |         6629.72 |        1216.4  |    0.412102 |
| balanced   | newsvendor         | moving_average_28                  | heuristic_point_envelope      |           3 |                     2 |         -1 |      8214.91 |         6931.28 |        1283.63 |    0.385361 |
| balanced   | newsvendor         | lightgbm_point                     | lightgbm_point                |           1 |                     3 |          2 |      8291.48 |         6953.99 |        1337.49 |    0.383348 |
| balanced   | newsvendor         | naive                              | heuristic_point_envelope      |           4 |                     4 |          0 |      8295.81 |         6752.69 |        1543.12 |    0.401198 |
| balanced   | newsvendor         | lightgbm_point_residual_calibrated | residual_calibrated_quantile  |           1 |                     5 |          4 |      8549.52 |         7182.52 |        1367    |    0.363082 |
| balanced   | newsvendor         | lightgbm_point_split_conformal     | split_conformal_interval      |           1 |                     6 |          5 |      8685.04 |         6371.45 |        2313.59 |    0.435005 |
| balanced   | newsvendor         | seasonal_naive_7                   | heuristic_point_envelope      |           5 |                     7 |          2 |      8845.38 |         5391.32 |        3454.06 |    0.521919 |
| balanced   | point_safety_stock | moving_average_28                  | heuristic_point_envelope      |           3 |                     1 |         -2 |      8155.1  |         6724.63 |        1430.48 |    0.403687 |
| balanced   | point_safety_stock | lightgbm_point                     | lightgbm_point                |           1 |                     2 |          1 |      8228.52 |         6746.74 |        1481.78 |    0.401726 |
| balanced   | point_safety_stock | lightgbm_point_residual_calibrated | residual_calibrated_quantile  |           1 |                     2 |          1 |      8228.52 |         6746.74 |        1481.78 |    0.401726 |
| balanced   | point_safety_stock | lightgbm_point_split_conformal     | split_conformal_interval      |           1 |                     2 |          1 |      8228.52 |         6746.74 |        1481.78 |    0.401726 |
| balanced   | point_safety_stock | naive                              | heuristic_point_envelope      |           4 |                     3 |         -1 |      8270.16 |         6557.99 |        1712.17 |    0.418463 |
| balanced   | point_safety_stock | lightgbm_quantile                  | lightgbm_quantile             |           2 |                     4 |          2 |      8471.23 |         7440.3  |        1030.92 |    0.340223 |

## Interpretation

LightGBM rows are evaluated through the same lost-sales simulator, cost scenarios, and policies as the simpler baselines. The report should be read as a decision-cost comparison, not as proof of true Walmart inventory costs.

## Known Limitations

- This report was regenerated on local ignored M5 CSVs; it is not a synthetic demo artifact.
- LightGBM hyperparameters are conservative defaults, not leaderboard tuning.
- Inventory costs remain simulated scenario outcomes.
