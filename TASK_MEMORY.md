# TASK_MEMORY.md

## Latest Status

Current branch: `codex/inventoryflowopt-phase6`
Latest committed baseline before Phase 6: `6a17a0c feat: add random SAA extensive form`
Current phase: Phase 7 sparse SKU-warehouse activation
Main blocker: none
Next recommended action: implement Phase 7 dense-vs-sparse SKU-warehouse activation with the same
scenario set and solver.

## Completed Phases

### Phase 0: Project Skeleton and Guardrails

Commit: this milestone commit, `docs: scaffold InventoryFlowOpt roadmap`

What changed:

- Created the `InventoryFlowOpt/` project skeleton.
- Added README, AGENTS, ROADMAP, TASK_MEMORY, VALIDATION, and RUNBOOK.
- Added Python package skeleton under `src/inventoryflowopt`.
- Added config loading, logging setup, and CLI help/config-description smoke command.
- Added `configs/tiny.yaml`.
- Added pytest smoke tests.
- Added project `.gitignore` for local caches, generated data, and build artifacts.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli --help` passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli describe-config --config configs/tiny.yaml`
  passed.
- `python3 -m pytest -q` passed: 5 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- No optimization model exists yet.
- No M5 scenario sampler exists yet.
- Pyomo, HiGHS, SAA, scenario reduction, and sparse activation are deferred to later phases.
- This project uses M5-derived demand scenarios with a synthetic network; it does not claim a real
  Walmart fulfillment network.

### Phase 1: Synthetic Fulfillment Network Generator

Commit: this milestone commit, `feat: add synthetic network generator`

What changed:

- Added deterministic synthetic two-echelon network schema.
- Added generator for SKU attributes, central FC capacity, warehouse capacity, region demand
  multipliers, warehouse-region eligibility/cost/SLA arcs, and FC-warehouse replenishment lanes.
- Added `generate-network` CLI command that writes six CSV tables.
- Added tests for same-seed determinism, nonnegative generated values, region eligibility coverage,
  stress knobs, CSV output, and CLI output.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 1 commands and boundaries.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli generate-network --config configs/tiny.yaml`
  passed and wrote 6 CSV tables under `data/generated/network_tiny/`.
- `python3 -m pytest -q` passed: 11 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Generated network topology, costs, capacities, and SLA penalties are synthetic.
- No M5 demand scenario sampler exists yet.
- At Phase 2 completion, no policy, simulator, Pyomo model, SAA model, solver path, or OOS
  evaluation existed yet.

### Phase 2: M5-Derived Demand Scenario Sampler

Commit: this milestone commit, `feat: add M5 demand scenario sampler`

What changed:

- Added M5-style wide sales loader for `d_<n>` daily sales columns.
- Added deterministic item-store to SKU-region demand transform.
- Added chronological train/OOS split helper with non-overlapping source windows.
- Added random historical-window scenario sampler with scenario probabilities.
- Added CSV writer for `demand_scenarios.csv`, `scenario_probabilities.csv`, and
  `scenario_split.csv`.
- Added `sample-scenarios` CLI command.
- Added public tiny M5-style fixture at `examples/m5_sales_tiny.csv`.
- Added fixture-backed tests that do not require raw M5 files.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 2 commands and boundaries.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli sample-scenarios --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --train-scenarios 3 --oos-scenarios 2` passed and
  wrote 3 CSV tables under `data/generated/scenarios_tiny/`.
- `python3 -m pytest -q` passed: 17 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Demand scenarios are historical-window samples, not forecast-derived scenarios yet.
- M5 raw CSVs remain local optional inputs and are not distributed with this repo.
- No policy, simulator, Pyomo model, SAA model, solver path, or OOS evaluation exists yet.

### Phase 3: Heuristic Baselines

Commit: this milestone commit, `feat: add heuristic policy baselines`

What changed:

- Added policy plan schema for placement and planned replenishment rows.
- Added base-stock heuristic policy using train scenario demand quantiles.
- Added newsvendor-style heuristic policy using SKU holding and stockout cost critical ratios.
- Added warehouse-capacity projection for static placement decisions.
- Added lightweight OOS policy evaluator over held-out demand scenario paths.
- Added CSV writers for placement, replenishment, and OOS metrics.
- Added `run-policy` CLI command for `base_stock` and `newsvendor`.
- Added fixture-backed tests for policy nonnegativity, capacity feasibility, OOS evaluation, and CLI
  artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 3 commands and limitations.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-policy --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --policy base_stock --train-scenarios 3
  --oos-scenarios 2` passed and wrote 3 CSV tables under
  `data/generated/policy_base_stock_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-policy --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --policy newsvendor --train-scenarios 3
  --oos-scenarios 2` passed and wrote 3 CSV tables under
  `data/generated/policy_newsvendor_tiny/`.
- `python3 -m pytest -q` passed: 21 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Heuristic policies are static baselines, not solver-optimal network policies.
- OOS evaluator is intentionally lightweight and evaluates static placement against held-out
  scenario demand paths.
- No Pyomo model, SAA model, solver path, or optimization benchmark exists yet.

### Phase 4: Deterministic Mean-Demand Optimization

Commit: this milestone commit, `feat: add deterministic optimization baseline`

What changed:

- Added deterministic mean-demand table construction from train scenarios.
- Added the first Pyomo optimization model with demand balance, inventory balance, initial
  warehouse capacity, period warehouse capacity, replenishment capacity, and eligibility-aware
  fulfillment arcs.
- Added HiGHS solve path through Pyomo Appsi.
- Added model stats output: objective, runtime, variable count, constraint count, solver, and
  termination condition.
- Extracted placement and planned replenishment tables from solved variables.
- Added deterministic-fit metrics and held-out OOS evaluation metrics.
- Updated OOS evaluator so planned replenishment arrives by period before demand is served.
- Added `solve-deterministic` CLI command.
- Added tests for model construction, solve diagnostics, OOS evaluation, replenishment handling,
  and CLI artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 4 commands and dependency notes.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-deterministic --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --solver highs --train-scenarios 3
  --oos-scenarios 2` passed and wrote 5 CSV tables under
  `data/generated/deterministic_tiny/`.
- `python3 -m pytest -q` passed: 25 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- This is deterministic mean-demand planning, not stochastic SAA.
- The model is an LP relaxation with continuous quantities; integer ordering is deferred.
- Gurobi and commercial solver paths remain optional and unimplemented.

### Phase 5: Random SAA Extensive Form

Commit: this milestone commit, `feat: add random SAA extensive form`

What changed:

- Added random SAA extensive-form Pyomo model over sampled train scenarios.
- Kept placement and planned replenishment as nonanticipative first-stage variables shared across
  scenarios.
- Added scenario-specific fulfillment, shortage, and ending-inventory recourse variables.
- Weighted second-stage objective terms by renormalized selected train scenario probabilities.
- Added HiGHS solve path, first-stage policy extraction, train-fit metrics, and held-out OOS
  evaluation.
- Added `solve-saa --scenario-mode random` CLI command.
- Added tests for nonanticipativity, scenario-specific recourse, scenario probability usage, N=1
  deterministic consistency, and CLI artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 5 commands and boundaries.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli --help` passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli describe-config --config configs/tiny.yaml`
  passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli generate-network --config configs/tiny.yaml`
  passed and wrote 6 CSV tables under `data/generated/network_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli sample-scenarios --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --train-scenarios 3
  --oos-scenarios 2` passed and wrote 3 CSV tables under `data/generated/scenarios_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-policy --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --policy base_stock --train-scenarios 3
  --oos-scenarios 2` passed and wrote 3 CSV tables under
  `data/generated/policy_base_stock_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-deterministic --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --solver highs --train-scenarios 3
  --oos-scenarios 2` passed and wrote 5 CSV tables under
  `data/generated/deterministic_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --scenario-mode random
  --num-scenarios 3 --train-scenarios 3 --oos-scenarios 2` passed and wrote 5 CSV tables
  under `data/generated/saa_random_N3_tiny/`.
- `python3 -m pytest -q` passed: 30 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Only random SAA is implemented; scenario-reduced SAA is Phase 6.
- The model remains a continuous LP relaxation; integer ordering is deferred.
- Sparse SKU-warehouse activation is not implemented yet.
- Gurobi and commercial solver paths remain optional and unimplemented.

### Phase 6: Scenario-Reduced SAA With Random SAA Control

Commit: this milestone commit, `feat: add scenario-reduced SAA benchmark`

What changed:

- Added seeded random same-budget train scenario selection for repeated random SAA controls.
- Added deterministic clustering-based medoid scenario reduction over flattened
  SKU-region-period demand paths.
- Assigned cluster probability mass to selected medoid scenarios so reduced SAA-N uses the same
  scenario budget as random SAA-N.
- Added `solve-saa --scenario-mode reduced`.
- Added `run-saa-benchmark` CLI command that runs repeated random SAA-N controls plus one
  scenario-reduced SAA-N.
- Added raw `saa_benchmark.csv`, aggregated `saa_benchmark_summary.csv`, and formal
  `reports/ablation_scenario_reduction.csv`.
- Added benchmark rows with OOS cost, fill rate, stockout cost/rate, SLA penalty under strict
  eligibility, runtime, variables, and constraints.
- Added random-control mean/std summary rows so random SAA-N and scenario-reduced SAA-N are compared
  with the same scenario budget and reviewer-readable aggregation.
- Added fixture-backed tests for scenario reduction, random same-budget selection, benchmark
  result rows, and CLI artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 6 commands and limitations.

Validation:

- `PYTHONPATH=src python3 -m inventoryflowopt.cli --help` passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli describe-config --config configs/tiny.yaml`
  passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli generate-network --config configs/tiny.yaml`
  passed and wrote 6 CSV tables under `data/generated/network_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli sample-scenarios --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --train-scenarios 3
  --oos-scenarios 2` passed and wrote 3 CSV tables under `data/generated/scenarios_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-policy --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --policy base_stock --train-scenarios 3
  --oos-scenarios 2` passed and wrote 3 CSV tables under
  `data/generated/policy_base_stock_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-deterministic --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --solver highs --train-scenarios 3
  --oos-scenarios 2` passed and wrote 5 CSV tables under
  `data/generated/deterministic_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --scenario-mode random
  --num-scenarios 3 --train-scenarios 3 --oos-scenarios 2` passed and wrote 5 CSV tables
  under `data/generated/saa_random_N3_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --scenario-mode reduced
  --num-scenarios 2 --train-scenarios 5 --oos-scenarios 2` passed and wrote 5 CSV tables
  under `data/generated/saa_reduced_N2_tiny/`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-saa-benchmark --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --solver highs --num-scenarios 2
  --train-scenarios 5 --oos-scenarios 2 --random-seeds 11,12` passed and wrote
  `data/generated/saa_benchmark_N2_tiny/saa_benchmark.csv`,
  `data/generated/saa_benchmark_N2_tiny/saa_benchmark_summary.csv`, and
  `reports/ablation_scenario_reduction.csv`.
- `python3 -m pytest -q` passed: 34 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Scenario reduction is a clustering/medoid baseline, not a claimed novel stochastic programming
  algorithm.
- The benchmark reports `sla_penalty_cost=0.0` under strict warehouse-region eligibility because
  SLA-violating fulfillment arcs are forbidden in the Phase 6 model. Soft SLA-violation diagnostics
  are deferred to Phase 8.
- The model remains a continuous LP relaxation; integer ordering is deferred.
- Sparse SKU-warehouse activation is not implemented yet.

## Important Decisions

- Decision: keep InventoryFlowOpt separate from the old O1 inventory evaluation repo.
  Reason: the old project evaluates forecast-to-decision quality, while this project builds
  uncertainty-aware stochastic optimization.
  Date: 2026-05-13

- Decision: default public solver will be open-source HiGHS when optimization phases begin.
  Reason: public reproduction should not require a commercial solver license.
  Date: 2026-05-13

- Decision: M5 is treated only as a demand signal source.
  Reason: M5 does not include a real fulfillment network, inventory logs, replenishment paths, or
  stockout costs.
  Date: 2026-05-13

- Decision: use Pyomo Appsi + highspy for the Phase 4 public solve path.
  Reason: it keeps the optimization baseline open-source and reproducible without a commercial
  solver license.
  Date: 2026-05-13

- Decision: random SAA solves use a selected subset of train scenarios and renormalize their
  probabilities when `scenario_count` is smaller than the available train scenario pool.
  Reason: this keeps the objective probability-weighted while allowing controlled same-N benchmark
  comparisons in later phases.
  Date: 2026-05-13

- Decision: Phase 6 scenario reduction uses deterministic clustering medoids with cluster
  probability masses instead of claiming a specialized scenario-reduction algorithm.
  Reason: the project goal is a reproducible stochastic optimization benchmark, not a new
  stochastic programming method.
  Date: 2026-05-13

## Known Limitations

- The network, costs, capacities, and SLA parameters are synthetic by design.
- mpi-sppy / PH is optional and must not be claimed unless actually implemented and tested.
- Gurobi is optional and must not be required for the default validation path.

## Next Steps

1. Implement dense vs sparse SKU-warehouse activation using the same scenario set and solver.
2. Report variable, constraint, build-time, and solve-time reductions.
3. Report OOS cost and fill-rate degradation for sparse activation.
