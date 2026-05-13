# RUNBOOK.md

Run from the `InventoryFlowOpt/` directory.

## Install

For Phase 0 smoke checks:

```bash
python3 -m pip install -e ".[dev]"
```

The optimization phases will later add optional solver extras. Gurobi should remain optional.

## Phase 0 Smoke

```bash
PYTHONPATH=src python3 -m inventoryflowopt.cli --help
PYTHONPATH=src python3 -m inventoryflowopt.cli describe-config --config configs/tiny.yaml
python3 -m pytest -q
```

## Intended Reviewer Flow

Later phases should support this sequence:

1. Generate synthetic fulfillment network.
2. Build M5-derived demand scenarios.
3. Run base-stock and newsvendor baselines.
4. Solve deterministic mean-demand model.
5. Solve random SAA.
6. Solve scenario-reduced SAA with the same scenario budget.
7. Run dense vs sparse activation ablation.
8. Evaluate all policies on held-out demand paths.
9. Generate report tables.

## Boundary Notes

- M5 raw CSVs are local ignored inputs and are not distributed with this project.
- M5 contributes demand signal only.
- Network topology, cost, capacity, and SLA parameters are synthetic.
- Report all costs as simulated decision costs under configured assumptions.
- Do not describe results as real Walmart fulfillment or replenishment outcomes.
