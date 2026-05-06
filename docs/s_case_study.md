# When Better Forecasts Make Worse Inventory Decisions

`lowest forecast error != lowest simulated inventory cost`

This project asks a deliberately practical question: can the lowest-RMSE demand forecast still
produce higher inventory cost? In the simulated inventory decision layer built here, yes. Forecast
accuracy is evaluated through downstream ordering policies, lead time, stockout cost, holding cost,
and fill rate rather than treated as the endpoint.

![RMSE rank vs inventory cost rank disagreement](../artifacts/plots/rmse_rank_vs_inventory_cost_rank.png)

## Problem

Most demand-forecasting projects stop at RMSE, MAE, or WAPE. Inventory systems do not. A forecast
that is slightly less accurate on average can be better for a business decision if it gives a more
useful upper bound under asymmetric stockout and holding costs.

The core claim is therefore sharper than "forecast sales well":

```text
lowest forecast error does not imply lowest inventory cost
```

## Evidence

The formal Phase 8 evidence is a chunked 500-item expanded-FOODS M5 run over
`FOODS_1/FOODS_2/FOODS_3` and `CA_1/CA_2/CA_3`. It covers:

- 3 lead times: 1, 3, and 7 days.
- 3 cost scenarios: balanced, high stockout penalty, and high overstock penalty.
- 3 uncertainty sources: heuristic point envelope, residual-calibrated quantiles, and split
  conformal intervals.
- 3,240 decision-evidence rows in `reports/tables/m5_scale_stability.csv`.

Rank disagreement appears across the refreshed evidence table: about 72% of rows at 1-day lead
time, 78% at 3-day lead time, and 82% at 7-day lead time disagree between forecast-error rank and
inventory-cost rank. Under high-stockout costs, the disagreement rate is about 85%.

## System Design

The system is a forecast-to-decision pipeline:

```text
M5 demand data -> point/probabilistic forecasts -> inventory policies -> simulator -> decision cost
```

The forecasting layer includes deterministic baselines, calibrated quantiles, conformal intervals,
and LightGBM baseline paths. The decision layer evaluates point-safety-stock, newsvendor,
service-level, and CVaR-style ordering policies through a lost-sales simulator and related
stress-test reports.

## Main Result

The 500-item evidence supports the decision-focused thesis: RMSE can choose the wrong model-policy
pair when inventory costs are asymmetric. In this repo, the strongest claim is not that one model
always dominates. The useful result is that uncertainty-aware decision evaluation exposes trade-offs
that forecast metrics alone hide.

## Assumptions

This is a simulated inventory decision layer, not true retailer operations logs. M5 provides retail
demand, hierarchy, price, and calendar data, but it does not provide true inventory states, true
replenishment lead times, true stockout penalties, or Walmart replenishment decisions. All inventory
costs are scenario-based simulated costs under configurable assumptions.

The 500-item evidence is chunked and expanded within FOODS. It is not a monolithic full-M5 run, not
true Walmart inventory-cost evidence, and not production inventory optimization. The rolling
validation/test decision-regret report is a smaller separate local-M5 artifact.

## Reproduction

Run the lightweight synthetic package path first:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

With local ignored M5 CSVs available under `data/raw/m5/`, inspect the existing formal evidence:

```bash
python3 -m src.evaluation.scale_stability --from-merged-chunks --max-items 500 --department FOODS_1 --department FOODS_2 --department FOODS_3 --report-output reports/m5_scale_stability_report.md --table-dir reports/tables
```

Raw M5 CSVs are not committed. The repo therefore includes a synthetic demo path plus optional
local-M5 instructions for empirical refreshes.

## Resume Bullet

Built a decision-focused inventory optimization framework on M5 retail demand data, scaling
chunked forecast-to-replenishment simulation to a 500-item expanded-FOODS subset under configurable
lead-time and scenario-based simulated cost assumptions, showing that forecast-error rankings can
diverge from downstream inventory-cost rankings.
