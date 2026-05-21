# README First-Screen Table

All costs are simulated decision costs under a synthetic two-echelon fulfillment network.
Metrics are evaluated on held-out demand paths.

| Method | Scenarios | Activation | Variables | Runtime | OOS Cost | Fill Rate | Stockout | SLA Penalty |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base-stock heuristic | - | policy | - | - | 70.3552 | 1.0000 | 0.0000 | 0.0000 |
| Newsvendor heuristic | - | policy | - | - | 70.3552 | 1.0000 | 0.0000 | 0.0000 |
| Deterministic mean-demand optimization | mean | dense | 388 | 0.2658s | 152.1703 | 0.8649 | 132.5663 | 0.0000 |
| Random SAA | 2 | dense | 626 | 0.0267s | 145.8464 | 0.8684 | 129.1230 | 0.0000 |
| Random SAA | 2 | sparse | 228 | 0.0189s | 2.3684 | 1.0000 | 0.0000 | 0.0000 |
| Scenario-reduced SAA | 2 | sparse | 228 | 0.0135s | 4.0552 | 1.0000 | 0.0000 | 0.0000 |

Notes:
- Scenario-reduced SAA is compared against random SAA with the same scenario budget.
- Sparse activation is compared against dense SAA with the same selected scenario set.
- M5 contributes demand signals only; this is not a real Walmart fulfillment network.
