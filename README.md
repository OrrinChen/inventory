# InventoryFlowOpt: Stochastic Inventory Placement for E-commerce Fulfillment

InventoryFlowOpt studies how demand uncertainty can be incorporated directly into inventory
placement, replenishment, and fulfillment decisions for e-commerce operations.

This project is the stochastic optimization extension to the older decision-focused inventory
evaluation work. The old project asks whether lower forecast error leads to better inventory cost.
InventoryFlowOpt asks how to model and solve inventory decisions when demand, capacity, and service
constraints are uncertain.

## Hero Result

The HR-facing result is intentionally business-readable: sparse SKU-warehouse activation preserves
held-out simulated service metrics while reducing solve time and extensive-form model size.

On the largest public-synthetic scale-up run
(`75 SKUs / 6 warehouses / 12 demand regions / 2 demand scenarios`), sparse activation maintained
simulated OOS fill rate while reducing:

- solve time by **94.3%**
- extensive-form variables by **62.2%**
- fulfillment arcs by **83.3%**

versus dense SAA on the same selected scenario set.

The smaller public synthetic M5-style fixture remains the quick reviewer reproduction path:
Maintained simulated OOS fill rate while reducing solve time by **90.7%**, extensive-form
variables by **59.8%**, and fulfillment arcs by **80.0%** versus dense SAA on the same selected
scenario set in the committed 50-SKU / 5-warehouse / 10-region / 2-scenario public benchmark.

Phase 12A adds a separate local scale-up benchmark path for larger public-synthetic or optional
local-M5 runs. It is meant to demonstrate scale readiness, not production scale.

Phase 12B adds a limited MILP extension for small-instance OR discussion: binary SKU-warehouse
stocking decisions, fixed stocking costs, placement/replenishment linking constraints, and an
optional maximum active warehouses per SKU. This path is intentionally small-instance and not
production scale.

All costs are simulated decision costs under a synthetic two-echelon fulfillment network, not real
retailer operations logs.

- Hero report: `reports/hero_result.md`
- Medium benchmark summary: `reports/medium_benchmark_summary.csv`
- Sparse activation ablation: `reports/medium_sparse_ablation.csv`
- OOS metrics: `reports/medium_oos_metrics.csv`
- Local scale-up report: `reports/local_scale_benchmark.md`
- Local scale-up summary: `reports/local_scale_benchmark_summary.csv`
- Limited MILP summary: `reports/milp_activation_summary.csv`
- Resume wording: `docs/RESUME.md`

## First-Screen Benchmark

All costs are simulated decision costs under a synthetic two-echelon fulfillment network. Metrics
are evaluated on held-out demand paths.

| Method | Scenarios | Activation | Variables | Runtime | OOS Cost | Fill Rate | Stockout | SLA Penalty |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base-stock heuristic | - | policy | - | - | 70.3552 | 1.0000 | 0.0000 | 0.0000 |
| Newsvendor heuristic | - | policy | - | - | 70.3552 | 1.0000 | 0.0000 | 0.0000 |
| Deterministic mean-demand optimization | mean | dense | 388 | 0.2658s | 152.1703 | 0.8649 | 132.5663 | 0.0000 |
| Random SAA | 2 | dense | 626 | 0.0267s | 145.8464 | 0.8684 | 129.1230 | 0.0000 |
| Random SAA | 2 | sparse | 228 | 0.0189s | 2.3684 | 1.0000 | 0.0000 | 0.0000 |
| Scenario-reduced SAA | 2 | sparse | 228 | 0.0135s | 4.0552 | 1.0000 | 0.0000 | 0.0000 |

Scenario-reduced SAA is compared against random SAA with the same scenario budget. Sparse
activation is compared against dense SAA with the same selected scenario set.

## Boundary

This project uses M5-derived retail demand scenarios with a synthetic two-echelon fulfillment
network.

It does not claim:

- a real Walmart fulfillment network
- real Walmart inventory costs, replenishment logs, or fulfillment paths
- a novel stochastic programming algorithm
- industrial MPI or cluster-scale stochastic optimization beyond guarded local mpi-sppy smoke runs
- optimization of HiGHS, Gurobi, or CPLEX internals

M5 is used only as a demand signal source. Warehouse topology, costs, capacity, SLA parameters, and
replenishment paths are synthetically generated for controlled optimization experiments.

## Benchmark Controls

| Method | Scenario Budget | Activation | Purpose |
| --- | ---: | --- | --- |
| Base-stock heuristic | - | sparse by policy | Simple business baseline |
| Newsvendor heuristic | - | sparse by policy | Cost-ratio baseline |
| Deterministic mean-demand optimization | - | dense | Solver/formulation baseline |
| Random SAA | N | dense | Stochastic control |
| Random SAA | N | sparse | Activation ablation |
| Scenario-reduced SAA | N | sparse | Same-budget scenario reduction |

The core comparisons are:

- random SAA-N vs scenario-reduced SAA-N with the same scenario budget
- dense SAA vs sparse-activated SAA with the same scenario set
- deterministic planning vs SAA under held-out demand paths
- heuristic policies vs optimization under the same OOS evaluation

## Phase 12A Status

Phase 0 established the project skeleton and guardrails. Phase 1 added the deterministic synthetic
fulfillment network generator. Phase 2 added M5-style demand scenario sampling. Phase 3 adds
non-solver heuristic baselines. Phase 4 added the first Pyomo optimization baseline. Phase 5 adds
the random SAA extensive form. Phase 6 adds same-budget scenario reduction controls. Phase 7 adds
dense-vs-sparse SKU-warehouse activation. Phase 8 adds stress configs and bottleneck diagnostics.
Phase 10 adds the final first-screen benchmark table and concise report artifacts. Phase 11 adds a
resume-facing hero benchmark package and conservative resume documentation. Phase 12A adds a
separate local scale-up benchmark path:

- documentation files for agent workflow and reviewer reproduction
- package skeleton under `src/inventoryflowopt`
- config loading and logging setup
- tiny smoke config
- pytest skeleton
- `generate-network` CLI command
- CSV tables for SKUs, FCs, warehouses, regions, warehouse-region arcs, and replenishment lanes
- tests for deterministic seeds, nonnegative costs/capacities, region coverage, stress knobs, and
  network table output
- M5 wide-sales loader for `d_<n>` demand columns
- deterministic transform from M5 item-store-day sales to synthetic SKU-region-day demand
- non-overlapping chronological train/OOS scenario split
- random historical-window scenario sampling
- `sample-scenarios` CLI command
- public tiny M5-style fixture under `examples/m5_sales_tiny.csv`
- base-stock heuristic policy from train scenario demand quantiles
- newsvendor-style heuristic policy from SKU holding and stockout costs
- capacity projection for warehouse-feasible placement plans
- lightweight held-out OOS evaluation metrics
- `run-policy` CLI command
- deterministic mean-demand Pyomo model
- HiGHS solve path through Pyomo Appsi
- placement and planned replenishment extraction from solved variables
- deterministic-fit metrics, model stats, and held-out OOS evaluation
- `solve-deterministic` CLI command
- random SAA-N extensive-form Pyomo model
- nonanticipative first-stage placement and replenishment variables
- scenario-specific fulfillment, shortage, and ending-inventory recourse variables
- scenario-probability-weighted objective
- SAA train-fit metrics and held-out OOS evaluation
- `solve-saa --scenario-mode random` CLI command
- seeded random SAA-N scenario subsetting for repeated controls
- clustering-based reduced SAA-N medoid selection with cluster probability masses
- same-budget `run-saa-benchmark` raw and mean/std summary tables for random SAA-N vs reduced SAA-N
- formal Phase 6 report artifact at `reports/ablation_scenario_reduction.csv`
- `solve-saa --scenario-mode reduced` CLI command
- sparse fulfillment arc activation over top-k cheapest eligible warehouses per region
- `solve-saa --activation sparse` for direct sparse SAA solves
- `run-sparse-ablation` CLI command comparing dense and sparse SAA with the same scenario set
- raw `sparse_activation_ablation.csv` and summary `sparse_activation_summary.csv` tables
- formal Phase 7 report artifact at `reports/ablation_sparse_activation.csv`
- five stress configs: capacity, stockout, SLA, long-tail, and regional-spike
- synthetic stress-demand scaling through generated SKU weights and region multipliers
- `diagnose` CLI command for capacity, stockout, SLA, and sparse-activation diagnostics
- formal Phase 8 report artifact at `reports/stress_diagnostics.csv`
- mpi-sppy-compatible scenario creator with ROOT nonanticipative variables
- one-pass serial PH-style consensus prototype over tiny selected scenarios
- serial multi-round quadratic Progressive Hedging loop with primal-residual history
- optional mpi-sppy PH backend when `mpi-sppy`, `mpi4py`, and a local MPI runtime are available
- `run-ph-prototype` CLI command comparing serial consensus, multi-round PH, or mpi-sppy PH against
  extensive-form SAA
- formal Phase 9 report artifact at `reports/ph_prototype_comparison.csv`
- formal Phase 9 iteration artifact at `reports/ph_iteration_history.csv`
- Phase 10 `run-final-report` CLI command
- final benchmark table at `reports/README_FIRST_SCREEN_TABLE.md`
- final report at `reports/final_report.md`
- final CSV artifacts at `reports/results_summary.csv`, `reports/oos_metrics.csv`, and
  `reports/model_stats.csv`
- Phase 11 `run-hero-benchmark` CLI command
- public synthetic M5-style hero benchmark path when raw M5 files are unavailable
- hero artifacts at `reports/hero_result.md`, `reports/medium_benchmark_summary.csv`,
  `reports/medium_sparse_ablation.csv`, and `reports/medium_oos_metrics.csv`
- resume-safe project pitch, bullets, and forbidden claims in `docs/RESUME.md`
- Phase 12A `run-scaleup-benchmark` CLI command
- local scale-up artifacts at `reports/local_scale_benchmark.md`,
  `reports/local_scale_benchmark_summary.csv`, `reports/local_scale_sparse_ablation.csv`, and
  `reports/local_scale_oos_metrics.csv`
- Phase 12B `solve-milp-activation` CLI command for a limited MILP extension on small instances
- formal Phase 12B artifact at `reports/milp_activation_summary.csv`

Industrial cluster-scale mpi-sppy runs and Gurobi remain deferred. The mpi-sppy path is a local
backend integration, not a claim of distributed scaling.

## Quickstart

```bash
cd InventoryFlowOpt
PYTHONPATH=src python3 -m inventoryflowopt.cli --help
PYTHONPATH=src python3 -m inventoryflowopt.cli describe-config --config configs/tiny.yaml
PYTHONPATH=src python3 -m inventoryflowopt.cli generate-network --config configs/tiny.yaml
PYTHONPATH=src python3 -m inventoryflowopt.cli sample-scenarios \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --train-scenarios 3 \
  --oos-scenarios 2
PYTHONPATH=src python3 -m inventoryflowopt.cli run-policy \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --policy base_stock \
  --train-scenarios 3 \
  --oos-scenarios 2
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-deterministic \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --train-scenarios 3 \
  --oos-scenarios 2
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --scenario-mode random \
  --num-scenarios 3 \
  --train-scenarios 3 \
  --oos-scenarios 2
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --scenario-mode reduced \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2
PYTHONPATH=src python3 -m inventoryflowopt.cli run-saa-benchmark \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --random-seeds 11,12
PYTHONPATH=src python3 -m inventoryflowopt.cli run-sparse-ablation \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --scenario-mode random \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11 \
  --activation-top-k 1
PYTHONPATH=src python3 -m inventoryflowopt.cli diagnose \
  --config configs/stress_capacity.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --policy base_stock \
  --train-scenarios 3 \
  --oos-scenarios 2 \
  --activation-top-k 1
PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11
PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11 \
  --algorithm progressive_hedging \
  --ph-iterations 2 \
  --rho 0.5
PYTHONPATH=src python3 -m inventoryflowopt.cli run-final-report \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11
python3 -m pytest -q
```

## Expected Final Outputs

Phase 1 writes generated network tables under `data/generated/network_tiny/` by default:

- `skus.csv`
- `fcs.csv`
- `warehouses.csv`
- `regions.csv`
- `warehouse_regions.csv`
- `replenishment_lanes.csv`

Phase 2 writes generated demand scenario tables under `data/generated/scenarios_tiny/` by default:

- `demand_scenarios.csv`
- `scenario_probabilities.csv`
- `scenario_split.csv`

For real M5 runs, pass a local ignored M5 sales file through `--sales-csv`, for example
`data/raw/m5/sales_train_evaluation.csv`. Raw M5 files are not distributed with this repo.

Phase 3 writes heuristic plan and OOS evaluation tables under `data/generated/policy_<policy>_tiny/`
by default:

- `placement.csv`
- `replenishment.csv`
- `oos_metrics.csv`

Phase 4 writes deterministic optimization artifacts under `data/generated/deterministic_tiny/` by
default:

- `placement.csv`
- `replenishment.csv`
- `model_stats.csv`
- `deterministic_metrics.csv`
- `oos_metrics.csv`

Phase 5 writes random SAA artifacts under `data/generated/saa_random_N<n>_tiny/` by default:

- `placement.csv`
- `replenishment.csv`
- `model_stats.csv`
- `saa_train_metrics.csv`
- `oos_metrics.csv`

Phase 6 writes reduced SAA artifacts under `data/generated/saa_reduced_N<n>_tiny/` by default, and
same-budget benchmark rows under `data/generated/saa_benchmark_N<n>_tiny/`:

- `saa_benchmark.csv`
- `saa_benchmark_summary.csv`

The Phase 6 benchmark compares random SAA-N and scenario-reduced SAA-N with the same scenario
budget and also writes `reports/ablation_scenario_reduction.csv`. The model uses strict
warehouse-region eligibility, so SLA-violating fulfillment arcs are forbidden and realized
`sla_penalty_cost` is a structural zero in Phase 6 rather than a missing metric. Soft SLA violation
diagnostics are deferred to Phase 8.

Phase 7 writes dense-vs-sparse activation rows under
`data/generated/sparse_ablation_N<n>_tiny/` by default:

- `sparse_activation_ablation.csv`
- `sparse_activation_summary.csv`

The Phase 7 ablation compares dense and sparse SAA using the same selected scenario set and solver,
then writes the formal summary to `reports/ablation_sparse_activation.csv`. Sparse activation is a
modeling-pipeline reduction rule, not a claimed new stochastic programming algorithm.

Phase 8 adds stress configs under `configs/`:

- `stress_capacity.yaml`
- `stress_stockout.yaml`
- `stress_sla.yaml`
- `stress_long_tail.yaml`
- `stress_regional_spike.yaml`

The `diagnose` command writes stress diagnostic rows under `data/generated/diagnostics_<name>/` by
default and writes the formal summary table to `reports/stress_diagnostics.csv`. Diagnostics cover
warehouse capacity utilization, top stockout SKUs on held-out demand paths, regions with limited
SLA eligibility, and warehouse-region arcs removed by sparse activation. These are synthetic
stress diagnostics over a synthetic network, not real retailer operational bottlenecks.

Phase 9 writes PH comparison artifacts under `data/generated/ph_prototype_N<n>_tiny/` by default:

- `ph_prototype_comparison.csv`
- `ph_iteration_history.csv` when `--algorithm progressive_hedging` or `--algorithm mpisppy_ph`
  is used

The same tables are also written to `reports/`. The default command preserves the original serial
one-pass consensus comparison. `--algorithm progressive_hedging` runs a real multi-round quadratic
PH loop. `--algorithm mpisppy_ph` runs the optional mpi-sppy backend when MPI runtime dependencies
are available. None of these local Phase 9 paths is presented as industrial MPI scaling or as a
replacement for the extensive-form benchmark.

The final project should produce:

- `reports/results_summary.csv`
- `reports/oos_metrics.csv`
- `reports/model_stats.csv`
- `reports/ablation_sparse_activation.csv`
- `reports/ablation_scenario_reduction.csv`
- `reports/stress_diagnostics.csv`
- `reports/ph_prototype_comparison.csv`
- `reports/ph_iteration_history.csv`
- `reports/README_FIRST_SCREEN_TABLE.md`
- `reports/final_report.md`

The most important final tables are baseline comparison, dense-vs-sparse activation, and
random-SAA-vs-scenario-reduced-SAA at the same scenario budget.
