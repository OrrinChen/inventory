# VALIDATION.md

Run from the `InventoryFlowOpt/` directory.

## Phase 0/11 Validation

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
PYTHONPATH=src python3 -m inventoryflowopt.cli run-hero-benchmark \
  --config configs/tiny.yaml \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --random-seeds 1,2 \
  --synthetic-skus 4 \
  --synthetic-regions 3
PYTHONPATH=src python3 -m inventoryflowopt.cli run-scaleup-benchmark \
  --config configs/tiny.yaml \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11 \
  --synthetic-skus 4 \
  --synthetic-regions 3
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-milp-activation \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --fixed-stocking-cost 0.25 \
  --max-active-warehouses-per-sku 1 \
  --train-scenarios 3 \
  --oos-scenarios 2
test -f data/generated/saa_benchmark_N2_tiny/saa_benchmark.csv
test -f data/generated/saa_benchmark_N2_tiny/saa_benchmark_summary.csv
test -f reports/ablation_scenario_reduction.csv
test -f data/generated/sparse_ablation_N2_tiny/sparse_activation_ablation.csv
test -f data/generated/sparse_ablation_N2_tiny/sparse_activation_summary.csv
test -f reports/ablation_sparse_activation.csv
test -f data/generated/diagnostics_stress_capacity/diagnostics.csv
test -f reports/stress_diagnostics.csv
test -f data/generated/ph_prototype_N2_tiny/ph_prototype_comparison.csv
test -f data/generated/ph_prototype_N2_tiny/ph_iteration_history.csv
test -f reports/ph_prototype_comparison.csv
test -f reports/ph_iteration_history.csv
test -f reports/results_summary.csv
test -f reports/oos_metrics.csv
test -f reports/model_stats.csv
test -f reports/README_FIRST_SCREEN_TABLE.md
test -f reports/final_report.md
test -f reports/hero_result.md
test -f reports/medium_benchmark_summary.csv
test -f reports/medium_sparse_ablation.csv
test -f reports/medium_oos_metrics.csv
test -f reports/local_scale_benchmark.md
test -f reports/local_scale_benchmark_summary.csv
test -f reports/local_scale_sparse_ablation.csv
test -f reports/local_scale_oos_metrics.csv
test -f reports/milp_activation_summary.csv
test -f docs/RESUME.md
python3 -m pytest -q
```

## Standard Checks

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- InventoryFlowOpt
```

Phase 4+ requires Pyomo and HiGHS. With a modern pip, install the dev and optimization extras:

```bash
python3 -m pip install -e ".[dev,optimization]"
```

On older system pip versions that cannot editable-install a `pyproject.toml` project, install the
runtime packages directly:

```bash
python3 -m pip install --user pytest ruff pyomo highspy PyYAML
```

Optional mpi-sppy PH smoke requires the PH extra and a working local MPI runtime:

```bash
python3 -m pip install -e ".[ph,optimization]"
python3 - <<'PY'
import mpi4py.MPI as MPI
print(MPI.Get_library_version().splitlines()[0])
PY
PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11 \
  --algorithm mpisppy_ph \
  --ph-iterations 2 \
  --rho 0.5
```

## Future Phase Smoke Commands

These commands define the target validation surface for later phases. They are not expected to work
until their corresponding phases are implemented.

```bash
PYTHONPATH=src python3 -m inventoryflowopt.cli evaluate-oos --config configs/tiny.yaml
```
