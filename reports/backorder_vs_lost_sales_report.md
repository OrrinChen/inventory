# Decision-Focused Inventory Optimization: Backorder vs Lost-Sales Report

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Fulfillment Modes

This report runs the same forecast-policy pairs under `lost_sales` and `backorder` assumptions. Lost sales treat unmet demand as gone; backorders carry unmet demand into future periods and charge delay or service-contract penalties until backlog is cleared.

## Mode Comparison

|   periods |   total_demand |   fulfilled_demand |   lost_sales |   fill_rate |   service_level |   holding_cost |   stockout_cost |   ordering_cost |   total_cost |   tail_shortage_risk | policy   | fulfillment_mode   |   backlog_units |   backlog_clearance_rate |   average_delay_days |   on_time_fill_rate |   eventual_fill_rate |   backorder_cost |   delay_cost |   total_cost_rank |
|----------:|---------------:|-------------------:|-------------:|------------:|----------------:|---------------:|----------------:|----------------:|-------------:|---------------------:|:---------|:-------------------|----------------:|-------------------------:|---------------------:|--------------------:|---------------------:|-----------------:|-------------:|------------------:|
|         4 |              5 |                  5 |            0 |           0 |            0.75 |              0 |               0 |               0 |           10 |                    0 | reactive | backorder          |               0 |                        1 |                    1 |                   0 |                    1 |                5 |            5 |                 1 |
|         4 |              5 |                  5 |            0 |           1 |            1    |             25 |               0 |               0 |           25 |                    0 | buffered | backorder          |               0 |                        1 |                    0 |                   1 |                    1 |                0 |            0 |                 2 |
|         4 |              5 |                  5 |            0 |           1 |            1    |             25 |               0 |               0 |           25 |                    0 | buffered | lost_sales         |               0 |                        1 |                    0 |                   1 |                    1 |                0 |            0 |                 1 |
|         4 |              5 |                  0 |            5 |           0 |            0.75 |              0 |              50 |               0 |           50 |                    0 | reactive | lost_sales         |               0 |                        1 |                    0 |                   0 |                    0 |                0 |            0 |                 2 |

## Interpretation

Policy rankings can change across fulfillment modes because a buffer that avoids lost sales may be too expensive when delayed fulfillment is allowed. The same forecast can therefore lead to different optimal policies depending on whether unmet demand is lost or backordered.

## Known Limitations

- Costs remain simulated scenario outcomes, not true Walmart replenishment costs.
- Backorders are tracked with FIFO delayed fulfillment, not customer-level order records.
- The committed report is a synthetic no-data artifact.

## Reproducibility

```bash
python3 -m src.inventory.backorder_simulator --demo --report-output reports/backorder_vs_lost_sales_report.md --table-output reports/tables/backorder_vs_lost_sales.csv
```
