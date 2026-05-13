from __future__ import annotations

from pathlib import Path

import pytest

from inventoryflowopt.config import config_summary, load_config


def test_load_tiny_config() -> None:
    config = load_config(Path("configs/tiny.yaml"))

    assert config.experiment.name == "tiny"
    assert config.experiment.seed == 42
    assert config.network.num_skus == 50
    assert config.network.num_fcs == 2
    assert config.network.num_warehouses == 5
    assert config.network.num_regions == 10
    assert config.network.horizon_days == 7
    assert config.scenarios.scenario_budget == 10
    assert config.solver.default == "highs"


def test_config_summary_is_stable() -> None:
    summary = config_summary(load_config("configs/tiny.yaml"))

    assert summary == {
        "experiment": "tiny",
        "seed": 42,
        "network": {
            "skus": 50,
            "fcs": 2,
            "warehouses": 5,
            "regions": 10,
            "horizon_days": 7,
        },
        "scenarios": {
            "train": 10,
            "oos": 20,
            "budget": 10,
        },
        "solver": "highs",
        "outputs": {
            "generated_dir": "data/generated",
            "report_dir": "reports",
        },
    }


def test_invalid_config_rejects_negative_sizes(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    text = Path("configs/tiny.yaml").read_text(encoding="utf-8")
    path.write_text(text.replace("num_skus: 50", "num_skus: -1"), encoding="utf-8")

    with pytest.raises(ValueError, match="num_skus"):
        load_config(path)
