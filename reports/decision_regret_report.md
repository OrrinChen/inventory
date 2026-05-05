# Decision-Focused Inventory Optimization: Real Evidence Selection Analysis

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Validation-to-Test Setup

This is a selection analysis over refreshed decision-evidence rows from the Phase 8 M5 scale-stability table. The current Phase 8 artifact does not contain a separate rolling validation/test split, so validation and test labels refer to the same refreshed decision-evidence surface. The oracle remains a retrospective upper bound and is not a deployable policy.

## Selection Regret

|   max_items |   lead_time_days | scenario               | validation_period                | test_period                           | oracle_label                          |   oracle_best_cost | selected_by_rmse_model                | selected_by_rmse_policy   |   selected_by_rmse_cost |   selected_by_pinball_cost |   selected_by_calibration_cost | selected_by_decision_model            | selected_by_decision_policy   |   selected_by_decision_cost |   regret_vs_oracle |   rmse_regret_vs_oracle |   regret_reduction_vs_rmse_selection |   policy_selection_stability |
|------------:|-----------------:|:-----------------------|:---------------------------------|:--------------------------------------|:--------------------------------------|-------------------:|:--------------------------------------|:--------------------------|------------------------:|---------------------------:|-------------------------------:|:--------------------------------------|:------------------------------|----------------------------:|-------------------:|------------------------:|-------------------------------------:|-----------------------------:|
|         500 |                1 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            8010.71 | moving_average_28_residual_calibrated | newsvendor                |                 11536.4 |                    11471.1 |                        10862   | moving_average_28_residual_calibrated | newsvendor                    |                     11536.4 |            3525.64 |                 3525.64 |                                  0   |                         1    |
|         500 |                1 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            9079.96 | moving_average_28_residual_calibrated | newsvendor                |                 14064.1 |                    15080.8 |                        16264   | moving_average_28_residual_calibrated | newsvendor                    |                     14064.1 |            4984.18 |                 4984.18 |                                  0   |                         1    |
|         500 |                1 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           13876.4  | moving_average_28                     | newsvendor                |                 20521.2 |                    20521.2 |                        26495   | moving_average_28                     | newsvendor                    |                     20521.2 |            6644.77 |                 6644.77 |                                  0   |                         0.75 |
|         500 |                3 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           11294.1  | moving_average_28                     | service_level_90          |                 16715.3 |                    16715.3 |                        12199   | moving_average_28                     | service_level_90              |                     16715.3 |            5421.25 |                 5421.25 |                                  0   |                         0.75 |
|         500 |                3 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            9721.71 | moving_average_28_residual_calibrated | newsvendor                |                 14634.8 |                    15058.8 |                        12734   | moving_average_28_residual_calibrated | newsvendor                    |                     14634.8 |            4913.04 |                 4913.04 |                                  0   |                         1    |
|         500 |                3 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           27017.8  | moving_average_28_split_conformal     | newsvendor                |                 29630.8 |                    32439.5 |                        41668   | moving_average_28_split_conformal     | newsvendor                    |                     29630.8 |            2612.93 |                 2612.93 |                                  0   |                         1    |
|         500 |                7 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           13700.9  | moving_average_28                     | service_level_90          |                 15192.1 |                    15192.1 |                        19461.3 | seasonal_naive_7                      | newsvendor                    |                     13700.9 |               0    |                 1491.2  |                               1491.2 |                         0.25 |
|         500 |                7 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           10191    | moving_average_28_residual_calibrated | newsvendor                |                 15527.4 |                    15799.6 |                        11589   | moving_average_28_residual_calibrated | newsvendor                    |                     15527.4 |            5336.39 |                 5336.39 |                                  0   |                         1    |
|         500 |                7 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           36238    | moving_average_28_split_conformal     | newsvendor                |                 62752.2 |                    44851.3 |                        55726   | seasonal_naive_7_split_conformal      | newsvendor                    |                     39211   |            2973    |                26514.2  |                              23541.2 |                         1    |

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
