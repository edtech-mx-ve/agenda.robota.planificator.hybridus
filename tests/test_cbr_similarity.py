from planificator_hybridus.cbr import (
    CaseQuery,
    PlanningCase,
    SimilarityWeights,
    case_similarity,
)
from planificator_hybridus.scenario import create_default_scenario


def _case():
    scenario = create_default_scenario()
    return PlanningCase(
        case_id="C1",
        robot_start=(0, 0),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=70,
        obstacles=scenario.obstacles,
        action_types=("move", "pick_up", "deliver"),
        total_cost=10.0,
        total_risk=0.2,
        success=True,
    )


def test_identical_problem_has_similarity_one():
    scenario = create_default_scenario()
    case = _case()
    query = CaseQuery(
        robot_start=case.robot_start,
        package_start=case.package_start,
        package_destination=case.package_destination,
        battery=case.battery,
        obstacles=case.obstacles,
    )

    assert case_similarity(query, case, scenario) == 1.0


def test_more_different_problem_has_lower_similarity():
    scenario = create_default_scenario()
    case = _case()

    near = CaseQuery(
        robot_start=(0, 1),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=65,
        obstacles=scenario.obstacles,
    )
    far = CaseQuery(
        robot_start=(5, 5),
        package_start=(0, 0),
        package_destination=(0, 0),
        battery=10,
        obstacles=frozenset(),
    )

    assert (
        case_similarity(near, case, scenario)
        > case_similarity(far, case, scenario)
    )


def test_similarity_weights_must_sum_to_one():
    import pytest

    with pytest.raises(ValueError):
        SimilarityWeights(
            robot_start=0.5,
            package_start=0.5,
            destination=0.5,
            battery=0.0,
            obstacles=0.0,
        )
