# Project One Pager

## Problem

Most forecasting projects stop at RMSE, MAE, or WAPE. This project asks whether the lowest-error
demand forecast actually produces the lowest inventory cost. The core thesis is
`forecast accuracy != decision quality`.

## Method

The system builds a forecast-to-decision loop:

```text
demand data -> point/probabilistic forecast -> inventory policy -> simulator -> decision metrics
```

Implemented components include leakage-safe M5 feature generation, deterministic baselines,
residual-calibrated quantiles, split conformal intervals, LightGBM baseline paths, lost-sales and
backorder simulators, newsvendor/service-level/CVaR-style policies, constrained replenishment,
calendar-regime stress tests, bootstrap stability summaries, and a final evidence package.

## Assumptions

M5 provides retail demand, hierarchy, calendar, and price data. It does not provide real inventory
logs, true lead times, or true stockout penalties. Therefore all inventory costs are simulated
scenario outcomes, not true Walmart inventory costs.

## Main Results

- RMSE rank and inventory-cost rank can disagree under identical simulator assumptions.
- Calibrated uncertainty and conformal upper bounds can change stockout and fill-rate trade-offs.
- Selecting by downstream validation cost can reduce decision regret compared with selecting by
  RMSE alone.
- Shared budget and capacity constraints change allocation decisions relative to independent
  SKU-level policies.
- Backorder and lost-sales fulfillment modes can produce different policy rankings.

## Limitations

- The main final report path is synthetic no-data; empirical M5 artifacts are bounded local runs.
- Simulated costs are configured assumptions, not real Walmart inventory logs.
- Native LightGBM refresh requires the optional LightGBM/OpenMP runtime locally.
- Full 100/250/500-item scale evidence is supported but should be treated as a longer local run.
- Chart rendering is deferred; `artifacts/report_tables/` contains plot-ready CSV sources.

## Reproduction

Start with:

```bash
python3 -m src.evaluation.run_all_reports --config configs/final_o1.yaml
```

Then inspect:

- `reports/final_report.md`
- `reports/m5_scale_stability_report.md`
- `artifacts/manifest.json`
- `artifacts/report_tables/`

Validate with:

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- .
git status --short -- data/raw/m5
```
