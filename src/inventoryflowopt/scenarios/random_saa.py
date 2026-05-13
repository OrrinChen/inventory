"""Random same-budget SAA scenario selection."""

from __future__ import annotations

import random

from inventoryflowopt.data.demand_scenarios import (
    DemandScenarioBundle,
    ScenarioHeader,
    ScenarioProbability,
)


def select_random_train_scenarios(
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
    seed: int,
) -> DemandScenarioBundle:
    """Return a bundle with a seeded random subset of train scenarios.

    OOS scenarios are preserved unchanged. Selected train probabilities are renormalized to keep
    the SAA objective probability-weighted after subsetting.
    """
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if scenario_count > len(scenarios.train_scenarios):
        raise ValueError("scenario_count exceeds available train scenarios")

    rng = random.Random(seed)
    selected_headers = rng.sample(scenarios.train_scenarios, scenario_count)
    selected_ids = {header.scenario_id for header in selected_headers}
    probabilities = _renormalized_probabilities(scenarios, selected_headers)
    return DemandScenarioBundle(
        train_scenarios=selected_headers,
        oos_scenarios=scenarios.oos_scenarios,
        train_probabilities=probabilities,
        oos_probabilities=scenarios.oos_probabilities,
        demand_rows=[
            row
            for row in scenarios.demand_rows
            if row.set_name == "oos" or row.scenario_id in selected_ids
        ],
        split=scenarios.split,
    )


def _renormalized_probabilities(
    scenarios: DemandScenarioBundle,
    selected_headers: list[ScenarioHeader],
) -> list[ScenarioProbability]:
    raw = {
        row.scenario_id: row.probability
        for row in scenarios.train_probabilities
        if row.scenario_id in {header.scenario_id for header in selected_headers}
    }
    total = sum(raw.values())
    if total <= 0:
        raise ValueError("selected scenarios have nonpositive probability mass")
    probabilities = [
        ScenarioProbability(
            set_name="train",
            scenario_id=header.scenario_id,
            probability=raw[header.scenario_id] / total,
        )
        for header in selected_headers
    ]
    residual = 1.0 - sum(row.probability for row in probabilities[:-1])
    return [
        *probabilities[:-1],
        ScenarioProbability("train", probabilities[-1].scenario_id, residual),
    ]
