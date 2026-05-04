# Phase 8C Simulation Runtime Reduction Report

This report supports the O1 thesis `forecast accuracy != decision quality` by making the Phase 8 real-M5 evidence path easier to scale without adding new forecasting or optimization algorithms.

## Runtime Hotspots

Observed profiled runtime represented in this artifact: 4132.46 seconds.

| stage | max_items | chunk_index | lead_time_days | cost_scenario | uncertainty_source | forecast_model | policy_name | elapsed_seconds | percent_of_total_runtime | row_count | item_store_series_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| simulate_policy | 100.000 | 1.000 | 7 | all | all | all | all | 503.760 | 12.190 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 0.000 | 7 | all | all | all | all | 475.005 | 11.494 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 0.000 | 3 | all | all | all | all | 402.793 | 9.747 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 1.000 | 1 | all | all | all | all | 346.592 | 8.387 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 3.000 | 1 | all | all | all | all | 304.609 | 7.371 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 3.000 | 3 | all | all | all | all | 291.624 | 7.057 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 0.000 | 1 | all | all | all | all | 282.839 | 6.844 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 2.000 | 7 | all | all | all | all | 267.016 | 6.461 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 2.000 | 1 | all | all | all | all | 265.034 | 6.413 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 2.000 | 3 | all | all | all | all | 242.641 | 5.872 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 1.000 | 3 | all | all | all | all | 242.520 | 5.869 | 226800.000 | 75.000 |
| simulate_policy | 100.000 | 3.000 | 7 | all | all | all | all | 169.933 | 4.112 | 226800.000 | 75.000 |
| build_forecasts | 100.000 | 2.000 | all | all | all | all | all | 78.299 | 1.895 | 18900.000 | 75.000 |
| build_forecasts | 100.000 | 1.000 | all | all | all | all | all | 73.246 | 1.772 | 18900.000 | 75.000 |
| build_forecasts | 100.000 | 3.000 | all | all | all | all | all | 46.811 | 1.133 | 18900.000 | 75.000 |

## Repeated Computation Audit

- Forecast rows are already cacheable by max_items/chunk and guarded so smoke-grid uncertainty caches are not accepted for full-grid runs.
- Uncertainty artifacts are split by uncertainty source under the forecast cache.
- Report refreshes can reuse merged chunk artifacts and should not rerun simulation.
- Simulation summaries are now cacheable with keys that include max_items, chunk, forecast model, uncertainty source, lead time, cost scenario, policy, horizon, split id, grid mode, and config hash.
- The optimized summary-only simulator avoids materializing daily traces when Phase 8 only needs policy-level decision summaries.

## Benchmark

| benchmark_name | baseline_runtime_seconds | optimized_runtime_seconds | speedup | notes |
| --- | --- | --- | --- | --- |
| phase8_summary_only_fixture | 0.709 | 0.554 | 1.279 | Trace-producing simulator vs summary-only simulator on a small fixture; summary-only avoids daily trace materialization. |

## Limitations

- This report does not claim that 250-item or 500-item M5 evidence exists.
- Existing 100-item evidence was produced as chunked evidence, not one monolithic run.
- Benchmark rows are small-fixture runtime checks, not a substitute for full M5 reruns.
- Inventory costs remain simulated under configurable assumptions, not real Walmart logs.

## Reproduction

```bash
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark
```
