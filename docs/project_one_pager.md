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

The current formal empirical scale artifact is a chunked 500-item expanded-FOODS local-M5 run over
`FOODS_1/FOODS_2/FOODS_3` and `CA_1/CA_2/CA_3`. It uses all three committed lead-time settings,
all three committed cost scenarios, and the three uncertainty sources used in Phase 8. The older
250-item smoke-grid probe remains separate and is not mixed into formal full-grid evidence.

## Assumptions

M5 provides retail demand, hierarchy, calendar, and price data. It does not provide real inventory
logs, true lead times, or true stockout penalties. Therefore all inventory costs are simulated
scenario outcomes, not true Walmart inventory costs.

## Main Results

- RMSE rank and inventory-cost rank can disagree under identical simulator assumptions.
- Calibrated uncertainty and conformal upper bounds can change stockout and fill-rate trade-offs.
- Same-surface selection regret is refreshed from the 500-item Phase 8 table, while rolling
  validation/test decision regret is reported as a smaller separate local-M5 artifact.
- Shared budget and capacity constraints change allocation decisions relative to independent
  SKU-level policies.
- Backorder and lost-sales fulfillment modes can produce different policy rankings.

## Limitations

- The 500-item evidence is chunked expanded-FOODS evidence, not a monolithic full-M5 run.
- Simulated costs are configured lead-time and cost assumptions, not real Walmart inventory logs.
- The rolling validation/test regret artifact is smaller than the Phase 8 scale artifact and should
  not be described as a 500-item rolling experiment.
- Native LightGBM refresh requires the optional LightGBM/OpenMP runtime locally.
- The synthetic final report path validates packaging mechanics; empirical scale claims should use
  `reports/m5_scale_stability_report.md` and `reports/tables/m5_scale_stability.csv`.
- Chart PNGs are generated under `artifacts/plots/`, with source CSVs under
  `artifacts/report_tables/`.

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
