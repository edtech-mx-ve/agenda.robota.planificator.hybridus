from pathlib import Path

import pytest

from planificator_hybridus.cbr import CaseRepository, PlanningCase


def _case(case_id="C1"):
    return PlanningCase(
        case_id=case_id,
        robot_start=(0, 0),
        package_start=(1, 1),
        package_destination=(5, 5),
        battery=80,
        obstacles=frozenset({(2, 2)}),
        action_types=("move", "pick_up", "deliver"),
        total_cost=8.0,
        total_risk=0.1,
        success=True,
    )


def test_repository_roundtrip(tmp_path: Path):
    repo = CaseRepository(tmp_path / "cases.json")
    repo.append(_case())

    loaded = repo.load()

    assert len(loaded) == 1
    assert loaded[0] == _case()


def test_repository_rejects_duplicate_case_id(tmp_path: Path):
    repo = CaseRepository(tmp_path / "cases.json")
    repo.append(_case())

    with pytest.raises(ValueError):
        repo.append(_case())


def test_missing_repository_is_empty(tmp_path: Path):
    repo = CaseRepository(tmp_path / "missing.json")

    assert repo.load() == ()
