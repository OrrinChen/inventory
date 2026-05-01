# Decision-Focused Inventory Optimization under Uncertainty

O1 is a decision-focused OR/ML project built around one question:

```text
Does the lowest-error demand forecast produce the lowest inventory cost?
```

The project uses M5 retail demand data as the demand source and evaluates inventory policies under explicit simulation assumptions for lead time, holding cost, stockout cost, and service levels. M5 does not provide real inventory logs, real replenishment lead times, or true stockout penalties, so inventory outcomes in this repo are simulated and must be reported as scenario-based results.

## Current Phase

Current phase: MVP complete. Residual-calibrated quantile forecasts, split conformal intervals, and the real M5 subset report have been run locally.

Completed foundations:

- M5 CSV loading.
- Item-store daily demand tables.
- Leakage-safe calendar and price features.
- Intermittent-demand features based only on past demand.
- Rolling train / validation / test splits.
- Aggregation by item, store, department, and category.
- Naive, seasonal naive, and moving-average forecast baselines.
- Residual-calibrated quantile forecasts based on pre-cutoff forecast residuals.
- Split conformal prediction intervals based on pre-cutoff absolute forecast residuals.
- Point forecast metrics aligned by `id/date`.
- Pinball loss, quantile coverage, and quantile calibration error.
- Two-sided interval coverage and mean interval width.
- Lost-sales inventory simulator with lead-time order pipeline.
- Daily inventory state, cost components, fill rate, and service-level summaries.
- Multi-policy comparison against the same forecast table.
- Point forecast plus safety stock, newsvendor quantile, service-level, and CVaR-style robust policies.
- Policy comparison summaries include total cost, holding cost, stockout cost, fill rate, service level, and tail shortage risk.
- Cost scenario, lead-time sensitivity, demand-shock, and cost-ratio stress-test runners.
- Plot-ready stress-test tables for cost frontier and robustness analysis.
- Main experiment runner that joins forecast metrics and inventory decision metrics.
- RMSE rank vs inventory cost rank table across models, policies, and cost scenarios.
- Synthetic no-data demo for the main experiment CLI.
- Decision-focused selection utilities that compare RMSE-selected models against downstream-cost-selected models.
- Cost-ratio quantile selection and policy-parameter grid tuning based on validation inventory cost.
- Final report table builders and Markdown report renderer.
- Synthetic final report artifact at `reports/final_report_demo.md`.
- Real M5 local CSV smoke covering a 20-item / 3-store `FOODS_1` subset through loader, deterministic baselines, inventory policies, and the RMSE-vs-cost main table.
- Real M5 static report artifact at `reports/m5_subset_report.md`, including rank-disagreement examples where RMSE rank and inventory-cost rank diverge under high-stockout costs.
- Real M5 report comparison between `heuristic_point_envelope` and `residual_calibrated_quantile` uncertainty sources.
- Real M5 report comparison now also includes `split_conformal_interval` forecasts, with conformal upper bounds exposed as policy-ready `q_*` columns.

Phase 6 still supports transparent heuristic uncertainty envelopes around deterministic point
forecasts when quantile columns are missing. The real M5 report now also includes
`residual_calibrated_quantile` forecasts, calibrated from pre-cutoff residuals, so the heuristic
envelope can be compared against empirical probabilistic baselines. Split conformal interval rows
use pre-cutoff absolute residuals and report interval coverage/width alongside decision cost.

## Local Data

Keep raw M5 files out of git.

Expected local layout:

```text
data/raw/m5/
  calendar.csv
  sell_prices.csv
  sales_train_validation.csv
```

The local smoke run used these ignored files under `data/raw/m5/`:

- `calendar.csv`
- `sell_prices.csv`
- `sales_train_validation.csv`

Do not commit raw M5 data. The committed `reports/m5_subset_report.md` artifact is generated from local ignored CSV inputs and should be described as a small M5 subset report, not a full M5 study.

## Validation

Run:

```bash
python3 -m pytest
python3 -m ruff check .
git diff --check
```

Main experiment smoke:

```bash
python3 -m src.evaluation.main_experiment --help
python3 -m src.evaluation.main_experiment --demo
```

Decision-focused learning smoke:

```bash
python3 -m src.evaluation.decision_focused_learning --help
python3 -m src.evaluation.decision_focused_learning --demo
```

Probabilistic forecast smoke:

```bash
python3 -m src.forecasting.calibration --help
python3 -m src.forecasting.conformal_intervals --help
python3 -m pytest tests/test_probabilistic_forecasts.py -v
```

Final report smoke:

```bash
python3 -m src.reports.report_builder --help
python3 -m src.reports.report_builder --demo
```

Real M5 report smoke:

```bash
python3 -m src.reports.report_builder --real-m5 --max-items 20 --conformal-level 0.50 --conformal-level 0.80 --conformal-level 0.90 --conformal-level 0.95 --output reports/m5_subset_report.md
```
