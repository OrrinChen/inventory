# Decision-Focused Inventory Optimization: Constrained Replenishment Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Shared Constraints

This report extends independent SKU policies into a constrained replenishment decision under shared budget and capacity limits. The same forecast/quantile schema used by the inventory policies feeds the allocation candidates.

## Allocation Comparison

| method                    |   allocated_units |   budget_utilization |   capacity_utilization |   order_capacity_utilization |   constrained_total_cost |   stockout_cost |   holding_cost |   service_level_violation_rate |   regret_vs_unconstrained_oracle |   cost_saving_vs_greedy |
|:--------------------------|------------------:|---------------------:|-----------------------:|-----------------------------:|-------------------------:|----------------:|---------------:|-------------------------------:|---------------------------------:|------------------------:|
| constrained_greedy        |                 9 |              1       |                1       |                      1       |                      280 |             280 |              0 |                       0.666667 |                              280 |                       0 |
| constrained_optimization  |                 9 |              1       |                1       |                      1       |                       80 |              80 |              0 |                       0.333333 |                               80 |                     200 |
| independent_newsvendor    |                17 |              1.88889 |                1.88889 |                      1.88889 |                        0 |               0 |              0 |                       0        |                                0 |                     280 |
| independent_service_level |                17 |              1.88889 |                1.88889 |                      1.88889 |                        0 |               0 |              0 |                       0        |                                0 |                     280 |

## Interpretation

The constrained optimizer prioritizes units with the largest marginal shortage-cost reduction. This shows how uncertainty-aware forecasts change allocation when resources are scarce: high-priority or calibrated-demand SKUs can receive units before lower-impact independent orders.

## Known Limitations

- The optimization is a transparent greedy marginal-benefit allocator, not a full MILP.
- Costs remain simulated scenario outcomes, not true Walmart replenishment costs.
- The committed report is a synthetic no-data artifact.

## Reproducibility

```bash
python3 -m src.optimization.replenishment_optimizer --demo --report-output reports/constrained_replenishment_report.md --table-output reports/tables/constrained_replenishment.csv
```
