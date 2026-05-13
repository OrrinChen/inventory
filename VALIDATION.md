# VALIDATION.md

Run from the `InventoryFlowOpt/` directory.

## Phase 0/3 Validation

```bash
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
python3 -m pytest -q
```

## Standard Checks

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- InventoryFlowOpt
```

If `ruff` is not installed in the active environment, install the dev extra or run the pytest and
CLI smoke checks first:

```bash
python3 -m pip install -e ".[dev]"
```

## Future Phase Smoke Commands

These commands define the target validation surface for later phases. They are not expected to work
until their corresponding phases are implemented.

```bash
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-deterministic --config configs/tiny.yaml --solver highs
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa --config configs/tiny.yaml --scenario-mode random --num-scenarios 10 --solver highs
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-saa --config configs/tiny.yaml --scenario-mode reduced --num-scenarios 10 --solver highs
PYTHONPATH=src python3 -m inventoryflowopt.cli evaluate-oos --config configs/tiny.yaml
```
