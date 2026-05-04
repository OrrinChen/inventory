# Decision-Focused Inventory Optimization: Real Evidence Selection Analysis

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Validation-to-Test Setup

This is a selection analysis over refreshed decision-evidence rows from the Phase 8 M5 scale-stability table. The current Phase 8 artifact does not contain a separate rolling validation/test split, so validation and test labels refer to the same refreshed decision-evidence surface. The oracle remains a retrospective upper bound and is not a deployable policy.

## Selection Regret

|   max_items |   lead_time_days | scenario               | validation_period                | test_period                           | oracle_label                          |   oracle_best_cost | selected_by_rmse_model                | selected_by_rmse_policy   |   selected_by_rmse_cost |   selected_by_pinball_cost |   selected_by_calibration_cost | selected_by_decision_model            | selected_by_decision_policy   |   selected_by_decision_cost |   regret_vs_oracle |   rmse_regret_vs_oracle |   regret_reduction_vs_rmse_selection |   policy_selection_stability |
|------------:|-----------------:|:-----------------------|:---------------------------------|:--------------------------------------|:--------------------------------------|-------------------:|:--------------------------------------|:--------------------------|------------------------:|---------------------------:|-------------------------------:|:--------------------------------------|:------------------------------|----------------------------:|-------------------:|------------------------:|-------------------------------------:|-----------------------------:|
|         100 |                1 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            5063.59 | moving_average_28                     | newsvendor                |                 6301.88 |                    6301.88 |                        6401.94 | moving_average_28                     | newsvendor                    |                     6301.88 |            1238.29 |               1238.29   |                               0      |                         0.75 |
|         100 |                1 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            6099.32 | moving_average_28_residual_calibrated | newsvendor                |                 7808.04 |                    8240    |                        7808.04 | moving_average_28_residual_calibrated | newsvendor                    |                     7808.04 |            1708.71 |               1708.71   |                               0      |                         1    |
|         100 |                1 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            8872.89 | moving_average_28                     | newsvendor                |                11648.3  |                   11648.3  |                       12737.2  | moving_average_28                     | newsvendor                    |                    11648.3  |            2775.4  |               2775.4    |                               0      |                         0.75 |
|         100 |                3 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            6623.67 | moving_average_28                     | service_level_90          |                 9359.25 |                    9359.25 |                        9446.66 | moving_average_28                     | service_level_90              |                     9359.25 |            2735.58 |               2735.58   |                               0      |                         0.75 |
|         100 |                3 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            5940.07 | moving_average_28_residual_calibrated | newsvendor                |                 8033.18 |                    8232.36 |                        8033.18 | moving_average_28_residual_calibrated | newsvendor                    |                     8033.18 |            2093.11 |               2093.11   |                               0      |                         1    |
|         100 |                3 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           15801.6  | moving_average_28_split_conformal     | newsvendor                |                15801.6  |                   25310.6  |                       16113.5  | moving_average_28_split_conformal     | newsvendor                    |                    15801.6  |               0    |                  0      |                               0      |                         1    |
|         100 |                7 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            8168    | moving_average_28                     | cvar_robust               |                 8219.9  |                    8219.9  |                        8221.58 | seasonal_naive_7_residual_calibrated  | newsvendor                    |                     8168    |               0    |                 51.8989 |                              51.8989 |                         0.25 |
|         100 |                7 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            6185.82 | moving_average_28_residual_calibrated | newsvendor                |                 8583.5  |                    8724.04 |                        8583.5  | moving_average_28_residual_calibrated | newsvendor                    |                     8583.5  |            2397.68 |               2397.68   |                               0      |                         1    |
|         100 |                7 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           21784    | moving_average_28_split_conformal     | newsvendor                |                33890.4  |                   35506.1  |                       34403    | seasonal_naive_7_split_conformal      | newsvendor                    |                    21784    |               0    |              12106.4    |                           12106.4    |                         1    |

## Interpretation

`selected_by_rmse_cost` shows the test-period cost incurred when selecting by forecast error alone. `selected_by_decision_cost` shows the test-period cost after selecting by downstream validation inventory cost. `regret_reduction_vs_rmse_selection` measures how much regret the decision-focused selector removes relative to RMSE-only selection.

## Known Limitations

- Oracle comparisons are retrospective upper bounds, not operational policies.
- Results depend on the supplied validation/test split and simulated cost scenario.
- Inventory costs remain simulated outcomes, not real Walmart replenishment logs.

## Reproducibility

```bash
python3 -m src.evaluation.decision_regret --from-scale-table reports/tables/m5_scale_stability.csv --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
```
