# AGENTS.md

You are working on **InventoryFlowOpt**, a stochastic inventory placement and replenishment
optimization project.

## Read First

Before making changes, read:

1. `AGENTS.md`
2. `ROADMAP.md`
3. `TASK_MEMORY.md`
4. `VALIDATION.md`
5. `RUNBOOK.md`
6. `README.md`

Advance the next incomplete roadmap phase. Do not invent unrelated features.

## Project Mission

Build a reproducible stochastic optimization benchmark for inventory placement and replenishment
under demand uncertainty.

The project uses:

- M5-derived demand scenarios
- a synthetic two-echelon fulfillment network
- established stochastic optimization methods
- out-of-sample decision evaluation

## Non-Goals

Do not claim:

- real Walmart fulfillment network data
- true Walmart inventory costs or replenishment logs
- a novel stochastic programming algorithm
- industrial MPI or cluster-scale stochastic optimization unless actually tested
- optimization of solver internals
- that M5 contains warehouse topology or fulfillment paths

Do not mix this repo into the old forecast-to-decision inventory evaluation project. This project
extends that narrative but stays separate.

## Mandatory Controls

The final benchmark must include:

- deterministic mean-demand optimization
- base-stock or newsvendor heuristic baselines
- random SAA-N
- scenario-reduced SAA-N with the same N
- dense SAA vs sparse-activated SAA with the same scenario set
- OOS evaluation on held-out demand paths

## Default Solver Policy

Default solver: HiGHS through open-source interfaces when optimization phases begin.

Optional solver: Gurobi only when a local license is available. Do not make Gurobi required for
public reproduction.

## Workflow

- Keep changes phase-scoped.
- Add tests for behavior you touch.
- Keep docs honest about synthetic network assumptions.
- Do not commit raw M5 data, credentials, solver licenses, or local private data.
- Update `TASK_MEMORY.md` after each completed phase.
- Run the commands in `VALIDATION.md` before claiming completion.
