# Decision-Focused Inventory Optimization: Real Evidence Selection Analysis

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Validation-to-Test Setup

This is a selection analysis over refreshed decision-evidence rows from the Phase 8 M5 scale-stability table. The current Phase 8 artifact does not contain a separate rolling validation/test split, so validation and test labels refer to the same refreshed decision-evidence surface. The oracle remains a retrospective upper bound and is not a deployable policy.

## Selection Regret

|   max_items |   lead_time_days | scenario               | validation_period                | test_period                           | oracle_label                          |   oracle_best_cost | selected_by_rmse_model                | selected_by_rmse_policy   |   selected_by_rmse_cost |   selected_by_pinball_cost |   selected_by_calibration_cost | selected_by_decision_model            | selected_by_decision_policy   |   selected_by_decision_cost |   regret_vs_oracle |   rmse_regret_vs_oracle |   regret_reduction_vs_rmse_selection |   policy_selection_stability |
|------------:|-----------------:|:-----------------------|:---------------------------------|:--------------------------------------|:--------------------------------------|-------------------:|:--------------------------------------|:--------------------------|------------------------:|---------------------------:|-------------------------------:|:--------------------------------------|:------------------------------|----------------------------:|-------------------:|------------------------:|-------------------------------------:|-----------------------------:|
|          20 |                1 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            5342.14 | moving_average_28                     | newsvendor                |                 5342.14 |                    5342.14 |                        5430.18 | moving_average_28                     | newsvendor                    |                     5342.14 |                  0 |                    0    |                                 0    |                         0.75 |
|          20 |                1 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            6765.79 | moving_average_28_residual_calibrated | newsvendor                |                 6765.79 |                    7210.5  |                        6765.79 | moving_average_28_residual_calibrated | newsvendor                    |                     6765.79 |                  0 |                    0    |                                 0    |                         1    |
|          20 |                1 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            9659.14 | moving_average_28                     | newsvendor                |                 9659.14 |                    9659.14 |                       10596.4  | moving_average_28                     | newsvendor                    |                     9659.14 |                  0 |                    0    |                                 0    |                         0.75 |
|          20 |                3 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            8072.3  | moving_average_28                     | service_level_90          |                 8072.3  |                    8072.3  |                        8155.1  | moving_average_28                     | service_level_90              |                     8072.3  |                  0 |                    0    |                                 0    |                         0.75 |
|          20 |                3 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            6983.82 | moving_average_28_residual_calibrated | newsvendor                |                 6983.82 |                    7171.46 |                        6983.82 | moving_average_28_residual_calibrated | newsvendor                    |                     6983.82 |                  0 |                    0    |                                 0    |                         1    |
|          20 |                3 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           19977.9  | moving_average_28_residual_calibrated | newsvendor                |                21657.4  |                   21910.2  |                       21657.4  | seasonal_naive_7                      | newsvendor                    |                    19977.9  |                  0 |                 1679.48 |                              1679.48 |                         1    |
|          20 |                7 | balanced               | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            9827.9  | moving_average_28                     | service_level_90          |                10179.1  |                   10179.1  |                       10198.4  | seasonal_naive_7                      | newsvendor                    |                     9827.9  |                  0 |                  351.15 |                               351.15 |                         0.25 |
|          20 |                7 | high_overstock_penalty | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |            7513.39 | moving_average_28_residual_calibrated | newsvendor                |                 7513.39 |                    7640.79 |                        7513.39 | moving_average_28_residual_calibrated | newsvendor                    |                     7513.39 |                  0 |                    0    |                                 0    |                         1    |
|          20 |                7 | high_stockout_penalty  | refreshed_decision_evidence_rows | same_refreshed_decision_evidence_rows | retrospective_test_oracle_upper_bound |           27053.9  | moving_average_28_split_conformal     | newsvendor                |                29692.1  |                   31083.5  |                       30070.8  | seasonal_naive_7                      | newsvendor                    |                    27053.9  |                  0 |                 2638.19 |                              2638.19 |                         1    |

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
