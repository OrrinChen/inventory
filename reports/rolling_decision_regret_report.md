# Decision-Focused Inventory Optimization: Rolling Validation/Test Decision Regret

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Data Source

Local ignored M5 CSVs with max_items=20. Selection uses the validation window and evaluation uses the later test window; inventory costs remain simulated scenario outcomes.

## Methodology Boundary

The existing same-surface decision regret report selects and evaluates candidates on one refreshed decision-evidence surface when an independent split is not available. This Phase 10B artifact is rolling validation/test decision regret: forecast-policy candidates are selected using validation-window rows and evaluated only on a later test window.

## Rolling Validation/Test Selection Regret

| rolling_window_id   |   max_items |   lead_time_days | scenario              | validation_window        | test_window              | selection_strategy                   | selected_forecast_model   | selected_uncertainty_source   | selected_policy   |   validation_rmse |   validation_pinball_loss |   validation_calibration_error |   validation_inventory_cost |   test_total_inventory_cost |   test_holding_cost |   test_stockout_cost |   test_fill_rate |   oracle_best_test_cost |   regret_vs_oracle |   regret_reduction_vs_rmse_selection |
|:--------------------|------------:|-----------------:|:----------------------|:-------------------------|:-------------------------|:-------------------------------------|:--------------------------|:------------------------------|:------------------|------------------:|--------------------------:|-------------------------------:|----------------------------:|----------------------------:|--------------------:|---------------------:|-----------------:|------------------------:|-------------------:|-------------------------------------:|
| w0                  |          20 |                1 | balanced              | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | oracle_best_test_cost                | moving_average_28         | heuristic_point_envelope      | newsvendor        |           3.21289 |                  0.795063 |                    0.000595238 |                     16868.3 |                     17604.3 |             15963.8 |              1640.42 |         0.854534 |                 17604.3 |             0      |                              51.2609 |
| w0                  |          20 |                1 | balanced              | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_pinball_loss               | moving_average_28         | heuristic_point_envelope      | service_level_90  |           3.21289 |                  0.795063 |                    0.000595238 |                     16831.2 |                     17655.5 |             16399.3 |              1256.24 |         0.888601 |                 17604.3 |            51.2609 |                               0      |
| w0                  |          20 |                1 | balanced              | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_quantile_calibration_error | moving_average_28         | heuristic_point_envelope      | service_level_90  |           3.21289 |                  0.795063 |                    0.000595238 |                     16831.2 |                     17655.5 |             16399.3 |              1256.24 |         0.888601 |                 17604.3 |            51.2609 |                               0      |
| w0                  |          20 |                1 | balanced              | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_rmse                       | moving_average_28         | heuristic_point_envelope      | service_level_90  |           3.21289 |                  0.795063 |                    0.000595238 |                     16831.2 |                     17655.5 |             16399.3 |              1256.24 |         0.888601 |                 17604.3 |            51.2609 |                               0      |
| w0                  |          20 |                1 | balanced              | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_validation_inventory_cost  | moving_average_28         | heuristic_point_envelope      | service_level_90  |           3.21289 |                  0.795063 |                    0.000595238 |                     16831.2 |                     17655.5 |             16399.3 |              1256.24 |         0.888601 |                 17604.3 |            51.2609 |                               0      |
| w0                  |          20 |                1 | high_stockout_penalty | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | oracle_best_test_cost                | moving_average_28         | heuristic_point_envelope      | newsvendor        |           3.21289 |                  0.795063 |                    0.000595238 |                     20240.1 |                     20131   |             16793.4 |              3337.59 |         0.911211 |                 20131   |             0      |                               0      |
| w0                  |          20 |                1 | high_stockout_penalty | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_pinball_loss               | moving_average_28         | heuristic_point_envelope      | newsvendor        |           3.21289 |                  0.795063 |                    0.000595238 |                     20240.1 |                     20131   |             16793.4 |              3337.59 |         0.911211 |                 20131   |             0      |                               0      |
| w0                  |          20 |                1 | high_stockout_penalty | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_quantile_calibration_error | moving_average_28         | heuristic_point_envelope      | newsvendor        |           3.21289 |                  0.795063 |                    0.000595238 |                     20240.1 |                     20131   |             16793.4 |              3337.59 |         0.911211 |                 20131   |             0      |                               0      |
| w0                  |          20 |                1 | high_stockout_penalty | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_rmse                       | moving_average_28         | heuristic_point_envelope      | newsvendor        |           3.21289 |                  0.795063 |                    0.000595238 |                     20240.1 |                     20131   |             16793.4 |              3337.59 |         0.911211 |                 20131   |             0      |                               0      |
| w0                  |          20 |                1 | high_stockout_penalty | 2016-02-29 to 2016-03-27 | 2016-03-28 to 2016-04-24 | select_by_validation_inventory_cost  | moving_average_28         | heuristic_point_envelope      | newsvendor        |           3.21289 |                  0.795063 |                    0.000595238 |                     20240.1 |                     20131   |             16793.4 |              3337.59 |         0.911211 |                 20131   |             0      |                               0      |

## Interpretation

`select_by_rmse`, `select_by_pinball_loss`, `select_by_quantile_calibration_error`, and `select_by_validation_inventory_cost` are validation-only selectors. `oracle_best_test_cost` is a retrospective test-window benchmark used only to compute regret; it is not a deployable selection strategy.

## Known Limitations

- The synthetic `--demo` path exists so CI does not require raw M5 CSVs.
- Local real-M5 execution still uses simulated lead time and cost assumptions, not true Walmart replenishment logs.
- The oracle uses test outcomes only as a benchmark comparison, not for selection.

## Reproducibility

```bash
python3 -m src.evaluation.rolling_decision_regret --real-m5 --max-items 20 --lead-time-days 1 --report-output reports/rolling_decision_regret_report.md --table-output reports/tables/rolling_decision_regret.csv
```
