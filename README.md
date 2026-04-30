# Decision-Focused Inventory Optimization under Uncertainty

O1 is a decision-focused OR/ML project built around one question:

```text
Does the lowest-error demand forecast produce the lowest inventory cost?
```

The project uses M5 retail demand data as the demand source and evaluates inventory policies under explicit simulation assumptions for lead time, holding cost, stockout cost, and service levels. M5 does not provide real inventory logs, real replenishment lead times, or true stockout penalties, so inventory outcomes in this repo are simulated and must be reported as scenario-based results.

## Current Phase

Current phase: Phase 6 - Main Experiment.

Completed foundations:

- M5 CSV loading.
- Item-store daily demand tables.
- Leakage-safe calendar and price features.
- Intermittent-demand features based only on past demand.
- Rolling train / validation / test splits.
- Aggregation by item, store, department, and category.
- Naive, seasonal naive, and moving-average forecast baselines.
- Point forecast metrics aligned by `id/date`.
- Lost-sales inventory simulator with lead-time order pipeline.
- Daily inventory state, cost components, fill rate, and service-level summaries.
- Multi-policy comparison against the same forecast table.
- Point forecast plus safety stock, newsvendor quantile, service-level, and CVaR-style robust policies.
- Policy comparison summaries include total cost, holding cost, stockout cost, fill rate, service level, and tail shortage risk.
- Cost scenario, lead-time sensitivity, demand-shock, and cost-ratio stress-test runners.
- Plot-ready stress-test tables for cost frontier and robustness analysis.

## Local Data

Keep raw M5 files out of git.

Expected local layout:

```text
data/raw/m5/
  calendar.csv
  sell_prices.csv
  sales_train_validation.csv
```

## Validation

Run:

```bash
python3 -m pytest
python3 -m ruff check .
git diff --check
```
