# Online Rolling-Horizon Inventory Deployment Simulation

## Problem Framing

The core thesis remains `forecast accuracy != decision quality`.

## Deployment Simulation

This extension simulates an online daily loop: observe demand through the current review date, refresh a moving-average forecast, place an order, wait through lead-time arrivals, and evaluate downstream inventory cost.

## Rolling-Horizon Summary

|   periods |   total_demand |   fulfilled_demand |   lost_sales |   fill_rate |   service_level |   holding_cost |   stockout_cost |   ordering_cost |   total_cost |   tail_shortage_risk | policy               | forecast_model         |   lead_time_days |   forecast_horizon_days |   forecast_replans | evaluation_start   | evaluation_end   |
|----------:|---------------:|-------------------:|-------------:|------------:|----------------:|---------------:|----------------:|----------------:|-------------:|---------------------:|:---------------------|:-----------------------|-----------------:|------------------------:|-------------------:|:-------------------|:-----------------|
|         8 |             94 |                 77 |           17 |    0.819149 |            0.75 |           80.5 |              85 |               2 |        167.5 |                    0 | daily_ma_order_up_to | rolling_moving_average |                2 |                       4 |                  8 | 2020-01-08         | 2020-01-15       |

## Daily Trace

| id       | policy               | date                | forecast_model         | forecast_origin_date   | forecast_history_end_date   |   forecast_horizon_days |   moving_average_window_days |   lead_time_days |   rolling_forecast_value |   starting_on_hand |   incoming_order_units |   on_hand_available |   demand |   fulfilled_demand |   lost_sales |   ending_on_hand |   order_quantity |   target_inventory_position |   safety_stock_units |   selected_quantile |   tail_shortage_risk | order_arrival_date   |   pipeline_units_after_order |   inventory_position_after_order |   holding_cost |   stockout_cost |   ordering_cost |   total_cost |   fill_rate_day |
|:---------|:---------------------|:--------------------|:-----------------------|:-----------------------|:----------------------------|------------------------:|-----------------------------:|-----------------:|-------------------------:|-------------------:|-----------------------:|--------------------:|---------:|-------------------:|-------------:|-----------------:|-----------------:|----------------------------:|---------------------:|--------------------:|---------------------:|:---------------------|-----------------------------:|---------------------------------:|---------------:|----------------:|----------------:|-------------:|----------------:|
| demo_sku | daily_ma_order_up_to | 2020-01-08 00:00:00 | rolling_moving_average | 2020-01-08 00:00:00    | 2020-01-08 00:00:00         |                       4 |                            4 |                2 |                     9.75 |               8    |                   0    |                8    |       13 |                  8 |            5 |             0    |            31.25 |                       31.25 |                    2 |                 nan |                    0 | 2020-01-10 00:00:00  |                        31.25 |                            31.25 |           0    |              25 |            0.25 |        25.25 |        0.615385 |
| demo_sku | daily_ma_order_up_to | 2020-01-09 00:00:00 | rolling_moving_average | 2020-01-09 00:00:00    | 2020-01-09 00:00:00         |                       4 |                            4 |                2 |                    11    |               0    |                   0    |                0    |       12 |                  0 |           12 |             0    |             3.75 |                       35    |                    2 |                 nan |                    0 | 2020-01-11 00:00:00  |                        35    |                            35    |           0    |              60 |            0.25 |        60.25 |        0        |
| demo_sku | daily_ma_order_up_to | 2020-01-10 00:00:00 | rolling_moving_average | 2020-01-10 00:00:00    | 2020-01-10 00:00:00         |                       4 |                            4 |                2 |                    11.5  |               0    |                  31.25 |               31.25 |       11 |                 11 |            0 |            20.25 |            12.5  |                       36.5  |                    2 |                 nan |                    0 | 2020-01-12 00:00:00  |                        16.25 |                            36.5  |          20.25 |               0 |            0.25 |        20.5  |        1        |
| demo_sku | daily_ma_order_up_to | 2020-01-11 00:00:00 | rolling_moving_average | 2020-01-11 00:00:00    | 2020-01-11 00:00:00         |                       4 |                            4 |                2 |                    11.25 |              20.25 |                   3.75 |               24    |        9 |                  9 |            0 |            15    |             8.25 |                       35.75 |                    2 |                 nan |                    0 | 2020-01-13 00:00:00  |                        20.75 |                            35.75 |          15    |               0 |            0.25 |        15.25 |        1        |
| demo_sku | daily_ma_order_up_to | 2020-01-12 00:00:00 | rolling_moving_average | 2020-01-12 00:00:00    | 2020-01-12 00:00:00         |                       4 |                            4 |                2 |                    10.5  |              15    |                  12.5  |               27.5  |       10 |                 10 |            0 |            17.5  |             7.75 |                       33.5  |                    2 |                 nan |                    0 | 2020-01-14 00:00:00  |                        16    |                            33.5  |          17.5  |               0 |            0.25 |        17.75 |        1        |
| demo_sku | daily_ma_order_up_to | 2020-01-13 00:00:00 | rolling_moving_average | 2020-01-13 00:00:00    | 2020-01-13 00:00:00         |                       4 |                            4 |                2 |                    10.5  |              17.5  |                   8.25 |               25.75 |       12 |                 12 |            0 |            13.75 |            12    |                       33.5  |                    2 |                 nan |                    0 | 2020-01-15 00:00:00  |                        19.75 |                            33.5  |          13.75 |               0 |            0.25 |        14    |        1        |
| demo_sku | daily_ma_order_up_to | 2020-01-14 00:00:00 | rolling_moving_average | 2020-01-14 00:00:00    | 2020-01-14 00:00:00         |                       4 |                            4 |                2 |                    11.25 |              13.75 |                   7.75 |               21.5  |       14 |                 14 |            0 |             7.5  |            16.25 |                       35.75 |                    2 |                 nan |                    0 | 2020-01-16 00:00:00  |                        28.25 |                            35.75 |           7.5  |               0 |            0.25 |         7.75 |        1        |
| demo_sku | daily_ma_order_up_to | 2020-01-15 00:00:00 | rolling_moving_average | 2020-01-15 00:00:00    | 2020-01-15 00:00:00         |                       4 |                            4 |                2 |                    12.25 |               7.5  |                  12    |               19.5  |       13 |                 13 |            0 |             6.5  |            16    |                       38.75 |                    2 |                 nan |                    0 | 2020-01-17 00:00:00  |                        32.25 |                            38.75 |           6.5  |               0 |            0.25 |         6.75 |        1        |

## Interpretation

Rolling-horizon evaluation is closer to deployment than one static forecast table because the policy replans every review date using newly observed demand.

## Known Limitations

- This committed report is a synthetic no-data artifact.
- Forecast refresh uses a transparent moving-average baseline.
- Costs are simulated scenario outcomes, not true Walmart inventory costs and not true Walmart inventory decisions.

## Reproducibility

```bash
python3 -m src.evaluation.rolling_horizon --demo --report-output reports/rolling_horizon_report.md --table-output reports/tables/rolling_horizon.csv
```
