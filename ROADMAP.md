# ROADMAP.md

## Current State

Completed:

- Phase 0: project skeleton and guardrails
- Phase 1: synthetic fulfillment network generator
- Phase 2: M5-derived demand scenario sampler
- Phase 3: heuristic baselines
- Phase 4: deterministic mean-demand optimization
- Phase 5: random SAA extensive form
- Phase 6: scenario-reduced SAA with random SAA control
- Phase 7: sparse SKU-warehouse activation
- Phase 8: stress scenarios and diagnostics
- Phase 9: serial multi-round Progressive Hedging plus optional mpi-sppy backend
- Phase 10: final report and README first-screen table
- Phase 11: hero benchmark and resume packaging
- Phase 12A: local scale-up benchmark path
- Phase 12B: limited MILP SKU-warehouse activation extension

Current phase:

- Roadmap complete through Phase 12B

Deferred:

- industrial MPI / cluster-scale scaling claims beyond the local mpi-sppy backend
- Gurobi optional backend

## Phase 0: Project Skeleton and Guardrails

Goal: create a public, reproducible project skeleton that cannot be confused with a real Walmart
network or novel stochastic programming claim.

Tasks:

- [x] Create README with project boundary and non-goals.
- [x] Create AGENTS, ROADMAP, TASK_MEMORY, VALIDATION, and RUNBOOK.
- [x] Set up package structure under `src/inventoryflowopt`.
- [x] Add config loading and logging setup.
- [x] Add CLI help and config-description smoke path.
- [x] Add `configs/tiny.yaml`.
- [x] Add pytest skeleton.

Acceptance criteria:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli --help` works.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli describe-config --config configs/tiny.yaml` works.
- `python3 -m pytest -q` passes.
- README states M5 is a demand source only and the network is synthetic.
- TASK_MEMORY is updated.

## Phase 1: Synthetic Fulfillment Network Generator

Goal: generate a deterministic two-echelon fulfillment network.

Tasks:

- [x] Add deterministic synthetic network schema.
- [x] Generate SKU, FC, warehouse, region, fulfillment arc, and replenishment lane tables.
- [x] Add stress knobs for capacity, SLA eligibility, demand scale, stockout penalty, long-tail SKUs,
      and regional skew.
- [x] Add `generate-network` CLI command.
- [x] Add fixture-backed tests for determinism, nonnegative values, eligibility coverage, stress
      knobs, and CSV output.

The generator should produce SKU attributes, FC supply capacity, warehouse storage capacity,
warehouse-region eligibility, fulfillment costs, SLA penalties, FC-warehouse replenishment costs,
and replenishment capacity.

Acceptance criteria:

- same seed gives same network
- all costs are nonnegative
- each region has at least one eligible warehouse
- stress knobs change capacity/SLA/demand scale as intended
- `generate-network` writes generated network tables

## Phase 2: M5-Derived Demand Scenario Sampler

Goal: transform local M5 item-store-day sales into SKU-region-day demand scenarios.

Tasks:

- [x] Load M5-style wide sales CSVs with `d_<n>` demand columns.
- [x] Transform item-store-day sales into synthetic SKU-region-day demand rows.
- [x] Build a chronological train/OOS scenario split with non-overlapping source windows.
- [x] Sample random historical-window train and OOS scenarios with deterministic seeds.
- [x] Write scenario demand, probability, and split CSV tables.
- [x] Add `sample-scenarios` CLI command.
- [x] Add fixture-backed tests so CI does not require raw M5 CSVs.

Acceptance criteria:

- demand is nonnegative
- scenario probabilities sum to 1
- train and test windows do not overlap
- same seed gives the same sampled scenarios

## Phase 3: Heuristic Baselines

Goal: implement base-stock and newsvendor-style policies that do not require a solver.

Tasks:

- [x] Add policy plan schema for placement and planned replenishment rows.
- [x] Implement base-stock heuristic from train scenario demand quantiles.
- [x] Implement newsvendor-style heuristic from SKU holding and stockout costs.
- [x] Project placement decisions back to warehouse capacity.
- [x] Add lightweight OOS evaluator over held-out demand paths.
- [x] Add `run-policy` CLI command.
- [x] Add fixture-backed tests for nonnegative decisions, capacity feasibility, OOS metrics, and
      CLI artifacts.

Acceptance criteria:

- policies generate nonnegative placement/replenishment decisions
- projected placement respects warehouse capacity
- policies can be evaluated on held-out demand paths

## Phase 4: Deterministic Mean-Demand Optimization

Goal: implement the first Pyomo model using mean demand over training scenarios.

Tasks:

- [x] Build deterministic mean-demand tables from train scenarios.
- [x] Add Pyomo model with demand balance, inventory balance, warehouse capacity,
      replenishment-capacity, and eligibility-aware fulfillment arcs.
- [x] Add HiGHS solve path through Pyomo Appsi.
- [x] Extract deterministic placement and planned replenishment policy tables.
- [x] Add deterministic-fit metrics and held-out OOS policy metrics.
- [x] Add `solve-deterministic` CLI command.
- [x] Add tests for model components, solve diagnostics, output tables, and CLI.

Acceptance criteria:

- demand balance, inventory balance, capacity, replenishment, and eligibility constraints exist
- model solves on `configs/tiny.yaml` with the default open-source solver
- report includes objective, runtime, variable count, constraint count, OOS cost, and fill rate

## Phase 5: Random SAA Extensive Form

Goal: implement two-stage / multi-period SAA with nonanticipative first-stage decisions and
scenario-specific recourse decisions.

Tasks:

- [x] Build random SAA extensive-form Pyomo model over sampled train scenarios.
- [x] Keep first-stage placement and planned replenishment variables shared across scenarios.
- [x] Add scenario-specific fulfillment, shortage, and ending-inventory recourse variables.
- [x] Weight second-stage objective terms by scenario probabilities.
- [x] Add HiGHS solve path and policy extraction.
- [x] Add train-fit and held-out OOS metrics.
- [x] Add `solve-saa` CLI command for `--scenario-mode random`.
- [x] Add tests for nonanticipativity, scenario-specific recourse, probability usage, N=1
      deterministic consistency, and CLI artifacts.

Acceptance criteria:

- first-stage variables are shared across scenarios
- second-stage variables are scenario-specific
- objective uses scenario probabilities
- N=1 SAA matches a deterministic single-scenario model on a tiny fixture

## Phase 6: Scenario-Reduced SAA With Random SAA Control

Goal: compare clustering-based scenario reduction against random SAA at the same scenario budget.

Tasks:

- [x] Add seeded random same-budget train scenario selection.
- [x] Add clustering-based medoid scenario reduction with cluster probability masses.
- [x] Support `solve-saa --scenario-mode reduced`.
- [x] Add same-budget benchmark runner with repeated random SAA controls and reduced SAA.
- [x] Write raw `saa_benchmark.csv` and aggregated `saa_benchmark_summary.csv` with OOS cost, fill
      rate, stockout rate/cost, SLA penalty under strict-eligibility policy, runtime, variables,
      and constraints.
- [x] Write formal `reports/ablation_scenario_reduction.csv` for the Phase 6 same-budget report.
- [x] Add fixture-backed tests for reduction, random controls, benchmark rows, and CLI output.

Acceptance criteria:

- random SAA-N is repeated over multiple seeds
- reduced SAA-N uses the same N
- report includes OOS cost, fill rate, stockout, SLA penalty, runtime, variables, and constraints

## Phase 7: Sparse SKU-Warehouse Activation

Goal: compare dense extensive form against sparse-activated extensive form with the same scenario
set and solver.

Tasks:

- [x] Add deterministic sparse fulfillment arc activation over top-k cheapest eligible warehouses
      per region.
- [x] Support dense and sparse SAA activation modes without changing scenario selection.
- [x] Add dense-vs-sparse ablation runner and `run-sparse-ablation` CLI command.
- [x] Write raw `sparse_activation_ablation.csv`, summary `sparse_activation_summary.csv`, and
      formal `reports/ablation_sparse_activation.csv`.
- [x] Add fixture-backed tests for same-scenario-set comparison, model-size reduction, degradation
      metrics, and CLI report artifacts.

Acceptance criteria:

- dense and sparse models use the same scenario set
- report variable/constraint/build-time/solve-time reductions
- report OOS cost and fill-rate degradation

## Phase 8: Stress Scenarios and Diagnostics

Goal: add business-style stress configs and model diagnostics.

Tasks:

- [x] Add `stress_capacity`, `stress_stockout`, `stress_sla`, `stress_long_tail`, and
      `stress_regional_spike` configs.
- [x] Apply synthetic demand stress multipliers from generated SKU weights and region multipliers
      for diagnostics runs.
- [x] Add diagnostics for warehouse capacity utilization, top OOS stockout SKUs, SLA eligibility
      bottlenecks, and sparse activation removed arcs.
- [x] Add `diagnose` CLI command that writes `diagnostics.csv` and formal
      `reports/stress_diagnostics.csv`.
- [x] Add fixture-backed tests for required configs, diagnostic bottleneck rows, and CLI artifacts.

Acceptance criteria:

- capacity, stockout, SLA, long-tail, and regional-spike stress configs exist
- diagnostics identify binding capacities, top stockout SKUs, SLA bottlenecks, and removed arcs

## Phase 9: Optional mpi-sppy / Progressive Hedging

Goal: implement a real multi-round PH algorithm for tiny/small validation and expose a guarded
mpi-sppy backend without claiming industrial cluster scaling.

Tasks:

- [x] Add an mpi-sppy-compatible scenario creator with ROOT nonanticipative variables.
- [x] Preserve the original one-pass serial PH-style consensus prototype for comparison.
- [x] Add a serial multi-round quadratic Progressive Hedging loop over tiny selected scenarios.
- [x] Add PH iteration-history output with primal residual and max deviation.
- [x] Add optional mpi-sppy PH backend guarded by a local MPI-runtime check.
- [x] Compare the serial PH-style consensus plan against extensive-form SAA on the same scenario
      set.
- [x] Add `run-ph-prototype` CLI command.
- [x] Write `ph_prototype_comparison.csv` and formal `reports/ph_prototype_comparison.csv`.
- [x] Write `ph_iteration_history.csv` for the multi-round PH path.
- [x] Keep report wording explicit that local PH/mpi-sppy runs are not industrial MPI scaling.

Acceptance criteria:

- serial multi-round PH is compared against extensive form on the same tiny scenario set
- mpi-sppy scenario creator attaches the ROOT nonanticipativity node when MPI runtime is available
- report is explicit that this is not industrial MPI scaling

## Phase 10: Final Report and README First-Screen Table

Goal: publish concise benchmark tables.

Tasks:

- [x] Add final report package builder for README-facing benchmark rows.
- [x] Add `run-final-report` CLI command.
- [x] Write `reports/results_summary.csv`, `reports/oos_metrics.csv`, and `reports/model_stats.csv`.
- [x] Write `reports/README_FIRST_SCREEN_TABLE.md` and `reports/final_report.md`.
- [x] Update README first screen with the final benchmark table.
- [x] Keep report wording explicit that metrics are simulated OOS decision costs on a synthetic
      fulfillment network.

Acceptance criteria:

- [x] README first screen includes baseline comparison table
- [x] report includes dense-vs-sparse ablation
- [x] report includes random-SAA vs scenario-reduced-SAA same-budget comparison
- [x] all metrics are OOS on held-out demand paths

## Phase 11: Hero Benchmark and Resume Packaging

Goal: make the completed benchmark easier for HR and non-OR readers to understand without adding
new algorithms.

Tasks:

- [x] Add `run-hero-benchmark` CLI command.
- [x] Add public synthetic M5-style fixture fallback when raw M5 files are unavailable.
- [x] Generate `reports/hero_result.md`.
- [x] Generate `reports/medium_benchmark_summary.csv`.
- [x] Generate `reports/medium_sparse_ablation.csv`.
- [x] Generate `reports/medium_oos_metrics.csv`.
- [x] Add `docs/RESUME.md` with pitch, resume bullets, safe claims, and forbidden claims.
- [x] Update README first screen with a business-readable hero result.

Acceptance criteria:

- [x] hero benchmark artifacts are generated from existing deterministic, SAA,
      scenario-reduction, and sparse-activation components
- [x] public artifact is reproducible without raw M5 data
- [x] README and resume docs keep costs framed as simulated decision costs
- [x] no real Walmart fulfillment network or production-scale MPI claims are introduced

## Phase 12A: Local Scale-Up Benchmark Path

Goal: improve scale perception by separating the public fixture result from optional larger local
scale-up runs, without adding new optimization algorithms.

Tasks:

- [x] Add `run-scaleup-benchmark` CLI command.
- [x] Add `configs/scaleup_public.yaml` for a larger public-synthetic scale-up path.
- [x] Generate `reports/local_scale_benchmark.md`.
- [x] Generate `reports/local_scale_benchmark_summary.csv`.
- [x] Generate `reports/local_scale_sparse_ablation.csv`.
- [x] Generate `reports/local_scale_oos_metrics.csv`.
- [x] Update README and resume wording to put service preservation before model-size reduction.

Acceptance criteria:

- [x] scale-up artifacts are separate from Phase 11 hero artifacts
- [x] dense and sparse SAA use the same selected scenario set
- [x] README says local scale-up is not production scale
- [x] no MILP, PH expansion, or new solver method is added

## Phase 12B: Limited MILP SKU-Warehouse Activation Extension

Goal: add a small-instance MILP extension for OR interview discussion without changing the main
SAA benchmark path.

Tasks:

- [x] Add binary `stock_active[i,w]` SKU-warehouse activation decisions.
- [x] Add fixed stocking cost to the deterministic objective.
- [x] Add placement/replenishment linking constraints to activation decisions.
- [x] Add optional max active warehouses per SKU.
- [x] Add `solve-milp-activation` CLI command.
- [x] Generate `reports/milp_activation_summary.csv`.
- [x] Update README and resume wording with conservative small-instance MILP language.

Acceptance criteria:

- [x] binary variables are present and solved with open-source HiGHS
- [x] max-active SKU-warehouse limits are enforced on fixture data
- [x] report is explicit that this is a limited small-instance extension
- [x] no claim is made that the main SAA benchmark is a full production MILP
