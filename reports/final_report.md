# InventoryFlowOpt Final Report

InventoryFlowOpt benchmarks stochastic inventory placement and replenishment policies using M5-derived demand signals and a synthetic two-echelon fulfillment network.
It does not use a real Walmart fulfillment network, real replenishment logs, or true retailer inventory costs.

## First-Screen Benchmark

| Method | Scenarios | Activation | Variables | Runtime | OOS Cost | Fill Rate | Stockout | SLA Penalty |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base-stock heuristic | - | policy | - | - | 70.3552 | 1.0000 | 0.0000 | 0.0000 |
| Newsvendor heuristic | - | policy | - | - | 70.3552 | 1.0000 | 0.0000 | 0.0000 |
| Deterministic mean-demand optimization | mean | dense | 388 | 0.2658s | 152.1703 | 0.8649 | 132.5663 | 0.0000 |
| Random SAA | 2 | dense | 626 | 0.0267s | 145.8464 | 0.8684 | 129.1230 | 0.0000 |
| Random SAA | 2 | sparse | 228 | 0.0189s | 2.3684 | 1.0000 | 0.0000 | 0.0000 |
| Scenario-reduced SAA | 2 | sparse | 228 | 0.0135s | 4.0552 | 1.0000 | 0.0000 | 0.0000 |

## Required Controls

- random-SAA-vs-scenario-reduced-SAA uses the same scenario budget.
- dense-vs-sparse activation uses the same selected scenario set and solver.
- deterministic planning, heuristic baselines, and SAA variants are evaluated on held-out demand paths.

## Boundary

All results are simulated decision costs under configured synthetic network, cost, capacity, and SLA assumptions. They are not real Walmart fulfillment outcomes.
