# TASK_MEMORY.md

## Latest Status

Current branch: `codex/inventoryflowopt-phase2`
Latest committed baseline before Phase 2: `416284e feat: add synthetic network generator`
Current phase: Phase 2 M5-derived demand scenario sampler
Main blocker: none
Next recommended action: implement Phase 3 heuristic baselines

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
- No policy, simulator, Pyomo model, SAA model, solver path, or OOS evaluation exists yet.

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

## Known Limitations

- The network, costs, capacities, and SLA parameters are synthetic by design.
- mpi-sppy / PH is optional and must not be claimed unless actually implemented and tested.
- Gurobi is optional and must not be required for the default validation path.

## Next Steps

1. Implement local M5 demand loader boundary checks and fixture path.
2. Add demand transformation from item-store-day sales into SKU-region-day rows.
3. Add random historical-window scenario sampler with train/OOS split checks.
