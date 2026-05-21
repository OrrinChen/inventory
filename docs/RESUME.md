# Resume Summary

## 30-second pitch

InventoryFlowOpt is a stochastic supply-chain optimization project for multi-warehouse
e-commerce fulfillment. It uses M5-derived demand scenarios when local raw M5 files are available
and a public synthetic M5-style fixture for reproducible demos. The system benchmarks deterministic
planning, base-stock and newsvendor heuristics, random SAA, scenario-reduced SAA, sparse
SKU-warehouse activation, and a small Progressive Hedging prototype under held-out simulated
decision-cost evaluation.

## One-line resume bullet

Built InventoryFlowOpt, a Pyomo/HiGHS stochastic inventory placement optimizer for multi-warehouse
fulfillment; maintained simulated OOS fill rate while reducing solve time by 94.3%, variables by
62.2%, and fulfillment arcs by 83.3% via sparse SKU-warehouse activation on a public-synthetic
scale-up benchmark.

## Two-line technical bullet

Built InventoryFlowOpt, a Pyomo/HiGHS stochastic inventory placement optimizer over M5-style demand
scenarios and a synthetic two-echelon fulfillment network, benchmarking deterministic planning,
base-stock/newsvendor heuristics, random/reduced SAA, and sparse SKU-warehouse activation.

Maintained simulated OOS fill rate while reducing solve time by 94.3%, variables by 62.2%, and
fulfillment arcs by 83.3% on the largest public-synthetic scale-up run; added a limited MILP
SKU-warehouse activation extension with binary stocking decisions and fixed stocking costs.

## Reproducible fixture bullet

Built InventoryFlowOpt, a Pyomo/HiGHS stochastic inventory placement benchmark for multi-warehouse
e-commerce fulfillment. Maintained simulated OOS fill rate while reducing solve time by 90.7%,
extensive-form variables by 59.8%, and fulfillment arcs by 80.0% versus dense SAA on the same
selected scenario set in a reproducible 50-SKU / 5-warehouse / 10-region public fixture.

## Local scale-up bullet

Added a local scale-up benchmark path that separates public reproducible fixture results from
larger optional local-M5 experiments, reporting dense-vs-sparse SAA runtime, model size, OOS cost,
and fill-rate preservation without claiming production scale. In the committed 75-SKU /
6-warehouse / 12-region public-synthetic scale-up run, sparse activation maintained simulated OOS
fill rate while reducing solve time by 94.3%, variables by 62.2%, and fulfillment arcs by 83.3%
versus dense SAA on the same selected scenario set.

## Limited MILP bullet

Extended InventoryFlowOpt with a limited MILP SKU-warehouse activation layer for small-instance OR
discussion, adding binary stocking decisions, fixed stocking costs, placement/replenishment linking
constraints, and optional max-active-warehouse limits while keeping the main benchmark path
open-source and reproducible with HiGHS.

## Interview-safe claims

- M5 is used as a demand signal only.
- Network topology, costs, capacities, SLA eligibility, and replenishment lanes are synthetic.
- OOS costs are simulated decision costs, not real retailer inventory costs.
- Scenario reduction and sparse activation are benchmark controls, not claimed as novel algorithms.
- Progressive Hedging is an optional tiny/small validation path, not industrial cluster scaling.
- The limited MILP extension is a small-instance extension, not the default large benchmark path.

## Claims not to make

- Do not claim a real Walmart fulfillment network.
- Do not claim real Walmart inventory costs, replenishment logs, or fulfillment paths.
- Do not claim a novel stochastic programming algorithm.
- Do not claim production-scale MPI stochastic optimization.
- Do not claim production-scale MILP, integer batch-ordering, carton constraints, or fixed-charge
  network design; the current MILP path is a limited small-instance SKU-warehouse activation
  extension.

## Validation commands

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- InventoryFlowOpt
```
