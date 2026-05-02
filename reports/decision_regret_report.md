# Decision-Focused Inventory Optimization: Decision Regret Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Validation-to-Test Setup

Forecast-policy pairs are selected using validation-period metrics, then evaluated on a held-out test period. The oracle row is a retrospective upper bound computed from test outcomes and is not a deployable selection strategy.

## Selection Regret

| scenario      | validation_period           | test_period           | oracle_label                          |   oracle_best_cost | selected_by_rmse_model   | selected_by_rmse_policy   |   selected_by_rmse_cost |   selected_by_pinball_cost |   selected_by_calibration_cost | selected_by_decision_model   | selected_by_decision_policy   |   selected_by_decision_cost |   regret_vs_oracle |   rmse_regret_vs_oracle |   regret_reduction_vs_rmse_selection |   policy_selection_stability |
|:--------------|:----------------------------|:----------------------|:--------------------------------------|-------------------:|:-------------------------|:--------------------------|------------------------:|---------------------------:|-------------------------------:|:-----------------------------|:------------------------------|----------------------------:|-------------------:|------------------------:|-------------------------------------:|-----------------------------:|
| balanced      | synthetic_validation_window | synthetic_test_window | retrospective_test_oracle_upper_bound |                 32 | lowest_rmse              | point_safety_stock        |                      32 |                         44 |                             44 | lowest_rmse                  | point_safety_stock            |                          32 |                  0 |                       0 |                                    0 |                         0.5  |
| high_stockout | synthetic_validation_window | synthetic_test_window | retrospective_test_oracle_upper_bound |                 70 | lowest_rmse              | point_safety_stock        |                     130 |                         70 |                             70 | calibrated_quantile          | newsvendor                    |                          70 |                  0 |                      60 |                                   60 |                         0.75 |

## Interpretation

`selected_by_rmse_cost` shows the test-period cost incurred when selecting by forecast error alone. `selected_by_decision_cost` shows the test-period cost after selecting by downstream validation inventory cost. `regret_reduction_vs_rmse_selection` measures how much regret the decision-focused selector removes relative to RMSE-only selection.

## Known Limitations

- Oracle comparisons are retrospective upper bounds, not operational policies.
- Results depend on the supplied validation/test split and simulated cost scenario.
- Inventory costs remain simulated outcomes, not real Walmart replenishment logs.

## Reproducibility

```bash
python3 -m src.evaluation.decision_regret --demo --report-output reports/decision_regret_report.md --table-output reports/tables/selection_regret.csv
```
