# Decision-Focused Inventory Optimization: Real Evidence Selection Analysis

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Validation-to-Test Setup

This is a selection analysis over refreshed decision-evidence rows from the Phase 8 M5 scale-stability table. The current Phase 8 artifact does not contain a separate rolling validation/test split, so validation and test labels refer to the same refreshed decision-evidence surface. The oracle remains a retrospective upper bound and is not a deployable policy.

## Selection Regret

|   max_items |   lead_time_days | scenario               | validation_period                | test_period                           | oracle_label                          |   oracle_best_cost | selected_by_rmse_model                | selected_by_rmse_policy   |   selected_by_rmse_cost |   selected_by_pinball_cost |   selected_by_calibration_cost | selected_by_decision_model            | selected_by_decision_policy   |   selected_by_decision_cost |   regret_vs_oracle |   rmse_regret_vs_oracle |   regret_reduction_vs_rmse_selection |   policy_selection_stability |
|------------:|-----------------:|:-----------------------|:---------------------------------|:--------------------------------------|:--------------------------------------|-------------------:|:--------------------------------------|:--------------------------|------------------------:|---------------------------:|-------------------------------:|:--------------------------------------|:------------------------------|----------------------------:|-------------------:|------------------------:|-------------------------------------:|-----------------------------:|
|         250 |                1 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            4404.83 | moving_average_28                     | newsvendor                |                 11471.1 |                    11471.1 |                         5327   | moving_average_28                     | newsvendor                    |                    11471.1  |            7066.28 |                 7066.28 |                                 0    |                         1    |
|         250 |                1 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            5465.5  | moving_average_28_residual_calibrated | newsvendor                |                 14064.1 |                    15080.8 |                        16050   | moving_average_28_residual_calibrated | newsvendor                    |                    14064.1  |            8598.64 |                 8598.64 |                                 0    |                         1    |
|         250 |                1 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            7827.73 | moving_average_28                     | newsvendor                |                 20521.2 |                    20521.2 |                        24314   | moving_average_28                     | newsvendor                    |                    20521.2  |           12693.4  |                12693.4  |                                 0    |                         0.75 |
|         250 |                3 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            6247.41 | moving_average_28                     | service_level_90          |                 16715.3 |                    16715.3 |                        17749.7 | moving_average_28                     | service_level_90              |                    16715.3  |           10467.9  |                10467.9  |                                 0    |                         0.75 |
|         250 |                3 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            5410.71 | moving_average_28_residual_calibrated | newsvendor                |                 14634.8 |                    15058.8 |                        17280   | moving_average_28_residual_calibrated | newsvendor                    |                    14634.8  |            9224.04 |                 9224.04 |                                 0    |                         1    |
|         250 |                3 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           16497    | moving_average_28_split_conformal     | newsvendor                |                 29630.8 |                    16857   |                        38200   | moving_average_28_split_conformal     | newsvendor                    |                    29630.8  |           13133.8  |                13133.8  |                                 0    |                         1    |
|         250 |                7 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            7913.26 | moving_average_28                     | service_level_90          |                 15192.1 |                    15192.1 |                        20810.3 | seasonal_naive_7                      | newsvendor                    |                     7913.26 |               0    |                 7278.84 |                              7278.84 |                         0.25 |
|         250 |                7 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            5974.29 | moving_average_28_residual_calibrated | newsvendor                |                 15527.4 |                    15799.6 |                        16430   | moving_average_28_residual_calibrated | newsvendor                    |                    15527.4  |            9553.11 |                 9553.11 |                                 0    |                         1    |
|         250 |                7 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           22212.1  | moving_average_28_split_conformal     | newsvendor                |                 23684.1 |                    44851.3 |                        58744   | seasonal_naive_7                      | newsvendor                    |                    52496.6  |           30284.5  |                 1471.96 |                            -28812.5  |                         1    |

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
