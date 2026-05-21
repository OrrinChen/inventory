# TASK_MEMORY.md

## Latest Status

Current branch: `codex/inventoryflowopt-phase9`
Latest commit: this milestone commit, `docs: freeze InventoryFlowOpt resume packaging`
Current phase: roadmap complete and frozen through Phase 12B
Main blocker: none
Next recommended action: use the README Hero Result and `docs/RESUME.md` wording for applications.
Further local-M5, larger SAA, or larger MILP experiments are optional only if raw M5 data and
runtime budget are available.

Freeze note:

- Phase 12A is the scale-up presentation layer: the largest public-synthetic run is 75 SKUs, 6
  warehouses, 12 regions, and 2 demand scenarios. It is not production scale.
- Phase 12B is the OR interview defense layer: a limited small-instance MILP activation extension
  with binary stocking decisions, fixed stocking costs, linking constraints, and max-active
  warehouse limits.
- The main resume claim should lead with preserved simulated OOS fill rate, then solve-time and
  model-size reductions. Do not recast the project as a production fulfillment optimizer.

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
- Sparse SKU-warehouse activation was deferred to Phase 7 at that point.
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
- Sparse SKU-warehouse activation was deferred to Phase 7 at that point.

### Phase 7: Sparse SKU-Warehouse Activation

Commit: this milestone commit, `feat: add sparse activation ablation`

What changed:

- Added deterministic sparse fulfillment arc activation that keeps the top-k cheapest eligible
  warehouses per region by fulfillment cost plus SLA penalty.
- Extended the SAA model builder with `activation_mode` and `activation_top_k`, while preserving
  dense activation as the default behavior.
- Sparse SAA prunes fulfillment arcs and inactive warehouses from the extensive form, reducing
  variable and constraint counts under the same selected scenario set.
- Added build-time metadata, fulfillment arc counts, active warehouse counts, and scenario IDs to
  SAA results for dense-vs-sparse reporting.
- Added `solve-saa --activation sparse` for direct sparse SAA smoke solves.
- Added `run-sparse-ablation` CLI command that solves dense and sparse SAA on one shared scenario
  bundle.
- Added raw `sparse_activation_ablation.csv`, summary `sparse_activation_summary.csv`, and formal
  `reports/ablation_sparse_activation.csv`.
- Added fixture-backed tests for same scenario set comparison, sparse model-size reduction,
  degradation metrics, and CLI report artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 7 commands and limitations.

Validation:

- `python3 -m pytest tests/test_sparse_activation.py -q` passed: 3 tests.
- `python3 -m pytest -q` passed: 37 tests.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli --help` passed and exposed
  `run-sparse-ablation`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --scenario-mode random
  --activation sparse --activation-top-k 1 --num-scenarios 2 --train-scenarios 5
  --oos-scenarios 2 --selection-seed 11` passed and wrote 5 sparse SAA tables.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-sparse-ablation --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --solver highs --scenario-mode
  random --num-scenarios 2 --train-scenarios 5 --oos-scenarios 2 --selection-seed 11
  --activation-top-k 1` passed and wrote `data/generated/sparse_ablation_N2_tiny/`
  plus `reports/ablation_sparse_activation.csv`.
- Phase 7 smoke summary reported variable reduction `63.578275%`, constraint reduction
  `50.146628%`, fulfillment arc reduction `80.0%`, active warehouse reduction `60.0%`, and
  no fill-rate degradation on the tiny fixture.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Sparse activation is a deterministic top-k modeling-pipeline reduction rule, not a claimed new
  stochastic programming algorithm.
- Sparse activation currently prunes by warehouse-region fulfillment cost/SLA score, not by a
  learned or dynamically optimized activation policy.
- The OOS evaluator remains the existing lightweight held-out path evaluator.
- Stress diagnostics are still Phase 8.

### Phase 8: Stress Scenarios and Diagnostics

Commit: this milestone commit, `feat: add stress diagnostics`

What changed:

- Added five roadmap stress configs:
  `configs/stress_capacity.yaml`, `configs/stress_stockout.yaml`, `configs/stress_sla.yaml`,
  `configs/stress_long_tail.yaml`, and `configs/stress_regional_spike.yaml`.
- Added synthetic stress-demand scaling that applies generated SKU demand weights and region
  multipliers to sampled demand scenarios for diagnostic runs.
- Added stress diagnostic rows for warehouse capacity utilization, top OOS stockout SKUs, SLA
  eligibility bottlenecks, and warehouse-region arcs removed by sparse activation.
- Added `diagnose` CLI command for base-stock, newsvendor, and sparse-SAA diagnostic runs.
- Added generated `diagnostics.csv` output and formal `reports/stress_diagnostics.csv`.
- Added fixture-backed tests for required stress configs, required bottleneck categories, CSV
  writing, and CLI artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 8 commands and limitations.

Validation:

- `python3 -m pytest tests/test_phase8_diagnostics.py -q` passed: 3 tests.
- `python3 -m pytest -q` passed: 40 tests.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli diagnose --config
  configs/stress_capacity.yaml --sales-csv examples/m5_sales_tiny.csv --policy base_stock
  --train-scenarios 3 --oos-scenarios 2 --activation-top-k 1` passed and wrote
  `data/generated/diagnostics_stress_capacity/diagnostics.csv` plus
  `reports/stress_diagnostics.csv`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli diagnose --config configs/stress_sla.yaml
  --sales-csv examples/m5_sales_tiny.csv --policy sparse_saa --scenario-mode random
  --num-scenarios 2 --train-scenarios 5 --oos-scenarios 2 --selection-seed 11
  --activation-top-k 1` passed in a temporary output path.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Phase 8 diagnostics are explanatory bottleneck reports, not a new optimization method.
- Stress scenarios are synthetic controlled experiments over M5-derived demand signals and a
  synthetic network; they are not real retailer operational incidents.
- `stress_diagnostics.csv` is produced for the selected stress config, not an all-config
  benchmark grid.
- Industrial MPI / cluster-scale mpi-sppy runs remain deferred.

### Phase 9: Optional mpi-sppy / PH Prototype

Commit: this milestone commit, `feat: add ph prototype comparison`; expanded in
this milestone commit, `feat: add full progressive hedging path`

What changed:

- Added a minimal mpi-sppy-style scenario creator that records a `ROOT` node and first-stage
  nonanticipative `place[...]` and `replenish[...]` variable names.
- Added a tiny one-pass serial PH-style consensus prototype that solves one-scenario subproblems,
  averages first-stage decisions by selected scenario probabilities, and evaluates the consensus
  plan on held-out demand paths.
- Added a serial multi-round quadratic Progressive Hedging loop with Iter0, repeated scenario
  subproblem solves, nonanticipative first-stage consensus, dual-weight updates, and
  primal-residual/max-deviation tracking.
- Added `ph_iteration_history.csv` output for the multi-round PH path.
- Added an mpi-sppy-compatible scenario creator that attaches a `ROOT` node with placement and
  replenishment nonanticipative variables when `mpi-sppy`, `mpi4py`, and MPI runtime are available.
- Added a guarded `mpisppy_ph` backend path that calls mpi-sppy's `PH.ph_main()`.
- Added optional `ph` dependency extra for `mpi-sppy`, `mpi4py`, and `mpich`.
- Compared the serial PH-style consensus plan against extensive-form SAA on the same selected
  scenario set.
- Added `run-ph-prototype` CLI command.
- Added generated `ph_prototype_comparison.csv` output and formal
  `reports/ph_prototype_comparison.csv`.
- Added formal `reports/ph_iteration_history.csv` for multi-round PH.
- Added fixture-backed tests for the scenario creator, same-scenario-set comparison, conservative
  report wording, and CLI artifacts.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 9 commands and limitations.

Validation:

- `python3 -m pytest tests/test_phase9_ph_prototype.py -q` passed: 3 tests.
- `python3 -m pytest tests/test_phase9_ph_prototype.py -q` passed after expansion: 5 passed,
  1 skipped when MPI runtime was unavailable.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --num-scenarios 2
  --train-scenarios 5 --oos-scenarios 2 --selection-seed 11` passed and wrote
  `data/generated/ph_prototype_N2_tiny/ph_prototype_comparison.csv` plus
  `reports/ph_prototype_comparison.csv`.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --num-scenarios 2
  --train-scenarios 5 --oos-scenarios 2 --selection-seed 11 --algorithm progressive_hedging
  --ph-iterations 2 --rho 0.5` passed and wrote `reports/ph_prototype_comparison.csv` plus
  `reports/ph_iteration_history.csv`.
- Tiny smoke comparison used scenarios `train_004,train_005`; extensive-form OOS total cost was
  `145.8464`, and serial PH-style consensus OOS total cost was `157.0984`.
- Expanded multi-round PH smoke used scenarios `train_004,train_005`; residual decreased from
  `5.56776436` at Iter0 to `1.53839265` after two PH iterations.
- `mpi-sppy`, `mpi4py`, and `mpich==5.0.1` Python packages were installed locally; `mpi4py.MPI`
  now loads MPICH 5.0.1 from the Python user library.
- `/opt/homebrew/bin/brew install mpich` attempted to fetch the Homebrew MPICH/GCC dependency chain
  but was stopped after slow GCC bottle download; the Python `mpich` wheel supplies the working
  `libmpi.12.dylib` used by the smoke run.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --num-scenarios 2
  --train-scenarios 5 --oos-scenarios 2 --selection-seed 11 --algorithm mpisppy_ph
  --ph-iterations 2 --rho 0.5` passed and wrote mpi-sppy PH rows to
  `reports/ph_prototype_comparison.csv` and `reports/ph_iteration_history.csv`.
- `python3 -m pytest tests/test_phase9_ph_prototype.py -q` passed after MPI runtime install:
  7 passed.
- `python3 -m pytest -q` passed after expansion: 45 passed, 2 skipped.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.
- Full Phase 0/9 validation smoke from `VALIDATION.md` passed, including `run-ph-prototype` and
  required artifact checks.
- `python3 -m pytest -q` passed: 43 tests.
- `python3 -m ruff check .` passed.
- `python3 -m ruff format --check .` passed.
- `git diff --check -- InventoryFlowOpt` passed.

Known limitations:

- Serial PH is for tiny/small validation, not industrial MPI scaling.
- The `mpisppy_ph` backend requires a local MPI runtime such as MPICH/OpenMPI and does not claim
  cluster-scale performance.
- The original consensus step remains available as `--algorithm serial_consensus`, but the stronger
  PH path is `--algorithm progressive_hedging`.

### Phase 10: Final Report and README First-Screen Table

Commit: this milestone commit, `feat: add final report package`

What changed:

- Added `inventoryflowopt.evaluation.final_report` to build README-facing final benchmark rows.
- Added `run-final-report` CLI command.
- Generated final Phase 10 report artifacts:
  - `reports/results_summary.csv`
  - `reports/oos_metrics.csv`
  - `reports/model_stats.csv`
  - `reports/README_FIRST_SCREEN_TABLE.md`
  - `reports/final_report.md`
- Updated README first screen with the final benchmark table.
- Updated ROADMAP, RUNBOOK, and VALIDATION with Phase 10 commands and artifacts.
- Added fixture-backed Phase 10 tests for final package construction, writer outputs, CLI
  artifacts, and README first-screen language.

Validation:

- `python3 -m pytest tests/test_phase10_final_report.py -q` passed after implementation.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-final-report --config configs/tiny.yaml
  --sales-csv examples/m5_sales_tiny.csv --solver highs --num-scenarios 2
  --train-scenarios 5 --oos-scenarios 2 --selection-seed 11 --report-dir reports` passed.

Known limitations:

- Phase 10 benchmark is a tiny public reviewer artifact built on the fixture data. It is designed
  for reproducibility and presentation, not as a large-scale production benchmark.
- Costs remain simulated decision costs under a synthetic two-echelon fulfillment network.
- Sparse activation and scenario reduction are benchmark controls, not claimed as novel algorithms.

### Phase 11: Hero Benchmark and Resume Packaging

Commit: this milestone commit, `docs: add hero benchmark packaging`

What changed:

- Added `run-hero-benchmark` CLI command.
- Added public synthetic M5-style fixture generation for reproducible hero runs without raw M5.
- Added `configs/hero_public.yaml` for the committed 50-SKU / 5-warehouse / 10-region hero run.
- Generated Phase 11 hero artifacts:
  - `reports/hero_result.md`
  - `reports/medium_benchmark_summary.csv`
  - `reports/medium_sparse_ablation.csv`
  - `reports/medium_oos_metrics.csv`
- Added `docs/RESUME.md` with a 30-second pitch, resume bullets, safe claims, and claims not to
  make.
- Updated README, ROADMAP, RUNBOOK, and VALIDATION with Phase 11 status and commands.

Validation:

- `python3 -m pytest tests/test_phase11_hero_packaging.py -q` passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-hero-benchmark --config
  configs/hero_public.yaml --solver highs --num-scenarios 2 --train-scenarios 6 --oos-scenarios 2
  --random-seeds 1,2 --report-dir reports` passed.

Known limitations:

- The committed hero run uses a public synthetic M5-style fixture, not raw M5, so it is
  resume-facing reproducible evidence rather than a production benchmark.
- The 50-SKU result is a medium public demonstration. Larger local-M5 experiments remain optional.
- Metrics remain simulated OOS decision costs under a synthetic two-echelon fulfillment network.

### Phase 12A: Local Scale-Up Benchmark Path

Commit: this milestone commit, `docs: add local scale-up benchmark`

What changed:

- Added `run-scaleup-benchmark` CLI command for a separate dense-vs-sparse SAA scale-up artifact.
- Added `configs/scaleup_public.yaml`.
- Generated Phase 12A scale-up artifacts:
  - `reports/local_scale_benchmark.md`
  - `reports/local_scale_benchmark_summary.csv`
  - `reports/local_scale_sparse_ablation.csv`
  - `reports/local_scale_oos_metrics.csv`
- Updated README and `docs/RESUME.md` to put service preservation before model-size reduction.
- Updated ROADMAP, RUNBOOK, and VALIDATION with Phase 12A commands and artifacts.

Validation:

- `python3 -m pytest tests/test_phase12_scaleup_benchmark.py -q` passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli run-scaleup-benchmark --config
  configs/scaleup_public.yaml --solver highs --num-scenarios 2 --train-scenarios 6
  --oos-scenarios 2 --selection-seed 11 --report-dir reports` passed.

Results:

- Completed 75-SKU / 6-warehouse / 12-region / 2-scenario public-synthetic scale-up.
- Sparse activation maintained simulated OOS fill rate versus dense SAA.
- Sparse activation reduced solve time by 94.3%, variables by 62.2%, and fulfillment arcs by 83.3%.

Known limitations:

- A larger 100-SKU / 8-warehouse / 12-region dense solve was attempted first and hit the 120s
  HiGHS time limit without a loadable feasible solution. The committed scale-up config is the
  largest public-synthetic run completed in this pass.
- Phase 12A remains a public-synthetic scale-up benchmark, not production scale.
- Metrics remain simulated OOS decision costs under a synthetic two-echelon fulfillment network.

### Phase 12B: Limited MILP SKU-Warehouse Activation Extension

Commit: this milestone commit, `feat: add limited milp activation extension`

What changed:

- Added deterministic small-instance MILP extension with binary `stock_active[i,w]` decisions.
- Added fixed stocking costs to the deterministic objective.
- Added placement and replenishment linking constraints to SKU-warehouse activation decisions.
- Added optional `max_active_warehouses_per_sku` constraint.
- Added `solve-milp-activation` CLI command.
- Generated formal Phase 12B artifact:
  - `reports/milp_activation_summary.csv`
- Updated README, `docs/RESUME.md`, ROADMAP, RUNBOOK, and VALIDATION.

Validation:

- `python3 -m pytest tests/test_phase12b_milp_activation.py -q` passed.
- `PYTHONPATH=src python3 -m inventoryflowopt.cli solve-milp-activation --config
  configs/tiny.yaml --sales-csv examples/m5_sales_tiny.csv --solver highs
  --fixed-stocking-cost 0.25 --max-active-warehouses-per-sku 1 --train-scenarios 3
  --oos-scenarios 2` passed.

Results:

- HiGHS solved the fixture MILP with 10 binary variables and optimal termination.
- The max-active constraint limited the fixture solution to 2 active SKU-warehouse pairs across
  two demand SKUs.

Known limitations:

- Phase 12B is a limited deterministic small-instance extension, not a replacement for the main
  stochastic SAA benchmark.
- It does not claim production-scale MILP, integer ordering, carton/batch constraints, or fixed
  charge network design.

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

- Decision: Phase 7 sparse activation uses deterministic top-k cheapest eligible warehouses per
  region and compares against dense SAA on the same scenario set.
  Reason: the roadmap calls for a modeling-pipeline ablation, not a new heuristic discovery or
  stochastic programming algorithm.
  Date: 2026-05-13

- Decision: Phase 8 diagnostics use synthetic stress multipliers from generated SKU and region
  attributes instead of claiming real fulfillment shocks.
  Reason: M5 supplies demand observations only; network stress knobs are controlled synthetic
  assumptions.
  Date: 2026-05-13

- Decision: Phase 9 now includes serial multi-round quadratic PH and a guarded mpi-sppy backend,
  but still avoids industrial MPI scaling claims.
  Reason: the user explicitly requested a fuller PH implementation; local tiny/small PH validation
  strengthens the optional extension without changing the core stochastic-optimization benchmark.
  Date: 2026-05-13

- Decision: Phase 10 final report is generated from the public tiny fixture and existing benchmark
  methods.
  Reason: the final README-facing table must be reproducible without private M5 data while keeping
  all metrics framed as held-out simulated decision costs.
  Date: 2026-05-13

- Decision: Phase 11 hero result uses a public synthetic M5-style fixture by default.
  Reason: HR-facing artifacts should be reproducible from the public repo without distributing raw
  M5 data, while optional local runs can still use real M5 sales CSVs.
  Date: 2026-05-13

- Decision: Phase 12A keeps scale-up artifacts separate from Phase 11 hero artifacts.
  Reason: the public fixture and local scale-up answer different reviewer questions, and mixing
  them would make resume claims easier to overstate.
  Date: 2026-05-14

- Decision: Phase 12B implements MILP activation on the deterministic mean-demand model rather
  than the SAA extensive form.
  Reason: this provides OR interview value with binary/fixed-cost decisions while keeping the main
  stochastic benchmark stable and reproducible.
  Date: 2026-05-14

## Known Limitations

- The network, costs, capacities, and SLA parameters are synthetic by design.
- Industrial MPI / cluster-scale mpi-sppy performance is not implemented and must not be claimed.
- Gurobi is optional and must not be required for the default validation path.

## Next Steps

1. Freeze the InventoryFlowOpt MVP package.
2. Optional next work: add larger local-M5 experiments only if raw M5 data and runtime budget are
   available.
