# TASK_MEMORY.md

## Latest Status

Current branch: `codex/inventoryflowopt-phase0`
Latest commit before this project: none for `InventoryFlowOpt`
Current phase: Phase 0 project skeleton and guardrails
Main blocker: none
Next recommended action: implement Phase 1 synthetic fulfillment network generator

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

1. Implement deterministic synthetic network dataclasses and generator.
2. Add `generate-network` CLI command.
3. Add tests for deterministic seeds, nonnegative costs, eligibility coverage, and stress knobs.
