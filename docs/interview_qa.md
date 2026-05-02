# Interview Q&A

## Why not optimize RMSE?

RMSE treats overprediction and underprediction symmetrically. Inventory decisions do not. If
stockout cost is much higher than holding cost, a slightly less accurate but better-calibrated
upper forecast can produce lower downstream cost. The project therefore evaluates forecasts
through policies, simulator state, total cost, stockout cost, holding cost, fill rate, and regret.

## Why conformal intervals?

Conformal intervals provide a simple uncertainty baseline using pre-cutoff residual scores. They
fit the project thesis because the decision layer often needs calibrated upper bounds rather than
only a point forecast. In this repo, conformal rows expose interval coverage, interval width, and
policy-ready upper-bound quantile columns.

## Why LightGBM?

LightGBM is included as a stronger tabular forecasting baseline, not as the project goal. The
important question is whether a stronger forecasting model removes the need for decision-aware
uncertainty evaluation. The structural report is explicit that it is not an M5 leaderboard result.

## Why M5 if it lacks inventory logs?

M5 is useful because it provides realistic retail demand, hierarchy, calendar, and price data.
M5 also has no real inventory logs, true replenishment lead times, or true stockout penalties. That
is why every report says costs are simulated scenario outcomes and not true Walmart inventory
costs. The dataset supports demand-driven policy evaluation, not claims about actual Walmart
replenishment decisions.

## How is leakage avoided?

Demand-derived features use observations at or before the forecast origin. Residual calibration
and conformal intervals use pre-cutoff residuals only. Price features avoid future backfill.
Calendar fields are restricted to information that would be known at forecast time. Forecast and
actual rows are joined by `id/date` only after predictions are generated.

## How is lead time simulated?

The lost-sales simulator uses a daily review order pipeline. A policy places an order on a review
day, the order enters an incoming pipeline, and units arrive after `lead_time_days`. Demand is
fulfilled from on-hand inventory available that day; unmet demand is lost in lost-sales mode.

## Why lost sales first?

Lost sales is the simplest defensible fulfillment mode: if demand exceeds on-hand inventory, the
unfulfilled demand disappears and incurs stockout cost. That makes cost accounting and policy
comparison clear before adding delayed fulfillment. Backorders were added later as a separate
fulfillment mode.

## What changes under backorders?

Backorder mode carries unmet demand forward as FIFO backlog. Future inventory can clear that
backlog, and the simulator tracks delay-related metrics such as average delay days, backlog units,
backlog clearance rate, on-time fill rate, and eventual fill rate. Policy rankings can change
because delayed fulfillment is different from lost demand.

## What is decision regret?

Decision regret compares a deployable validation-period selector against a retrospective test
oracle. The repo compares selectors such as lowest RMSE, lowest pinball loss, best calibration, and
lowest validation inventory cost. The point is to quantify whether RMSE-based selection leaves
inventory-cost regret on the table.

## What would change with real company data?

Real company data would replace scenario assumptions with actual replenishment logs, supplier lead
times, storage constraints, substitution behavior, service-level contracts, procurement costs, and
stockout penalties. The same evaluation framework would remain useful, but the cost model and
constraints would be fitted to observed operations instead of configured manually.

## How would this be productionized?

Productionization would include scheduled feature generation, forecast jobs, uncertainty
calibration, policy optimization, simulation-based offline validation, monitoring for drift and
coverage, policy guardrails, audit logs for recommended orders, and rollback paths. The online
system would report both forecast metrics and decision metrics because forecast accuracy alone is
not enough.

## Boundary Statement

This project uses M5 retail demand and simulated inventory assumptions. It has no real inventory
logs and does not claim true Walmart inventory outcomes.
