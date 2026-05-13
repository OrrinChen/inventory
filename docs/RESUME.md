# Resume Summary

## 30-second pitch

InventoryFlowOpt is a stochastic supply-chain optimization project for multi-warehouse
e-commerce fulfillment. It uses M5-derived demand scenarios when local raw M5 files are available
and a public synthetic M5-style fixture for reproducible demos. The system benchmarks deterministic
planning, base-stock and newsvendor heuristics, random SAA, scenario-reduced SAA, sparse
SKU-warehouse activation, and a small Progressive Hedging prototype under held-out simulated
decision-cost evaluation.

## One-line resume bullet

Built a Pyomo/HiGHS stochastic inventory placement optimizer for multi-warehouse e-commerce
fulfillment, benchmarking deterministic planning, base-stock/newsvendor heuristics, random/reduced
SAA, and sparse SKU-warehouse activation under simulated OOS cost and fill-rate evaluation.

## Stronger technical bullet

Built InventoryFlowOpt, a Pyomo/HiGHS stochastic inventory placement benchmark over M5-derived or
public synthetic M5-style demand scenarios and a synthetic two-echelon fulfillment network;
benchmarked deterministic planning, base-stock/newsvendor heuristics, random/reduced SAA, and
sparse SKU-warehouse activation, reporting model-size reduction, runtime, OOS cost, fill rate, and
stockout metrics.

## Hero-result bullet

Built InventoryFlowOpt, a Pyomo/HiGHS stochastic inventory placement benchmark for multi-warehouse
e-commerce fulfillment; on a reproducible 50-SKU / 5-warehouse / 10-region public benchmark,
sparse SKU-warehouse activation reduced extensive-form variables by 59.8%, fulfillment arcs by
80.0%, and solve time by 90.7% versus dense SAA on the same selected scenario set, with no
fill-rate degradation under simulated OOS evaluation.

## Interview-safe claims

- M5 is used as a demand signal only.
- Network topology, costs, capacities, SLA eligibility, and replenishment lanes are synthetic.
- OOS costs are simulated decision costs, not real retailer inventory costs.
- Scenario reduction and sparse activation are benchmark controls, not claimed as novel algorithms.
- Progressive Hedging is an optional tiny/small validation path, not industrial cluster scaling.

## Claims not to make

- Do not claim a real Walmart fulfillment network.
- Do not claim real Walmart inventory costs, replenishment logs, or fulfillment paths.
- Do not claim a novel stochastic programming algorithm.
- Do not claim production-scale MPI stochastic optimization.
- Do not claim integer batch-ordering or fixed-charge MILP unless a future extension actually adds it.

## Validation commands

```bash
python3 -m pytest -q
python3 -m ruff check .
python3 -m ruff format --check .
git diff --check -- InventoryFlowOpt
```
