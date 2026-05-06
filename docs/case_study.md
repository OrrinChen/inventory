# Case Study: Decision-Focused Inventory Optimization under Uncertainty

## Core Thesis

`forecast accuracy != decision quality`

This project studies a practical inventory question: does the lowest-error demand forecast produce
the lowest downstream inventory cost? The answer is not necessarily yes. A lower-RMSE point
forecast can still produce worse stockout, holding, or service-level outcomes once lead time,
asymmetric costs, and uncertainty calibration enter the decision loop.

All inventory costs in this case study are simulated scenario outcomes. They are based on M5 retail
demand or synthetic no-data fixtures, not true Walmart inventory logs and not true Walmart
inventory costs.

## 10-Minute Version

Start with the problem:

- Most forecasting projects optimize RMSE, MAE, or WAPE.
- Real inventory systems care about total cost, stockout cost, holding cost, fill rate, and service
  risk.
- M5 provides demand, price, calendar, and hierarchy data, but no real replenishment logs.

Then explain the system:

- Build leakage-safe M5 item-store demand features.
- Generate deterministic, calibrated quantile, conformal, and LightGBM baseline forecasts.
- Convert forecasts into point-safety-stock, newsvendor, service-level, and CVaR-style policies.
- Simulate lost-sales and backorder fulfillment under explicit cost and lead-time assumptions.
- Compare RMSE rank against inventory-cost rank.

Close with the result:

- Forecast-error rankings can diverge from downstream inventory-cost rankings.
- Decision-cost selection and uncertainty-aware policies expose trade-offs that RMSE hides.
- The project is honest about assumptions: costs are simulated scenario outcomes, not true Walmart
  inventory records.

## 20-Minute Version

Add the design details:

- Leakage safety: demand-derived features use only observations at or before the forecast origin;
  price features avoid future backfill; event/calendar fields are restricted to known calendar
  information.
- Uncertainty methods: residual-calibrated quantiles use pre-cutoff residuals; split conformal
  intervals use pre-cutoff absolute residuals; LightGBM is included as a stronger baseline without
  turning the project into an M5 leaderboard exercise.
- Policy layer: point forecast plus safety stock is the traditional baseline; newsvendor uses the
  cost-implied critical ratio; service-level policies represent business constraints; CVaR-style
  policies reduce tail shortage risk.
- Evaluation: reports include RMSE, WAPE, pinball loss, coverage, calibration error, total cost,
  stockout cost, holding cost, fill rate, service level, and regret.

Then walk through the artifacts:

- `reports/final_report.md` is the end-to-end report.
- `reports/m5_scale_stability_report.md` records the formal chunked 500-item expanded-FOODS
  scale-stability evidence over `FOODS_1/FOODS_2/FOODS_3` and `CA_1/CA_2/CA_3`.
- `reports/rolling_decision_regret_report.md` is a smaller separate local-M5 rolling
  validation/test artifact, not a 500-item rolling experiment.
- `artifacts/manifest.json` lists all final reports, source tables, limitations, and reproduction
  commands.

## 40-Minute Version

Use the 20-minute version, then go deeper on the research and engineering trade-offs:

- Why RMSE can fail: under asymmetric costs, errors above and below demand are not equally bad.
- Why conformal and residual calibration matter: calibrated upper bounds can reduce stockout risk
  even if point forecast error is not the lowest.
- Why decision regret matters: selecting by validation RMSE can have higher test-period inventory
  regret than selecting by downstream validation cost.
- Why constrained replenishment matters: independent SKU-level policies are unrealistic when
  budget, storage, and order capacity are shared across products.
- Why backorders matter: the same forecast-policy pair can rank differently when unmet demand is
  delayed instead of lost.
- Why regime stress matters: event, SNAP, price-change, volatility, intermittency, and category
  spike windows test whether uncertainty methods behave differently under operational stress.
- Why bootstrap stability matters: repeated subset summaries check whether rank disagreement is
  driven by a single hand-picked subset.

End with limitations and production next steps:

- The 500-item evidence is chunked expanded-FOODS evidence, not a monolithic full-M5 run.
- Real deployment would replace simulated cost assumptions with actual holding, stockout, service,
  lead-time, order-cycle, and substitution logs.
- Real deployment would use rolling monitoring, data-quality checks, forecast recalibration,
  inventory policy guardrails, and offline-online evaluation parity.
- Current LightGBM native refresh requires the local OpenMP runtime on this macOS machine.

## Evidence Package

Regenerate all final artifacts:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Validate:

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- .
git status --short -- data/raw/m5
```
