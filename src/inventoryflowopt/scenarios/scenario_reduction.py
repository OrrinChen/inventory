"""Clustering-based scenario reduction for same-budget SAA controls."""

from __future__ import annotations

import math
from collections import defaultdict

from inventoryflowopt.data.demand_scenarios import (
    DemandScenarioBundle,
    ScenarioProbability,
)


def reduce_train_scenarios_by_clustering(
    scenarios: DemandScenarioBundle,
    *,
    scenario_count: int,
) -> DemandScenarioBundle:
    """Select representative medoid scenarios with deterministic clustering.

    Each train demand path is flattened to a SKU-region-period vector, feature-scaled, and assigned
    to the nearest selected medoid. The reduced scenario probabilities are cluster probability
    masses, so the reduced SAA uses the same scenario budget N as random SAA-N.
    """
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if scenario_count > len(scenarios.train_scenarios):
        raise ValueError("scenario_count exceeds available train scenarios")
    if scenario_count == len(scenarios.train_scenarios):
        return scenarios

    vectors = _scaled_train_vectors(scenarios)
    scenario_ids = [header.scenario_id for header in scenarios.train_scenarios]
    medoid_ids = _select_medoids(vectors, scenario_ids, scenario_count)
    assignments = _assign_to_medoids(vectors, scenario_ids, medoid_ids)
    reduced_probabilities = _cluster_probabilities(scenarios, medoid_ids, assignments)
    medoid_set = set(medoid_ids)
    headers_by_id = {header.scenario_id: header for header in scenarios.train_scenarios}
    return DemandScenarioBundle(
        train_scenarios=[headers_by_id[scenario_id] for scenario_id in medoid_ids],
        oos_scenarios=scenarios.oos_scenarios,
        train_probabilities=reduced_probabilities,
        oos_probabilities=scenarios.oos_probabilities,
        demand_rows=[
            row
            for row in scenarios.demand_rows
            if row.set_name == "oos" or row.scenario_id in medoid_set
        ],
        split=scenarios.split,
    )


def _scaled_train_vectors(scenarios: DemandScenarioBundle) -> dict[str, list[float]]:
    feature_keys = sorted(
        {
            (row.sku_id, row.region_id, row.period)
            for row in scenarios.demand_rows
            if row.set_name == "train"
        }
    )
    feature_index = {key: index for index, key in enumerate(feature_keys)}
    raw_vectors = {
        header.scenario_id: [0.0 for _ in feature_keys] for header in scenarios.train_scenarios
    }
    for row in scenarios.demand_rows:
        if row.set_name != "train":
            continue
        raw_vectors[row.scenario_id][feature_index[(row.sku_id, row.region_id, row.period)]] = (
            row.demand
        )
    scales = [
        max(abs(vector[index]) for vector in raw_vectors.values()) or 1.0
        for index in range(len(feature_keys))
    ]
    return {
        scenario_id: [value / scales[index] for index, value in enumerate(vector)]
        for scenario_id, vector in raw_vectors.items()
    }


def _select_medoids(
    vectors: dict[str, list[float]],
    scenario_ids: list[str],
    scenario_count: int,
) -> list[str]:
    centroid = [
        sum(vectors[scenario_id][index] for scenario_id in scenario_ids) / len(scenario_ids)
        for index in range(len(next(iter(vectors.values()))))
    ]
    medoids = [
        min(
            scenario_ids,
            key=lambda scenario_id: (_distance(vectors[scenario_id], centroid), scenario_id),
        )
    ]
    while len(medoids) < scenario_count:
        candidates = [scenario_id for scenario_id in scenario_ids if scenario_id not in medoids]
        next_medoid = max(
            candidates,
            key=lambda scenario_id: (
                min(_distance(vectors[scenario_id], vectors[medoid]) for medoid in medoids),
                scenario_id,
            ),
        )
        medoids.append(next_medoid)
    return medoids


def _assign_to_medoids(
    vectors: dict[str, list[float]],
    scenario_ids: list[str],
    medoid_ids: list[str],
) -> dict[str, str]:
    assignments: dict[str, str] = {}
    for scenario_id in scenario_ids:
        assignments[scenario_id] = min(
            medoid_ids,
            key=lambda medoid_id: (_distance(vectors[scenario_id], vectors[medoid_id]), medoid_id),
        )
    return assignments


def _cluster_probabilities(
    scenarios: DemandScenarioBundle,
    medoid_ids: list[str],
    assignments: dict[str, str],
) -> list[ScenarioProbability]:
    original_probabilities = {
        row.scenario_id: row.probability for row in scenarios.train_probabilities
    }
    cluster_mass: dict[str, float] = defaultdict(float)
    for scenario_id, medoid_id in assignments.items():
        cluster_mass[medoid_id] += original_probabilities[scenario_id]
    total = sum(cluster_mass.values())
    if total <= 0:
        raise ValueError("reduced scenario clusters have nonpositive probability mass")
    probabilities = [
        ScenarioProbability("train", medoid_id, cluster_mass[medoid_id] / total)
        for medoid_id in medoid_ids
    ]
    residual = 1.0 - sum(row.probability for row in probabilities[:-1])
    return [
        *probabilities[:-1],
        ScenarioProbability("train", probabilities[-1].scenario_id, residual),
    ]


def _distance(left: list[float], right: list[float]) -> float:
    return math.sqrt(sum((left[index] - right[index]) ** 2 for index in range(len(left))))
