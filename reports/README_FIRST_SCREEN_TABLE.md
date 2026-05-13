# README First-Screen Table

This file documents the target final first-screen benchmark table.

| Method | Scenarios | Activation | Variables | Runtime | OOS Cost | Fill Rate | Stockout | SLA Penalty |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base-stock | - | - | TBD | TBD | TBD | TBD | TBD | TBD |
| Newsvendor | - | - | TBD | TBD | TBD | TBD | TBD | TBD |
| Deterministic mean | - | dense | TBD | TBD | TBD | TBD | TBD | TBD |
| Random SAA | 25 | dense | TBD | TBD | TBD | TBD | TBD | TBD |
| Random SAA | 25 | sparse | TBD | TBD | TBD | TBD | TBD | TBD |
| Reduced SAA | 25 | sparse | TBD | TBD | TBD | TBD | TBD | TBD |

Phase 6 now generates the same-budget scenario-reduction report at
`reports/ablation_scenario_reduction.csv`. The full first-screen table remains a Phase 10 artifact
because sparse activation and final report packaging are still deferred.
