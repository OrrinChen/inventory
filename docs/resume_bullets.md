# Resume Bullets

## Primary Bullet

Built a decision-focused inventory optimization framework on M5 retail demand data, using chunked
500-item expanded-FOODS forecast-to-replenishment evidence under configurable lead-time and
scenario-based simulated cost assumptions to show that forecast-error rankings can diverge from
downstream inventory-cost rankings.

## Short Bullet

Built an uncertainty-aware inventory optimization pipeline showing that forecast-error rankings can
diverge from simulated inventory-cost rankings under lead-time, stockout, and holding-cost
assumptions.

## OR / Applied Scientist Version

Designed a forecast-to-decision inventory simulator using newsvendor, service-level, and
CVaR-style policies, then measured RMSE-vs-cost rank disagreement, calibration, fill rate,
stockout cost, holding cost, and decision regret across chunked local-M5 evidence scenarios.

## ML Engineer Version

Built a modular M5 demand forecasting and inventory-decision evaluation pipeline with leakage-safe
features, deterministic baselines, residual-calibrated quantiles, conformal intervals, LightGBM
baselines, report generation, tests, and reproducible artifact manifests.

## Honesty Note

Use these bullets with the phrase "simulated inventory cost" when space allows. The project uses
M5 retail demand, but M5 has no real inventory logs, real replenishment lead times, or true stockout
penalties. The 500-item evidence is chunked expanded-FOODS simulated-cost evidence, not a
monolithic full-M5 run, not production inventory optimization, and not true Walmart inventory
decisions. The constrained-replenishment capacity analysis is a separate simulated report, and the
rolling validation/test regret report is a smaller separate local-M5 artifact.
