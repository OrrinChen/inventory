# Phase 8C Simulation Runtime Reduction Report

This report supports the O1 thesis `forecast accuracy != decision quality` by making the Phase 8 real-M5 evidence path easier to scale without adding new forecasting or optimization algorithms.

## Runtime Hotspots

Observed profiled runtime represented in this artifact: 30239.21 seconds.

| grid_mode | config_hash | stage | max_items | chunk_index | lead_time_days | cost_scenario | uncertainty_source | forecast_model | policy_name | elapsed_seconds | percent_of_total_runtime | row_count | item_store_series_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full | legacy | simulate_policy | 250.000 | 3.000 | 3 | all | all | all | all | 853.867 | 2.824 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 0.000 | 7 | all | all | all | all | 834.210 | 2.759 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 0.000 | 1 | all | all | all | all | 799.274 | 2.643 | 108.000 | 150.000 |
| full | 7bee1630b51d247a70870cb5 | simulate_policy | 500.000 | 0.000 | 7 | all | all | all | all | 733.269 | 2.425 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 2.000 | 7 | all | all | all | all | 699.575 | 2.313 | 108.000 | 150.000 |
| full | 7bee1630b51d247a70870cb5 | simulate_policy | 500.000 | 0.000 | 3 | all | all | all | all | 613.240 | 2.028 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 0.000 | 3 | all | all | all | all | 608.398 | 2.012 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 1.000 | 1 | all | all | all | all | 585.903 | 1.938 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 2.000 | 1 | all | all | all | all | 523.287 | 1.730 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 100.000 | 1.000 | 7 | all | all | all | all | 503.760 | 1.666 | 226800.000 | 75.000 |
| full | legacy | simulate_policy | 250.000 | 3.000 | 1 | all | all | all | all | 497.455 | 1.645 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 100.000 | 0.000 | 7 | all | all | all | all | 475.005 | 1.571 | 226800.000 | 75.000 |
| full | 7bee1630b51d247a70870cb5 | simulate_policy | 500.000 | 0.000 | 1 | all | all | all | all | 472.025 | 1.561 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 3.000 | 7 | all | all | all | all | 462.971 | 1.531 | 108.000 | 150.000 |
| full | legacy | simulate_policy | 250.000 | 1.000 | 7 | all | all | all | all | 449.179 | 1.485 | 108.000 | 150.000 |

## Runtime Comparison

The table below compares available profiled evidence surfaces. `100-item full-grid historical runtime` refers to the previously completed chunked full-grid evidence. `250-item smoke-grid actual runtime` appears only after bounded smoke chunks have actually been run.

| comparison | max_items | grid_mode | elapsed_seconds | item_store_series_count |
| --- | --- | --- | --- | --- |
| 100-item full-grid historical runtime | 100.000 | full | 4132.464 | 75.000 |
| 250-item full runtime | 250.000 | full | 8124.352 | 150.000 |
| 250-item smoke-grid actual runtime | 250.000 | smoke | 442.337 | 150.000 |
| 500-item full runtime | 500.000 | full | 17540.055 | 150.000 |

## Repeated Computation Audit

- Forecast rows are already cacheable by max_items/chunk and guarded so smoke-grid uncertainty caches are not accepted for full-grid runs.
- Uncertainty artifacts are split by uncertainty source under the forecast cache.
- Report refreshes can reuse merged chunk artifacts and should not rerun simulation.
- Simulation summaries are now cacheable with keys that include max_items, chunk, forecast model, uncertainty source, lead time, cost scenario, policy, horizon, split id, grid mode, and config hash.
- The optimized summary-only simulator avoids materializing daily traces when Phase 8 only needs policy-level decision summaries.

## Benchmark

| benchmark_name | baseline_runtime_seconds | optimized_runtime_seconds | speedup | notes |
| --- | --- | --- | --- | --- |
| phase8_summary_only_fixture | 0.543 | 0.450 | 1.207 | Trace-producing simulator vs summary-only simulator on a small fixture; summary-only avoids daily trace materialization. |

## Limitations

- This report does not claim that 250-item or 500-item full-grid M5 evidence exists.
- A 250-item smoke-grid row, when present, is a bounded scaling probe only.
- Existing 100-item evidence was produced as chunked evidence, not one monolithic run.
- Benchmark rows are small-fixture runtime checks, not a substitute for full M5 reruns.
- Inventory costs remain simulated under configurable assumptions, not real Walmart logs.

## Reproduction

```bash
python3 -m src.evaluation.phase8_runtime --report-output reports/phase8_runtime_report.md --hotspot-output reports/tables/phase8_runtime_hotspots.csv --benchmark
```
