# RUNBOOK.md

Run from the `InventoryFlowOpt/` directory.

## Install

For Phase 4+ smoke checks with optimization dependencies:

```bash
python3 -m pip install -e ".[dev,optimization]"
```

If your system pip is too old to editable-install a `pyproject.toml` project, use:

```bash
python3 -m pip install --user pytest ruff pyomo highspy PyYAML
```

HiGHS is the default public solver through `highspy` / Pyomo Appsi. Gurobi remains optional.

## Phase 0/11 Smoke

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
  --config configs/hero_public.yaml \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 6 \
  --oos-scenarios 2 \
  --random-seeds 1,2
PYTHONPATH=src python3 -m inventoryflowopt.cli run-scaleup-benchmark \
  --config configs/scaleup_public.yaml \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 6 \
  --oos-scenarios 2 \
  --selection-seed 11
PYTHONPATH=src python3 -m inventoryflowopt.cli solve-milp-activation \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --fixed-stocking-cost 0.25 \
  --max-active-warehouses-per-sku 1 \
  --train-scenarios 3 \
  --oos-scenarios 2
python3 -m pytest -q
```

`generate-network` writes Phase 1 CSV tables to `data/generated/network_tiny/` by default. These
tables are generated artifacts and are intentionally ignored by git.
`sample-scenarios` writes Phase 2 CSV tables to `data/generated/scenarios_tiny/` by default when no
`--output-dir` is supplied.
`run-policy` writes Phase 3 heuristic plan and OOS metric CSVs to
`data/generated/policy_<policy>_tiny/` by default.
`solve-deterministic` writes Phase 4 Pyomo/HiGHS solution artifacts to
`data/generated/deterministic_tiny/` by default.
`solve-saa --scenario-mode random` writes Phase 5 random SAA solution artifacts to
`data/generated/saa_random_N<n>_tiny/` by default.
`solve-saa --scenario-mode reduced` writes Phase 6 reduced SAA solution artifacts to
`data/generated/saa_reduced_N<n>_tiny/` by default.
`run-saa-benchmark` writes the same-budget Phase 6 raw table and mean/std summary to
`data/generated/saa_benchmark_N<n>_tiny/` by default, and writes the formal summary report to
`reports/ablation_scenario_reduction.csv`.
`run-sparse-ablation` writes the Phase 7 dense-vs-sparse raw table and summary to
`data/generated/sparse_ablation_N<n>_tiny/` by default, and writes the formal summary report to
`reports/ablation_sparse_activation.csv`.
`diagnose` writes the Phase 8 stress diagnostics table to
`data/generated/diagnostics_<experiment>/` by default, and writes the formal report to
`reports/stress_diagnostics.csv`.
`run-ph-prototype` writes Phase 9 PH comparisons to
`data/generated/ph_prototype_N<n>_tiny/` by default, and writes formal reports to
`reports/ph_prototype_comparison.csv` plus `reports/ph_iteration_history.csv` for multi-round
algorithms.
`run-final-report` writes Phase 10 report artifacts to `reports/` by default:
`results_summary.csv`, `oos_metrics.csv`, `model_stats.csv`, `README_FIRST_SCREEN_TABLE.md`, and
`final_report.md`.
`run-hero-benchmark` writes Phase 11 HR-facing artifacts to `reports/` by default:
`hero_result.md`, `medium_benchmark_summary.csv`, `medium_sparse_ablation.csv`, and
`medium_oos_metrics.csv`. If `--sales-csv` is omitted, it uses a public synthetic M5-style demand
fixture generated in memory; pass a local ignored M5 sales CSV to use real M5-derived demand
signals.
`run-scaleup-benchmark` writes Phase 12A local scale-up artifacts to `reports/` by default:
`local_scale_benchmark.md`, `local_scale_benchmark_summary.csv`,
`local_scale_sparse_ablation.csv`, and `local_scale_oos_metrics.csv`. This command is for
scale-readiness evidence and remains explicit that the committed public run is not production
scale.
`solve-milp-activation` writes Phase 12B limited MILP artifacts to
`data/generated/milp_activation_<experiment>/` by default, and writes the formal summary report to
`reports/milp_activation_summary.csv`. This is a small-instance extension for OR discussion, not
the default large stochastic benchmark path.

Phase 6 reports SLA penalty under strict warehouse-region eligibility. Because infeasible SLA arcs
are forbidden in the model, the realized `sla_penalty_cost` is zero by construction. Phase 8 can add
soft SLA-violation diagnostics.

To use local raw M5 data, replace the fixture path with a local ignored sales file such as
`data/raw/m5/sales_train_evaluation.csv`. The project treats that file as a demand source only; it
does not include fulfillment network, inventory, or replenishment logs.

## Intended Reviewer Flow

The first nine steps are now implemented. Later phases should fill in the rest of this sequence:

1. Generate synthetic fulfillment network.
2. Build M5-derived demand scenarios.
3. Run base-stock and newsvendor baselines.
4. Solve deterministic mean-demand model.
5. Solve random SAA.
6. Solve scenario-reduced SAA with the same scenario budget.
7. Run dense vs sparse activation ablation.
8. Run stress diagnostics for capacity, stockout, SLA, long-tail, and regional-spike configs.
9. Run the tiny serial PH-style prototype comparison against extensive form.
10. Evaluate all policies on held-out demand paths.
11. Generate final report tables.
12. Generate the hero benchmark package for README/resume use.
13. Generate the separate local scale-up benchmark package.
14. Run the limited MILP activation extension on tiny/small instances.
15. Read `reports/README_FIRST_SCREEN_TABLE.md`, `reports/final_report.md`,
    `reports/hero_result.md`, `reports/local_scale_benchmark.md`,
    `reports/milp_activation_summary.csv`, and `docs/RESUME.md`.

## Phase 8 Stress Configs

Use these configs for controlled business-style stress runs:

- `configs/stress_capacity.yaml`: tight warehouse capacity.
- `configs/stress_stockout.yaml`: higher demand scale and stockout penalty.
- `configs/stress_sla.yaml`: fewer SLA-eligible warehouse-region arcs.
- `configs/stress_long_tail.yaml`: larger long-tail SKU share.
- `configs/stress_regional_spike.yaml`: high regional demand skew.

Example sparse-SAA diagnostic smoke:

```bash
PYTHONPATH=src python3 -m inventoryflowopt.cli diagnose \
  --config configs/stress_sla.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --policy sparse_saa \
  --scenario-mode random \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11 \
  --activation-top-k 1
```

## Phase 9 Progressive Hedging

The default PH command preserves the original tiny serial consensus prototype. The
`progressive_hedging` algorithm runs a real multi-round quadratic PH loop: it solves per-scenario
subproblems, computes nonanticipative first-stage consensus variables, updates PH dual weights, and
records primal residuals by iteration. It remains a local tiny/small validation path, not a
cluster-scale claim.

```bash
PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11
```

Multi-round serial PH:

```bash
PYTHONPATH=src python3 -m inventoryflowopt.cli run-ph-prototype \
  --config configs/tiny.yaml \
  --sales-csv examples/m5_sales_tiny.csv \
  --solver highs \
  --num-scenarios 2 \
  --train-scenarios 5 \
  --oos-scenarios 2 \
  --selection-seed 11 \
  --algorithm progressive_hedging \
  --ph-iterations 3 \
  --rho 0.5
```

Optional mpi-sppy backend:

```bash
python3 -m pip install -e ".[ph,optimization]"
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

The `ph` extra includes the Python `mpich` wheel so `libmpi.12.dylib` is available to `mpi4py` on
supported platforms. If your platform does not have that wheel, install a system MPI runtime such
as MPICH/OpenMPI and verify:

```bash
python3 - <<'PY'
import mpi4py.MPI as MPI
print(MPI.Get_library_version().splitlines()[0])
PY
```

A local mpi-sppy smoke run is not evidence of industrial distributed scaling.

## Boundary Notes

- M5 raw CSVs are local ignored inputs and are not distributed with this project.
- M5 contributes demand signal only.
- Network topology, cost, capacity, and SLA parameters are synthetic.
- Report all costs as simulated decision costs under configured assumptions.
- Do not describe results as real Walmart fulfillment or replenishment outcomes.
