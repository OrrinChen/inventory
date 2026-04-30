# AGENTS.md

You are working on this repository as an autonomous coding agent.

## Project Goal

This project is **O1: Decision-Focused Inventory Optimization under Uncertainty**.

Read these files before making changes:

1. `AGENTS.md`
2. `ROADMAP.md`
3. `TASK_MEMORY.md`
4. `VALIDATION.md`
5. `RUNBOOK.md`
6. `README.md` if it exists

Your job is to advance the next incomplete roadmap phase, not to invent unrelated features.

## Project Thesis

The core thesis is:

```text
forecast accuracy != decision quality
```

The main experiment is:

```text
RMSE rank vs inventory cost rank
```

The project should show how point and probabilistic demand forecasts translate into downstream inventory cost, fill rate, stockout cost, holding cost, and risk under explicit simulation assumptions.

## Hard Constraints

Do not:

- Change the project direction without explicit instruction.
- Turn this into an M5 forecasting leaderboard project.
- Treat simulated inventory costs as real Walmart inventory logs.
- Use future demand in forecast features.
- Use future price or event information unless it is realistically known before the forecast date.
- Start with full M5 scale before the subset decision loop works.
- Add heavy dependencies unless they are justified in `TASK_MEMORY.md`.
- Rewrite large modules unnecessarily.
- Hide failed experiments or failed tests.
- Generate misleading reports.
- Commit secrets, credentials, tokens, private data, or raw proprietary datasets.
- Perform destructive git or filesystem actions without explicit approval.

## Workflow

Before starting:

1. Run `git status --short`.
2. Read `ROADMAP.md`.
3. Read `TASK_MEMORY.md`.
4. Read `VALIDATION.md`.
5. Identify the next incomplete phase and the smallest useful task inside it.
6. Inspect relevant files before editing.

During work:

1. Make small, testable changes.
2. Prefer simple, modular interfaces.
3. Add or update tests for behavior you touch.
4. Update `README.md` when user-facing behavior changes.
5. Update `TASK_MEMORY.md` with what changed, what was verified, and what remains.
6. Keep reports honest about assumptions and limitations.

Validation:

1. Run the commands listed in `VALIDATION.md`.
2. Always run relevant unit tests for touched code.
3. Run smoke checks for touched CLI, notebook, report, or data paths.
4. Run `git diff --check`.
5. Do not claim completion until validation output has been checked.

Commit:

- Commit each completed phase or coherent milestone.
- Use clear commit messages:
  - `feat: ...`
  - `fix: ...`
  - `docs: ...`
  - `test: ...`
  - `chore: ...`
- Do not commit unrelated workspace changes.

## Phase Selection

When asked to continue autonomously:

1. Use the `Current State` section in `ROADMAP.md`.
2. Use the `Latest Status` and `Next Steps` sections in `TASK_MEMORY.md`.
3. Select the earliest incomplete phase whose prerequisites are met.
4. Work until that phase's acceptance criteria are satisfied or a stopping rule is triggered.

## Stopping Rules

Only stop and ask for help if:

- Tests cannot pass after reasonable debugging.
- Product direction is ambiguous.
- Implementation risks data loss.
- Credentials, paid APIs, or unavailable local data are required.
- A task would violate the hard constraints.
- Dataset licensing or privacy constraints are unclear.

When stopping, report:

- What was attempted.
- What passed.
- What failed.
- The exact blocker.
- The recommended next step.
